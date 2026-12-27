# backend/routes/importar_banco/pipeline.py
"""Pipeline modular de staging, inspeção inteligente de schema, índices, encoding e ativação do .gpkg."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import threading
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from backend.config.settings import INSTANCE_DIR, settings
from backend.routes.importar_banco.configs import (
    ALVOS_CORRECAO_ENCODING,
    BACKUP_DIR_NAME,
    CONTRATO_TABELAS_GPKG,
    EXTENSOES_BANCO_EXTRAIDO,
    FRAGMENTOS_CORRECAO_ENCODING,
    MAX_BACKUPS_MANTIDOS,
    NOMES_MODULOS_EXIBICAO,
    STAGING_DIR_NAME,
    STAGING_TTL_SEGUNDOS,
)
from backend.routes.importar_banco.formatters import formatar_tamanho_arquivo
from backend.routes.importar_banco.progresso import (
    ImportacaoCancelada,
    ReportarProgresso,
    avancar_faixa,
    exigir_continuidade,
    liberar_conexao_ativa,
    registrar_conexao_ativa,
)
from backend.routes.importar_banco.queries import (
    contar_ocorrencias_encoding_corrompido,
    contar_registros_municipios_gpkg,
    listar_tabelas_e_colunas_gpkg,
)
from backend.utils.database.db_gpkg import (
    invalidar_cache_gpkg,
    liberar_gpkg_para_troca_arquivo,
    obter_caminho_gpkg_ativo,
)
from backend.utils.pasta_logica_municipios.codigo_por_nome import get_municipios_dict
from backend.utils.pasta_logica_municipios.municipios import (
    importar_municipios_excel_para_banco,
)

_SQLITE_MAGIC = b"SQLite format 3\x00"
_SIDECARS_SQLITE = ("-wal", "-shm", "-journal")
_TENTATIVAS_ARQUIVO = 8
_ESPERA_ARQUIVO_SEG = 0.35
_FRAGMENTOS_ENCODING_ORDENADOS: tuple[tuple[str, str], ...] = tuple(
    sorted(
        FRAGMENTOS_CORRECAO_ENCODING.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    )
)


@dataclass(frozen=True)
class ResultadoAtivacaoGpkg:
    caminho_ativo: Path
    caminho_backup: Path | None
    caminho_anterior: Path | None


@dataclass(frozen=True)
class JobStagingMetadata:
    job_id: str
    arquivo_original: str
    arquivo_banco_staging: str
    nome_banco_final: str
    tamanho_bytes: int
    inspecao: dict[str, Any]


def obter_pasta_staging_raiz() -> Path:
    pasta = INSTANCE_DIR / STAGING_DIR_NAME
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def obter_pasta_backups() -> Path:
    pasta = INSTANCE_DIR / BACKUP_DIR_NAME
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def remover_sidecars_sqlite(caminho: Path) -> None:
    """Remove arquivos residuais -wal/-shm/-journal ao lado do .gpkg."""
    for sufixo in _SIDECARS_SQLITE:
        sidecar = Path(str(caminho) + sufixo)
        try:
            sidecar.unlink(missing_ok=True)
        except OSError:
            continue


def _checkpoint_e_liberar_arquivo(caminho: Path) -> None:
    """Tenta checkpoint/DELETE e remove sidecars antes de mover ou substituir o arquivo."""
    if caminho.is_file():
        try:
            conn = sqlite3.connect(str(caminho), timeout=15)
            try:
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                conn.execute("PRAGMA journal_mode=DELETE")
                conn.commit()
            finally:
                conn.close()
        except sqlite3.Error:
            pass
    remover_sidecars_sqlite(caminho)


def _erro_arquivo_em_uso(exc: OSError) -> bool:
    if isinstance(exc, PermissionError):
        return True
    return getattr(exc, "winerror", None) in {5, 32}


def _executar_com_retry_arquivo(acao, descricao: str):
    """Repete operação de arquivo no Windows quando o .gpkg ainda está travado."""
    ultimo: OSError | None = None
    for tentativa in range(_TENTATIVAS_ARQUIVO):
        try:
            return acao()
        except OSError as exc:
            if not _erro_arquivo_em_uso(exc):
                raise
            ultimo = exc
            time.sleep(_ESPERA_ARQUIVO_SEG * (tentativa + 1))
    raise RuntimeError(
        f"{descricao} O arquivo está em uso por outra operação. Tente novamente em instantes."
    ) from ultimo


def limpar_stagings_expirados() -> None:
    """Remove diretórios de staging antigos para não acumular arquivos grandes no disco."""
    raiz = obter_pasta_staging_raiz()
    agora = time.time()
    for item in raiz.iterdir():
        if not item.is_dir():
            continue
        try:
            idade = agora - item.stat().st_mtime
            if idade > STAGING_TTL_SEGUNDOS:
                shutil.rmtree(item, ignore_errors=True)
        except OSError:
            continue


def validar_assinatura_sqlite(caminho: Path) -> None:
    """Confirma que o arquivo é um SQLite/GeoPackage válido antes de abrir."""
    if not caminho.is_file() or caminho.stat().st_size < 100:
        raise ValueError("Arquivo de banco vazio ou corrompido.")

    with caminho.open("rb") as fp:
        cabecalho = fp.read(len(_SQLITE_MAGIC))

    if cabecalho != _SQLITE_MAGIC:
        raise ValueError(
            "O arquivo enviado não é um banco SQLite/GeoPackage válido."
        )

    # Verifica leitura básica de catálogo SQLite
    conn = sqlite3.connect(f"file:{caminho}?mode=ro", uri=True, timeout=15)
    try:
        conn.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()
    except sqlite3.DatabaseError as exc:
        raise ValueError(f"Arquivo de banco ilegível ou corrompido: {exc}") from exc
    finally:
        conn.close()


def _extrair_zip_seguro(caminho_zip: Path, destino: Path) -> Path:
    """Extrai o primeiro .gpkg ou .sqlite do ZIP com proteção contra ZipSlip."""
    destino_resolvido = destino.resolve()
    with zipfile.ZipFile(caminho_zip, "r") as zip_ref:
        candidatos = [
            info
            for info in zip_ref.infolist()
            if not info.is_dir()
            and not info.filename.startswith("__MACOSX/")
            and info.filename.lower().endswith(EXTENSOES_BANCO_EXTRAIDO)
        ]
        if not candidatos:
            raise ValueError(
                "Nenhum arquivo válido (.gpkg ou .sqlite) encontrado dentro do ZIP."
            )

        alvo = candidatos[0]
        nome_limpo = Path(alvo.filename).name
        if not nome_limpo:
            raise ValueError("Nome de arquivo inválido dentro do ZIP.")

        caminho_saida = (destino_resolvido / nome_limpo).resolve()
        if caminho_saida.parent != destino_resolvido:
            raise ValueError("Caminho inseguro detectado dentro do arquivo ZIP.")

        with zip_ref.open(alvo, "r") as origem, caminho_saida.open("wb") as saida:
            shutil.copyfileobj(origem, saida, length=1024 * 1024)

    return caminho_saida


def preparar_arquivo_para_staging(
    caminho_upload: Path,
    extensao: str,
    pasta_job: Path,
    nome_original: str,
) -> tuple[Path, str]:
    """
    Se for .zip, extrai o banco de forma segura e remove o .zip.
    Garante extensão final .gpkg para o sistema reconhecer na pasta instance/.
    Retorna (caminho_banco_staging, nome_banco_final).
    """
    if extensao == ".zip":
        banco_extraido = _extrair_zip_seguro(caminho_upload, pasta_job)
        caminho_upload.unlink(missing_ok=True)
        caminho_banco = banco_extraido
        nome_base = banco_extraido.stem
    else:
        caminho_banco = caminho_upload
        nome_base = Path(nome_original).stem

    validar_assinatura_sqlite(caminho_banco)

    # Normaliza para extensão .gpkg para compatibilidade com obter_caminho_gpkg_ativo()
    if caminho_banco.suffix.lower() != ".gpkg":
        novo_caminho = caminho_banco.with_suffix(".gpkg")
        caminho_banco.rename(novo_caminho)
        caminho_banco = novo_caminho

    nome_final = f"{nome_base}.gpkg" if not nome_base.lower().endswith(".gpkg") else nome_base
    return caminho_banco, nome_final


def salvar_metadados_staging(pasta_job: Path, meta: JobStagingMetadata) -> None:
    arquivo_meta = pasta_job / "job_meta.json"
    payload = {
        "job_id": meta.job_id,
        "arquivo_original": meta.arquivo_original,
        "arquivo_banco_staging": meta.arquivo_banco_staging,
        "nome_banco_final": meta.nome_banco_final,
        "tamanho_bytes": meta.tamanho_bytes,
        "inspecao": meta.inspecao,
    }
    arquivo_meta.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def carregar_metadados_staging(job_id: str) -> tuple[Path, JobStagingMetadata]:
    pasta_job = obter_pasta_staging_raiz() / job_id
    arquivo_meta = pasta_job / "job_meta.json"
    if not pasta_job.is_dir() or not arquivo_meta.is_file():
        raise FileNotFoundError(
            "Sessão de importação não encontrada ou expirada. Envie o arquivo novamente."
        )

    bruto = json.loads(arquivo_meta.read_text(encoding="utf-8"))
    caminho_banco = Path(bruto["arquivo_banco_staging"])
    if not caminho_banco.is_file():
        raise FileNotFoundError(
            "Arquivo temporário da importação não está mais disponível. Envie novamente."
        )

    return pasta_job, JobStagingMetadata(
        job_id=bruto["job_id"],
        arquivo_original=bruto["arquivo_original"],
        arquivo_banco_staging=bruto["arquivo_banco_staging"],
        nome_banco_final=bruto["nome_banco_final"],
        tamanho_bytes=int(bruto["tamanho_bytes"]),
        inspecao=bruto["inspecao"],
    )


def remover_staging(job_id: str) -> bool:
    pasta_job = obter_pasta_staging_raiz() / job_id
    if not pasta_job.exists():
        return False
    shutil.rmtree(pasta_job, ignore_errors=True)
    return True


def inspecionar_schema_gpkg(
    caminho_banco: str | Path,
    reportar: ReportarProgresso | None = None,
    inicio_faixa: float = 88,
    fim_faixa: float = 98,
) -> dict[str, Any]:
    """
    Inspeciona um arquivo .gpkg contra o contrato de tabelas e colunas dos módulos do SAFA.
    Não altera o arquivo. Devolve diagnóstico detalhado por tabela e por módulo.
    """
    caminho_str = str(caminho_banco)
    caminho_obj = Path(caminho_str)
    avancar_faixa(
        reportar,
        "schema",
        "Conferindo o schema",
        inicio_faixa,
        inicio_faixa + (fim_faixa - inicio_faixa) * 0.15,
        0,
        "Lendo tabelas e colunas do arquivo",
    )
    tabelas_encontradas = listar_tabelas_e_colunas_gpkg(caminho_str)

    resumo_modulos: dict[str, dict[str, Any]] = {
        slug: {
            "modulo": slug,
            "nome": nome_exibicao,
            "status": "ok",
            "tabelas_esperadas": 0,
            "tabelas_ok": 0,
            "tabelas_ausentes": [],
            "tabelas_incompletas": [],
            "critico": False,
        }
        for slug, nome_exibicao in NOMES_MODULOS_EXIBICAO.items()
    }

    avisos: list[dict[str, Any]] = []
    tabelas_faltantes: list[dict[str, Any]] = []
    tabelas_com_colunas_faltantes: list[dict[str, Any]] = []
    tabelas_ok_count = 0

    for codigo_tabela, definicao in CONTRATO_TABELAS_GPKG.items():
        exigir_continuidade()
        nome_amigavel = definicao["nome"]
        modulos_afetados = definicao["modulos"]
        critica = bool(definicao["critica"])
        colunas_esperadas = definicao["colunas"]

        for mod in modulos_afetados:
            resumo_modulos[mod]["tabelas_esperadas"] += 1

        if codigo_tabela not in tabelas_encontradas:
            item_faltante = {
                "tabela": codigo_tabela,
                "nome": nome_amigavel,
                "critica": critica,
                "modulos": [NOMES_MODULOS_EXIBICAO.get(m, m) for m in modulos_afetados],
                "colunas_faltantes": list(colunas_esperadas),
            }
            tabelas_faltantes.append(item_faltante)
            avisos.append(
                {
                    "tipo": "tabela_ausente",
                    "severidade": "critico" if critica else "aviso",
                    "tabela": codigo_tabela,
                    "nome_tabela": nome_amigavel,
                    "modulos": item_faltante["modulos"],
                    "mensagem": (
                        f"Tabela '{codigo_tabela}' ({nome_amigavel}) não encontrada no banco."
                    ),
                    "detalhe": f"Impacta: {', '.join(item_faltante['modulos'])}.",
                }
            )
            for mod in modulos_afetados:
                resumo_modulos[mod]["tabelas_ausentes"].append(
                    f"{codigo_tabela} ({nome_amigavel})"
                )
                if critica:
                    resumo_modulos[mod]["critico"] = True
            continue

        colunas_atuais = tabelas_encontradas[codigo_tabela]
        colunas_faltando = [c for c in colunas_esperadas if c not in colunas_atuais]

        if colunas_faltando:
            item_incompleto = {
                "tabela": codigo_tabela,
                "nome": nome_amigavel,
                "critica": critica,
                "modulos": [NOMES_MODULOS_EXIBICAO.get(m, m) for m in modulos_afetados],
                "colunas_faltantes": colunas_faltando,
            }
            tabelas_com_colunas_faltantes.append(item_incompleto)
            avisos.append(
                {
                    "tipo": "colunas_ausentes",
                    "severidade": "critico" if critica else "aviso",
                    "tabela": codigo_tabela,
                    "nome_tabela": nome_amigavel,
                    "modulos": item_incompleto["modulos"],
                    "colunas_faltantes": colunas_faltando,
                    "mensagem": (
                        f"Tabela '{codigo_tabela}' ({nome_amigavel}) sem coluna(s): "
                        f"{', '.join(colunas_faltando)}."
                    ),
                    "detalhe": f"Impacta: {', '.join(item_incompleto['modulos'])}.",
                }
            )
            for mod in modulos_afetados:
                resumo_modulos[mod]["tabelas_incompletas"].append(
                    {
                        "tabela": codigo_tabela,
                        "nome": nome_amigavel,
                        "colunas_faltantes": colunas_faltando,
                    }
                )
                if critica:
                    resumo_modulos[mod]["critico"] = True
        else:
            tabelas_ok_count += 1
            for mod in modulos_afetados:
                resumo_modulos[mod]["tabelas_ok"] += 1

    for mod_info in resumo_modulos.values():
        if mod_info["critico"]:
            mod_info["status"] = "critico"
        elif mod_info["tabelas_ausentes"] or mod_info["tabelas_incompletas"]:
            mod_info["status"] = "aviso"
        else:
            mod_info["status"] = "ok"

    # Diagnóstico de encoding corrompido () nas camadas conhecidas
    encoding_detectado: list[dict[str, Any]] = []
    total_encoding_corrompido = 0
    alvos_encoding = list(ALVOS_CORRECAO_ENCODING)
    total_alvos = max(len(alvos_encoding), 1)
    for indice_alvo, (tabela, coluna) in enumerate(alvos_encoding, start=1):
        avancar_faixa(
            reportar,
            "schema",
            "Conferindo o schema",
            inicio_faixa + (fim_faixa - inicio_faixa) * 0.15,
            fim_faixa,
            indice_alvo / total_alvos,
            f"Acentuação em {tabela}",
        )
        if tabela in tabelas_encontradas and coluna in tabelas_encontradas[tabela]:
            qtd = contar_ocorrencias_encoding_corrompido(caminho_str, tabela, coluna)
            if qtd > 0:
                total_encoding_corrompido += qtd
                encoding_detectado.append(
                    {"tabela": tabela, "coluna": coluna, "registros": qtd}
                )

    municipios_existentes = contar_registros_municipios_gpkg(caminho_str)
    tabelas_extras = sorted(
        t
        for t in tabelas_encontradas
        if t not in CONTRATO_TABELAS_GPKG
        and not t.startswith("gpkg_")
        and not t.startswith("rtree_")
        and t != "municipios"
    )

    total_avisos = len(avisos)
    tem_critico = any(a["severidade"] == "critico" for a in avisos)

    if total_avisos == 0:
        status_validacao = "aprovado"
    elif tem_critico:
        status_validacao = "critico"
    else:
        status_validacao = "com_avisos"

    return {
        "arquivo": caminho_obj.name,
        "tamanho_bytes": caminho_obj.stat().st_size,
        "tamanho_formatado": formatar_tamanho_arquivo(caminho_obj.stat().st_size),
        "status_validacao": status_validacao,
        "possui_avisos": total_avisos > 0,
        "possui_criticos": tem_critico,
        "total_avisos": total_avisos,
        "total_tabelas_banco": len(tabelas_encontradas),
        "total_tabelas_contrato": len(CONTRATO_TABELAS_GPKG),
        "total_tabelas_ok": tabelas_ok_count,
        "municipios_existentes": municipios_existentes,
        "encoding_corrompido_total": total_encoding_corrompido,
        "encoding_detectado": encoding_detectado,
        "tabelas_faltantes": tabelas_faltantes,
        "tabelas_com_colunas_faltantes": tabelas_com_colunas_faltantes,
        "tabelas_extras": tabelas_extras,
        "modulos": list(resumo_modulos.values()),
        "avisos": avisos,
    }


def criar_indices_gpkg(
    caminho_banco: str | Path,
    reportar: ReportarProgresso | None = None,
) -> dict[str, int]:
    """
    Cria índices de performance para NUMEROESTA e CODIGO_CAR em todas as tabelas
    do GeoPackage que possuam essas colunas.
    """
    conexao = sqlite3.connect(str(caminho_banco), timeout=60)
    registrar_conexao_ativa(conexao)
    try:
        cursor = conexao.cursor()
        try:
            exigir_continuidade()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA synchronous=NORMAL")
            cursor.execute("PRAGMA temp_store=MEMORY")
            cursor.execute("PRAGMA cache_size=-200000")

            cursor.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
                """
            )
            tabelas = [str(row[0]) for row in cursor.fetchall()]
            planos: list[tuple[str, str]] = []
            for tabela in tabelas:
                tabela_segura = tabela.replace('"', '""')
                cursor.execute(f'PRAGMA table_info("{tabela_segura}")')
                colunas = {str(col[1]) for col in cursor.fetchall()}
                if "NUMEROESTA" in colunas:
                    planos.append((tabela, "NUMEROESTA"))
                if "CODIGO_CAR" in colunas:
                    planos.append((tabela, "CODIGO_CAR"))

            total_numeroesta = 0
            total_codigo_car = 0
            total_planos = max(len(planos), 1)

            for indice_plano, (tabela, coluna) in enumerate(planos, start=1):
                exigir_continuidade()
                avancar_faixa(
                    reportar,
                    "indices",
                    "Criando índices",
                    6,
                    52,
                    (indice_plano - 1) / total_planos,
                    f"{coluna} em {tabela} ({indice_plano} de {len(planos)})",
                    atual=indice_plano,
                    total=len(planos),
                    unidade="índices",
                    contexto={
                        "tabela": tabela,
                        "coluna": coluna,
                        "acao": "Criando índice",
                        "percentual_item": round(
                            ((indice_plano - 1) / total_planos) * 100, 1
                        ),
                    },
                )
                tabela_segura = tabela.replace('"', '""')
                nome_idx = f"idx_{tabela.lower()}_{coluna.lower()}".replace('"', "")
                cursor.execute(
                    f'CREATE INDEX IF NOT EXISTS "{nome_idx}" ON "{tabela_segura}" ("{coluna}")'
                )
                if coluna == "NUMEROESTA":
                    total_numeroesta += 1
                else:
                    total_codigo_car += 1
                avancar_faixa(
                    reportar,
                    "indices",
                    "Criando índices",
                    6,
                    52,
                    indice_plano / total_planos,
                    f"{coluna} em {tabela} concluído ({indice_plano} de {len(planos)})",
                    atual=indice_plano,
                    total=len(planos),
                    unidade="índices",
                )

            cursor.execute("PRAGMA optimize")
            conexao.commit()

            return {
                "tabelas_analisadas": len(tabelas),
                "indices_numeroesta": total_numeroesta,
                "indices_codigo_car": total_codigo_car,
                "total_indices": total_numeroesta + total_codigo_car,
            }
        finally:
            # Volta para DELETE mesmo em falha, evitando sobras -wal/-shm no Windows
            try:
                cursor.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                cursor.execute("PRAGMA journal_mode=DELETE")
                conexao.commit()
            except sqlite3.Error:
                pass
            cursor.close()
    except sqlite3.OperationalError as exc:
        if "interrupt" in str(exc).lower():
            raise ImportacaoCancelada(
                "Importação cancelada. A base em produção não foi alterada."
            ) from exc
        raise
    finally:
        liberar_conexao_ativa()
        conexao.close()
        remover_sidecars_sqlite(Path(caminho_banco))


def _aplicar_correcoes_fragmentos(texto: str | None) -> str | None:
    if texto is None:
        return None
    novo_texto = texto
    for fragmento, correcao in _FRAGMENTOS_ENCODING_ORDENADOS:
        if fragmento in novo_texto:
            novo_texto = novo_texto.replace(fragmento, correcao)
    return " ".join(novo_texto.split())


def _corrigir_encoding_tabela(
    conn: sqlite3.Connection,
    tabela: str,
    coluna: str,
    ao_avancar=None,
) -> int:
    """
    Corrige fragmentos de encoding corrompido em uma tabela/coluna do .gpkg,
    removendo e restaurando triggers espaciais com segurança em try/finally.

    Percorre a tabela por faixa de rowid e grava cada correção pelo próprio
    rowid. Assim cada registro é lido uma vez, sem um UPDATE por nome distinto.
    """
    cursor = conn.cursor()
    triggers: list[tuple[str, str | None]] = []
    try:
        cursor.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=? LIMIT 1",
            (tabela,),
        )
        if cursor.fetchone() is None:
            return 0

        tabela_segura = tabela.replace('"', '""')
        coluna_segura = coluna.replace('"', '""')
        cursor.execute(f'PRAGMA table_info("{tabela_segura}")')
        colunas = {str(col[1]) for col in cursor.fetchall()}
        if coluna not in colunas:
            return 0

        cursor.execute(
            "SELECT name, sql FROM sqlite_master WHERE type='trigger' AND tbl_name=?",
            (tabela,),
        )
        triggers = [(str(r[0]), r[1]) for r in cursor.fetchall()]

        for nome_trig, _ in triggers:
            trig_segura = nome_trig.replace('"', '""')
            cursor.execute(f'DROP TRIGGER IF EXISTS "{trig_segura}"')
        conn.commit()

        cursor.execute(f'SELECT MAX(rowid) FROM "{tabela_segura}"')
        max_rowid = int(cursor.fetchone()[0] or 0)
        if max_rowid <= 0:
            return 0

        sql_leitura = (
            f'SELECT rowid, "{coluna_segura}" FROM "{tabela_segura}" '
            f'WHERE rowid > ? AND rowid <= ? AND "{coluna_segura}" LIKE ?'
        )
        sql_update = (
            f'UPDATE "{tabela_segura}" SET "{coluna_segura}" = ? WHERE rowid = ?'
        )
        passo = 8_000
        inicio = 0
        alteracoes = 0
        marcador = "%\ufffd%"
        pulso = {"lidos": 0, "corrigidos": 0}
        parar_pulso = threading.Event()

        def _bater_pulso() -> None:
            while not parar_pulso.wait(2.0):
                if ao_avancar is not None:
                    ao_avancar(pulso["lidos"], max_rowid, pulso["corrigidos"])

        pulso_thread = None
        if ao_avancar is not None:
            ao_avancar(0, max_rowid, 0)
            pulso_thread = threading.Thread(target=_bater_pulso, daemon=True)
            pulso_thread.start()

        try:
            while inicio < max_rowid:
                exigir_continuidade()
                fim = min(inicio + passo, max_rowid)
                if ao_avancar is not None:
                    ao_avancar(inicio, max_rowid, alteracoes)
                cursor.execute(sql_leitura, (inicio, fim, marcador))
                lote: list[tuple[str, int]] = []
                for rowid, valor in cursor.fetchall():
                    if valor is None:
                        continue
                    corrigido = _aplicar_correcoes_fragmentos(str(valor))
                    if corrigido is not None and corrigido != valor:
                        lote.append((corrigido, int(rowid)))
                if lote:
                    cursor.executemany(sql_update, lote)
                    alteracoes += len(lote)
                    conn.commit()
                inicio = fim
                pulso["lidos"] = inicio
                pulso["corrigidos"] = alteracoes
                if ao_avancar is not None:
                    ao_avancar(inicio, max_rowid, alteracoes)
        finally:
            parar_pulso.set()
            if pulso_thread is not None:
                pulso_thread.join(timeout=1.0)

        return alteracoes
    finally:
        # Garante recriação das triggers mesmo em caso de erro durante o UPDATE
        falhas_restore: list[str] = []
        for nome_trig, sql_trig in triggers:
            if not sql_trig:
                continue
            try:
                cursor.execute(sql_trig)
            except sqlite3.Error:
                falhas_restore.append(nome_trig)
        try:
            conn.commit()
        except sqlite3.Error:
            pass
        cursor.close()
        if falhas_restore:
            raise RuntimeError(
                "Não foi possível restaurar triggers espaciais após o saneamento: "
                + ", ".join(falhas_restore)
            )


def corrigir_encoding_gpkg(
    caminho_banco: str | Path,
    reportar: ReportarProgresso | None = None,
) -> dict[str, Any]:
    """Executa saneamento de acentuação corrompida nas tabelas configuradas."""
    conn = sqlite3.connect(str(caminho_banco), timeout=60)
    registrar_conexao_ativa(conn)
    detalhes: list[dict[str, Any]] = []
    total_corrigidos = 0
    alvos = list(ALVOS_CORRECAO_ENCODING)
    total_alvos = max(len(alvos), 1)
    itens = []
    for tabela_item, coluna_item in alvos:
        nome_item = str(
            (CONTRATO_TABELAS_GPKG.get(tabela_item) or {}).get("nome") or tabela_item
        )
        itens.append(
            {
                "id": f"{tabela_item}:{coluna_item}",
                "tabela": tabela_item,
                "nome": nome_item,
                "coluna": coluna_item,
                "status": "pendente",
                "percentual": 0.0,
                "lidos": 0,
                "total": 0,
                "corrigidos": 0,
            }
        )
    try:
        for indice_alvo, (tabela, coluna) in enumerate(alvos, start=1):
            exigir_continuidade()
            base = (indice_alvo - 1) / total_alvos
            fatia = 1 / total_alvos

            nome_tabela = str(
                (CONTRATO_TABELAS_GPKG.get(tabela) or {}).get("nome") or tabela
            )
            for indice_item, item in enumerate(itens, start=1):
                if indice_item < indice_alvo:
                    item["status"] = "feito"
                    item["percentual"] = 100.0
                elif indice_item == indice_alvo:
                    item["status"] = "atual"
                else:
                    item["status"] = "pendente"

            def _ao_avancar(
                lidos: int,
                total_lidos: int,
                corrigidos: int,
                *,
                _base: float = base,
                _fatia: float = fatia,
                _tabela: str = tabela,
                _coluna: str = coluna,
                _indice: int = indice_alvo,
                _nome: str = nome_tabela,
                _itens: list = itens,
            ) -> None:
                fracao_tabela = (lidos / total_lidos) if total_lidos else 1
                percentual_tabela = round(fracao_tabela * 100, 1)
                _itens[_indice - 1]["percentual"] = percentual_tabela
                _itens[_indice - 1]["lidos"] = lidos
                _itens[_indice - 1]["total"] = total_lidos
                _itens[_indice - 1]["corrigidos"] = corrigidos
                avancar_faixa(
                    reportar,
                    "encoding",
                    "Corrigindo acentuação",
                    62,
                    74,
                    _base + _fatia * fracao_tabela,
                    (
                        f"{_tabela} · {_nome} · {_coluna} · "
                        f"{lidos} de {total_lidos} registros · "
                        f"{percentual_tabela}% da tabela · "
                        f"{corrigidos} corrigidos"
                    ),
                    atual=lidos,
                    total=total_lidos,
                    unidade="registros",
                    contexto={
                        "tabela": _tabela,
                        "nome": _nome,
                        "coluna": _coluna,
                        "acao": "Corrigindo acentuação",
                        "percentual_item": percentual_tabela,
                        "corrigidos": corrigidos,
                        "indice": _indice,
                        "total_itens": len(alvos),
                    },
                    itens=[dict(item) for item in _itens],
                )

            avancar_faixa(
                reportar,
                "encoding",
                "Corrigindo acentuação",
                62,
                74,
                base,
                f"{tabela} · {nome_tabela} · {coluna} · abrindo a tabela",
                atual=0,
                total=None,
                unidade="registros",
                contexto={
                    "tabela": tabela,
                    "nome": nome_tabela,
                    "coluna": coluna,
                    "acao": "Corrigindo acentuação",
                    "percentual_item": 0,
                    "corrigidos": 0,
                    "indice": indice_alvo,
                    "total_itens": len(alvos),
                },
                itens=itens,
            )
            qtd = _corrigir_encoding_tabela(
                conn, tabela, coluna, ao_avancar=_ao_avancar
            )
            itens[indice_alvo - 1]["status"] = "feito"
            itens[indice_alvo - 1]["percentual"] = 100.0
            itens[indice_alvo - 1]["corrigidos"] = qtd
            total_corrigidos += qtd
            detalhes.append({"tabela": tabela, "coluna": coluna, "corrigidos": qtd})
            avancar_faixa(
                reportar,
                "encoding",
                "Corrigindo acentuação",
                62,
                74,
                indice_alvo / total_alvos,
                f"{tabela} · {nome_tabela} · {coluna} · {qtd} nomes corrigidos",
                atual=itens[indice_alvo - 1].get("total") or 0,
                total=itens[indice_alvo - 1].get("total") or 0,
                unidade="registros",
                contexto={
                    "tabela": tabela,
                    "nome": nome_tabela,
                    "coluna": coluna,
                    "acao": "Tabela concluída",
                    "percentual_item": 100,
                    "corrigidos": qtd,
                    "indice": indice_alvo,
                    "total_itens": len(alvos),
                },
                itens=itens,
            )
    except sqlite3.OperationalError as exc:
        if "interrupt" in str(exc).lower():
            raise ImportacaoCancelada(
                "Importação cancelada. A base em produção não foi alterada."
            ) from exc
        raise
    finally:
        liberar_conexao_ativa()
        conn.close()

    return {"total_corrigidos": total_corrigidos, "detalhes": detalhes}


def executar_pipeline_pos_importacao(
    caminho_banco: str | Path,
    reportar: ReportarProgresso | None = None,
) -> dict[str, Any]:
    """
    Executa todas as etapas de preparação do .gpkg antes de colocá-lo em produção:
    1) Índices (NUMEROESTA / CODIGO_CAR / optimize)
    2) Importação da tabela municípios (Excel -> .gpkg)
    3) Correção de encoding corrompido preservando triggers
    """
    caminho = Path(caminho_banco)

    exigir_continuidade()
    resumo_indices = criar_indices_gpkg(caminho, reportar=reportar)
    exigir_continuidade()
    avancar_faixa(
        reportar,
        "municipios",
        "Importando municípios",
        52,
        62,
        0,
        "Lendo a planilha e gravando a tabela municipios",
    )
    municipios_lidos = importar_municipios_excel_para_banco(caminho)
    exigir_continuidade()
    avancar_faixa(
        reportar,
        "municipios",
        "Importando municípios",
        52,
        62,
        1,
        f"{municipios_lidos} municípios lidos",
    )
    resumo_encoding = corrigir_encoding_gpkg(caminho, reportar=reportar)

    return {
        "indices": resumo_indices,
        "municipios_importados": municipios_lidos,
        "encoding": resumo_encoding,
    }


def copiar_arquivo_com_progresso(
    origem: Path,
    destino: Path,
    reportar: ReportarProgresso | None = None,
) -> None:
    """Copia o .gpkg em blocos para o backup, publicando bytes já copiados."""
    total = origem.stat().st_size
    copiado = 0
    bloco = 8 * 1024 * 1024
    destino.parent.mkdir(parents=True, exist_ok=True)
    with origem.open("rb") as entrada, destino.open("wb") as saida:
        while True:
            exigir_continuidade()
            pedaco = entrada.read(bloco)
            if not pedaco:
                break
            saida.write(pedaco)
            copiado += len(pedaco)
            avancar_faixa(
                reportar,
                "backup",
                "Gerando backup da base atual",
                74,
                92,
                (copiado / total) if total else 1,
                f"{formatar_tamanho_arquivo(copiado)} de {formatar_tamanho_arquivo(total)}",
            )
    shutil.copystat(origem, destino)


def _rotacionar_backups(pasta_backups: Path) -> None:
    arquivos = sorted(
        (p for p in pasta_backups.glob("backup_*.gpkg") if p.is_file()),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for antigo in arquivos[MAX_BACKUPS_MANTIDOS:]:
        try:
            antigo.unlink()
            remover_sidecars_sqlite(antigo)
        except OSError:
            continue

    # Residuais são cópias da base anterior que não puderam ser apagadas na hora.
    # O backup oficial já existe; tenta limpar para não acumular arquivos de ~20 GB.
    for residual in pasta_backups.glob("residual_*.gpkg"):
        try:
            residual.unlink()
            remover_sidecars_sqlite(residual)
        except OSError:
            continue


def _resolver_destino_ativacao(nome_banco_final: str) -> tuple[Path, bool]:
    """
    Decide o caminho final do .gpkg com base em settings.GPKG_DB_PATH.
    Retorna (caminho_destino, modo_arquivo_fixo).
    """
    gpkg_cfg = str(getattr(settings, "GPKG_DB_PATH", "") or "").strip()
    if gpkg_cfg:
        candidato = Path(gpkg_cfg)
        if candidato.suffix.lower() == ".gpkg":
            candidato.parent.mkdir(parents=True, exist_ok=True)
            return candidato, True

    pasta_destino = Path(gpkg_cfg) if gpkg_cfg else INSTANCE_DIR
    pasta_destino.mkdir(parents=True, exist_ok=True)
    nome_limpo = Path(nome_banco_final).name
    if not nome_limpo.lower().endswith(".gpkg"):
        nome_limpo = f"{nome_limpo}.gpkg"
    return pasta_destino / nome_limpo, False


def ativar_arquivo_gpkg(
    caminho_staging: str | Path,
    nome_banco_final: str,
    reportar: ReportarProgresso | None = None,
) -> ResultadoAtivacaoGpkg:
    """
    Faz backup do .gpkg ativo (quando existir), promove o novo .gpkg para produção
    e invalida caches de conexão e municípios.
    """
    exigir_continuidade()
    origem = Path(caminho_staging)
    destino, modo_arquivo_fixo = _resolver_destino_ativacao(nome_banco_final)
    pasta_backups = obter_pasta_backups()
    caminho_backup: Path | None = None
    caminho_anterior: Path | None = None

    liberar_gpkg_para_troca_arquivo()

    try:
        ativo_atual = obter_caminho_gpkg_ativo()
    except FileNotFoundError:
        ativo_atual = None

    if ativo_atual is not None and ativo_atual.is_file():
        caminho_anterior = ativo_atual
        _checkpoint_e_liberar_arquivo(ativo_atual)
        stamp = time.strftime("%Y%m%d_%H%M%S")
        destino_backup = pasta_backups / f"backup_{stamp}_{ativo_atual.name}"
        try:
            _executar_com_retry_arquivo(
                lambda: copiar_arquivo_com_progresso(
                    ativo_atual, destino_backup, reportar=reportar
                ),
                "Não foi possível gerar backup do banco atual antes da troca.",
            )
            caminho_backup = destino_backup
            _rotacionar_backups(pasta_backups)
        except OSError as exc:
            raise RuntimeError(
                f"Não foi possível gerar backup do banco atual antes da troca: {exc}"
            ) from exc

    exigir_continuidade()
    _checkpoint_e_liberar_arquivo(origem)
    avancar_faixa(
        reportar,
        "ativacao",
        "Ativando a nova base",
        92,
        97,
        0.2,
        "Substituindo o arquivo .gpkg em produção",
    )

    if modo_arquivo_fixo:
        temp_destino = destino.with_name(f".tmp_{destino.name}")
        _executar_com_retry_arquivo(
            lambda: shutil.move(str(origem), str(temp_destino)),
            "Não foi possível preparar o arquivo temporário da nova base.",
        )
        try:
            _executar_com_retry_arquivo(
                lambda: os.replace(str(temp_destino), str(destino)),
                "Não foi possível ativar o novo arquivo .gpkg.",
            )
        except Exception:
            if temp_destino.exists() and not origem.exists():
                try:
                    shutil.move(str(temp_destino), str(origem))
                except OSError:
                    pass
            raise
        remover_sidecars_sqlite(destino)
    else:
        # Evita sobrescrever arquivo em uso no Windows se tiver o mesmo nome
        if destino.exists():
            stamp = time.strftime("%Y%m%d_%H%M%S")
            destino = destino.with_name(f"{destino.stem}_{stamp}.gpkg")

        _executar_com_retry_arquivo(
            lambda: shutil.move(str(origem), str(destino)),
            "Não foi possível promover a nova base para a pasta de produção.",
        )
        # Garante mtime mais recente para obter_caminho_gpkg_ativo() selecionar esta base
        agora = time.time()
        os.utime(destino, (agora, agora))
        remover_sidecars_sqlite(destino)

        # Remove eventuais .gpkg anteriores da pasta instance/ (best-effort com retry)
        for outro in destino.parent.glob("*.gpkg"):
            if outro.resolve() == destino.resolve():
                continue
            try:
                _checkpoint_e_liberar_arquivo(outro)
                _executar_com_retry_arquivo(
                    lambda caminho=outro: caminho.unlink(),
                    f"Não foi possível remover a base anterior {outro.name}.",
                )
                remover_sidecars_sqlite(outro)
            except (OSError, RuntimeError):
                try:
                    residual = pasta_backups / f"residual_{int(time.time())}_{outro.name}"
                    shutil.move(str(outro), str(residual))
                    _rotacionar_backups(pasta_backups)
                except OSError:
                    continue

    avancar_faixa(
        reportar,
        "ativacao",
        "Ativando a nova base",
        92,
        97,
        1,
        "Arquivo novo no lugar. Gravando o controle da atualização",
    )
    invalidar_cache_gpkg()
    get_municipios_dict(forcar_recarregar=True)
    return ResultadoAtivacaoGpkg(
        caminho_ativo=destino,
        caminho_backup=caminho_backup,
        caminho_anterior=caminho_anterior,
    )


def reverter_ativacao_gpkg(
    *,
    caminho_ativo: Path,
    caminho_backup: Path | None,
    caminho_anterior: Path | None,
) -> None:
    """Restaura o .gpkg anterior a partir do backup se o registro em validacion.db falhar."""
    liberar_gpkg_para_troca_arquivo()
    _checkpoint_e_liberar_arquivo(caminho_ativo)

    destino_restauracao = caminho_anterior or caminho_ativo

    if caminho_backup is not None and caminho_backup.is_file():
        def _restaurar() -> None:
            if (
                caminho_ativo.exists()
                and caminho_ativo.resolve() != destino_restauracao.resolve()
            ):
                caminho_ativo.unlink()
                remover_sidecars_sqlite(caminho_ativo)
            shutil.copy2(caminho_backup, destino_restauracao)

        _executar_com_retry_arquivo(
            _restaurar,
            "Não foi possível restaurar o backup da base após falha no registro.",
        )
        agora = time.time()
        os.utime(destino_restauracao, (agora, agora))
        remover_sidecars_sqlite(destino_restauracao)
    elif caminho_ativo.exists() and caminho_anterior is None:
        _executar_com_retry_arquivo(
            lambda: caminho_ativo.unlink(),
            "Não foi possível remover a base parcialmente ativada.",
        )
        remover_sidecars_sqlite(caminho_ativo)

    invalidar_cache_gpkg()
    get_municipios_dict(forcar_recarregar=True)