# backend/routes/importar_banco/configs.py
"""Contrato de schema esperado no .gpkg por módulo e dicionário de saneamento."""

from typing import TypedDict

MODULO_IMPORTAR_BANCO = "importar_banco"

EXTENSOES_PERMITIDAS_GPKG: frozenset[str] = frozenset({".gpkg", ".sqlite", ".zip"})
EXTENSOES_BANCO_EXTRAIDO: tuple[str, ...] = (".gpkg", ".sqlite")

STAGING_DIR_NAME = "_staging_gpkg"
BACKUP_DIR_NAME = "_backups_gpkg"
MAX_BACKUPS_MANTIDOS = 1
STAGING_TTL_SEGUNDOS = 2 * 60 * 60  # 2 horas


class DefinicaoTabelaGpkg(TypedDict):
    nome: str
    modulos: list[str]
    critica: bool
    colunas: list[str]


NOMES_MODULOS_EXIBICAO: dict[str, str] = {
    "analise_imovel_rural": "Análise Ambiental de Imóvel Rural",
    "boi_na_linha": "Programa Boi na Linha",
    "protocolo_primi": "Protocolo PRIMI",
}

# Contrato unificado das tabelas e colunas reais consultadas no .gpkg pelos módulos do SAFA
CONTRATO_TABELAS_GPKG: dict[str, DefinicaoTabelaGpkg] = {
    "61010100": {
        "nome": "ATP SIMCAR",
        "modulos": ["analise_imovel_rural", "boi_na_linha", "protocolo_primi"],
        "critica": True,
        "colunas": [
            "CODIGO_CAR",
            "NUMEROESTA",
            "NOMEPROPRI",
            "MUNICIPIO_",
            "SITUACAO",
            "AREA_HA",
            "MODULOS_FI",
            "REQUERIMEN",
        ],
    },
    "61010101": {
        "nome": "ATP SIMCAR INICIAL / COMPARAÇÃO",
        "modulos": ["boi_na_linha", "protocolo_primi"],
        "critica": True,
        "colunas": ["NUMEROESTA", "AREA_HA"],
    },
    "61010200": {
        "nome": "AUTEX",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "TITULO", "ATIVACAO", "VENCIMENTO", "PROCESSO", "AREA_HA", "SITUACAO"],
    },
    "61010300": {
        "nome": "AD",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "TITULO_AD", "ATIVACAO", "VENCIMENTO", "PROCESSO", "AREA_HA", "SITUACAO", "LINK_PDF"],
    },
    "61010400": {
        "nome": "AEF",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "TITULO_AEF", "ATIVACAO", "VENCIMENTO", "PROCESSO", "AREA_HA", "SITUACAO"],
    },
    "61010500": {
        "nome": "DLA",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "NUMERODLA", "DATAEMISSA", "DATAVALIDA", "AREA", "SITUACAO", "CODDLA"],
    },
    "61010600": {
        "nome": "AQC",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "NUMERO_TIT", "ATIVACAO", "VENCIMENTO", "PROCESSO", "AREA_HA", "SITUACAO", "PDF_DOCUME"],
    },
    "61010700": {
        "nome": "APF",
        "modulos": ["analise_imovel_rural", "boi_na_linha", "protocolo_primi"],
        "critica": True,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "NUMERO_APF", "AREA_HECTA", "SITUACAO_A"],
    },
    "61010800": {
        "nome": "ARCP",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "AUTORIZACA", "DATA_EMISS", "VENCIMENTO", "PROCESSO", "AREA_DECLA", "STATUS"],
    },
    "61010900": {
        "nome": "ÁREA EMBARGADA SEMA-MT",
        "modulos": ["analise_imovel_rural", "boi_na_linha", "protocolo_primi"],
        "critica": True,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "T_EMBARGO", "DAT_LAVRAT", "N_PROCESSO", "PROPRIEDAD", "AREA_HA"],
    },
    "61011000": {
        "nome": "ÁREA EMBARGADA SIGA POLÍGONO SEMA-MT",
        "modulos": ["analise_imovel_rural", "boi_na_linha", "protocolo_primi"],
        "critica": True,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "NUMERO_AUT", "DATA_DO_AU", "NUMERO_PRO", "NOME_FANTA", "QUANTIDADE"],
    },
    "61011100": {
        "nome": "ÁREA EMBARGADA SIGA PONTO SEMA-MT",
        "modulos": ["analise_imovel_rural", "boi_na_linha", "protocolo_primi"],
        "critica": True,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "NUMERO_AUT", "DATA_DO_AU", "NUMERO_PRO", "NOME_FANTA", "QUANTIDADE"],
    },
    "10020300": {
        "nome": "ÁREA EMBARGADA IBAMA",
        "modulos": ["analise_imovel_rural", "boi_na_linha", "protocolo_primi"],
        "critica": True,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "num_tad", "dat_embarg", "num_proces", "nome_imove", "qtd_area_d"],
    },
    "61011200": {
        "nome": "TERRAS INDÍGENAS",
        "modulos": ["analise_imovel_rural", "boi_na_linha", "protocolo_primi"],
        "critica": True,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "NOMETI", "ETNIA", "SITJURIDIC"],
    },
    "61011300": {
        "nome": "TI ENTORNO",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "NOMETI", "ETNIA", "SITJURIDIC"],
    },
    "61011400": {
        "nome": "USO RESTRITO",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "NOME", "CATEGORIA"],
    },
    "61011500": {
        "nome": "UNIDADE CONSERVAÇÃO",
        "modulos": ["analise_imovel_rural", "boi_na_linha", "protocolo_primi"],
        "critica": True,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "NOME", "CATEGORIA"],
    },
    "61011600": {
        "nome": "ZONA DE AMORTECIMENTO",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "NOME", "CATEGORIA"],
    },
    "10060300": {
        "nome": "QUILOMBO",
        "modulos": ["analise_imovel_rural", "boi_na_linha", "protocolo_primi"],
        "critica": True,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "nm_comunid", "nr_process"],
    },
    "61011700": {
        "nome": "AUTUAÇÕES",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "PROCESSO", "NUMERO", "DATA_EMISS", "AREA_DESMA", "SITUACAO"],
    },
    "61011800": {
        "nome": "AUTUAÇÕES SIGA POLÍGONOS",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "NUMERO_PRO", "NUMERO_AUT", "DATA_DO_AU", "QUANTIDADE", "SITUACAO"],
    },
    "61011900": {
        "nome": "AUTUAÇÕES SIGA PONTO",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "NUMERO_PRO", "NUMERO_AUT", "DATA_DO_AU", "QUANTIDADE", "SITUACAO"],
    },
    "61012100": {
        "nome": "LI ATIVA",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "TITULO_NUM", "MUNICIPIO", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    },
    "61012200": {
        "nome": "LI",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "TITULO_NUM", "ATIVIDADE_", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    },
    "61012300": {
        "nome": "LAC ATIVA",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "NUMERO", "ATIVIDADE", "DATA_EMISS", "DATA_VALID"],
    },
    "61012400": {
        "nome": "LAC",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "NUMERO", "ATIVIDADE", "DATA_EMISS", "DATA_VALID"],
    },
    "61012500": {
        "nome": "LO",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "TITULO_NUM", "ATIVIDADE_", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    },
    "61012600": {
        "nome": "LO ATIVA",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "TITULO_NUM", "ATIVIDADE_", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    },
    "61012700": {
        "nome": "LOP",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "TITULO_NUM", "ATIVIDADE_", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    },
    "61012800": {
        "nome": "LOP ATIVA",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "TITULO_NUM", "ATIVIDADE_", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    },
    "61012900": {
        "nome": "LP",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "TITULO_NUM", "ATIVIDADE_", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    },
    "61013000": {
        "nome": "LP ATIVA",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "TITULO_NUM", "ATIVIDADE_", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    },
    "61013100": {
        "nome": "CAPTAÇÃO INSIGNIFICANTE DE ÁGUA",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "PROCESSO", "VAZAO_OUTO", "EMPREENDIM", "FINALIDADE", "TIPO"],
    },
    "61013200": {
        "nome": "CAPTAÇÃO SUPERFICIAL",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "PROCESSO", "VAZAO_OUTO", "EMPREENDIM", "FINALIDADE", "TIPO"],
    },
    "61013300": {
        "nome": "DILUIÇÃO DE EFLUENTES",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "PROCESSO", "VAZAO_OUTO", "EMPREENDIM", "FINALIDADE", "TIPO"],
    },
    "61013400": {
        "nome": "DRDH",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "PROCESSO", "VAZAO_OUTO", "EMPREENDIM", "FINALIDADE", "TIPO"],
    },
    "10070000": {
        "nome": "SIGMINE",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "PROCESSO", "ANO", "AREA_HA", "FASE", "NOME"],
    },
    "10060100": {
        "nome": "SIGEF",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "parcela_co", "data_submi", "codigo_imo", "nome_area", "registro_m"],
    },
    "10060200": {
        "nome": "SNCI",
        "modulos": ["analise_imovel_rural"],
        "critica": False,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "num_certif", "num_proces", "data_certi", "cod_imovel", "nome_imove", "qtd_area_p"],
    },
    "61019900": {
        "nome": "VERTICE ATP SIMCAR",
        "modulos": ["analise_imovel_rural", "boi_na_linha", "protocolo_primi"],
        "critica": True,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "LATITUDE", "LONGITUDE"],
    },
    "10050100": {
        "nome": "PRODES AMAZÔNIA",
        "modulos": ["analise_imovel_rural", "boi_na_linha", "protocolo_primi"],
        "critica": True,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "year", "image_date", "area_km", "uuid"],
    },
    "10050300": {
        "nome": "PRODES CERRADO",
        "modulos": ["analise_imovel_rural", "protocolo_primi"],
        "critica": True,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "year", "image_date", "area_km", "uuid"],
    },
    "10050600": {
        "nome": "PRODES PANTANAL",
        "modulos": ["analise_imovel_rural", "protocolo_primi"],
        "critica": True,
        "colunas": ["CODIGO_CAR", "NUMEROESTA", "year", "image_date", "area_km", "uuid"],
    },
}

# Regras unificadas de saneamento de encoding corrompido (v1 -> v2)
# \ufffd representa o caractere de substituição U+FFFD ()
FRAGMENTOS_CORRECAO_ENCODING: dict[str, str] = {
    "\ufffdrea": "Área",
    "Prote\ufffd\ufffdo": "Proteção",
    "P\ufffd": "Pé",
    "Guimar\ufffdes": "Guimarães",
    "Apiac\ufffds": "Apiacás",
    "Patrim\ufffdnio": "Patrimônio",
    "C\ufffdrrego": "Córrego",
    "Esta\ufffd\ufffdo": "Estação",
    "Ref\ufffdgio": "Refúgio",
    "Jos\ufffd": "José",
    "F\ufffdlix": "Félix",
    "Pocon\ufffd": "Poconé",
    "Mo\ufffda": "Moça",
    "Z\ufffd": "Zé",
    "Fl\ufffd": "Flô",
    "Ant\ufffdnio": "Antônio",
    "Ribeir\ufffdo": "Ribeirão",
    "Imb\ufffd": "Imbé",
    "\ufffdguas": "Águas",
    "Corr\ufffda": "Corrêa",
    "Cai\ufffdara": "Caiçara",
    "Ecol\ufffdgica": "Ecológica",
    "Biol\ufffdgica": "Biológica",
    "Resist\ufffdncia": "Resistência",
    "s\ufffdtio": "sítio",
    "Mori\ufffd": "Moriá",
    "\ufffdgua": "água",
    "tr\ufffds": "três",
    "irm\ufffdos": "irmãos",
    "Coloniza\ufffd\ufffdo": "Colonização",
    "Esperan\ufffda": "Esperança",
    "Compensa\ufffd\ufffdo": "Compensação",
    "\ufffdGUA": "ÁGUA",
    "\ufffdREA": "ÁREA",
    "Pecu\ufffdria": "Pecuária",
    "La\ufffdse": "Laíse",
    "Pelis\ufffdo": "Pelisão",
    "\ufffdTA\ufffdBA": "ÍTAÚBA",
    "CH\ufffdCARA": "CHÁCARA",
    "\ufffdS\ufffdTIO": "SÍTIO",
    "S\ufffdO": "SÃO",
    "\ufffdRIES": "ÁRIES",
    "N\ufffd": "Nº",
    "\ufffdP.A": "P.A",
    "\ufffdMEGA": "ÔMEGA",
    "PECU\ufffdRIA": "PECUÁRIA",
    "Est\ufffdncia": "Estância",
}

ALVOS_CORRECAO_ENCODING: list[tuple[str, str]] = [
    ("61010100", "NOMEPROPRI"),
    ("61011500", "NOME"),
]