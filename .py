[1mdiff --git a/backend/config/criar_indices.py b/backend/config/criar_indices.py[m
[1mindex 0254d50..8afef19 100644[m
[1m--- a/backend/config/criar_indices.py[m
[1m+++ b/backend/config/criar_indices.py[m
[36m@@ -7,74 +7,176 @@[m [mimport sqlite3[m
 from backend.utils.database.db_validacion import get_db_connection[m
 [m
 [m
[32m+[m[32mdef _tabela_existe(cursor: sqlite3.Cursor, tabela: str) -> bool:[m
[32m+[m[32m    cursor.execute([m
[32m+[m[32m        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",[m
[32m+[m[32m        (tabela,),[m
[32m+[m[32m    )[m
[32m+[m[32m    return cursor.fetchone() is not None[m
[32m+[m
[32m+[m
[32m+[m[32mdef _colunas_da_tabela(cursor: sqlite3.Cursor, tabela: str) -> set[str]:[m
[32m+[m[32m    cursor.execute(f"PRAGMA table_info({tabela})")[m
[32m+[m[32m    return {col[1] for col in cursor.fetchall()}[m
[32m+[m
[32m+[m
[32m+[m[32mdef _tem_duplicidade([m
[32m+[m[32m    cursor: sqlite3.Cursor,[m
[32m+[m[32m    tabela: str,[m
[32m+[m[32m    colunas: str,[m
[32m+[m[32m) -> bool:[m
[32m+[m[32m    """Detecta duplicidade que impediria um UNIQUE INDEX.[m
[32m+[m
[32m+[m[32m    No SQLite, NULL não entra na regra de unicidade. Por isso a checagem[m
[32m+[m[32m    ignora linhas com qualquer coluna nula, igual ao UNIQUE INDEX.[m
[32m+[m[32m    """[m
[32m+[m[32m    partes = [parte.strip() for parte in colunas.split(",")][m
[32m+[m[32m    nao_nulos = " AND ".join(f"{coluna} IS NOT NULL" for coluna in partes)[m
[32m+[m[32m    agrupamento = ", ".join(partes)[m
[32m+[m[32m    cursor.execute([m
[32m+[m[32m        f"""[m
[32m+[m[32m        SELECT 1[m
[32m+[m[32m        FROM {tabela}[m
[32m+[m[32m        WHERE {nao_nulos}[m
[32m+[m[32m        GROUP BY {agrupamento}[m
[32m+[m[32m        HAVING COUNT(*) > 1[m
[32m+[m[32m        LIMIT 1[m
[32m+[m[32m        """[m
[32m+[m[32m    )[m
[32m+[m[32m    return cursor.fetchone() is not None[m
[32m+[m
[32m+[m
 def criar_indices(cursor: sqlite3.Cursor | None = None) -> None:[m
     """Cria índices para otimizar consultas por módulo em validacion.db."""[m
     print("📊 Criando índices...")[m
 [m
[31m-    indices: list[tuple[str, str, str]] = [[m
[32m+[m[32m    # nome, tabela, colunas, unique[m
[32m+[m[32m    # idx_pesquisas_te_user_modulo_cnpjcpf e idx_pesquisas_te_user_modulo_doc[m
[32m+[m[32m    # cobrem as mesmas colunas. O primeiro é índice de consulta; o segundo[m
[32m+[m[32m    # aplica a regra UNIQUE. Os dois permanecem: se houver duplicidade antiga,[m
[32m+[m[32m    # o UNIQUE é adiado e a consulta continua indexada.[m
[32m+[m[32m    indices: list[tuple[str, str, str, bool]] = [[m
         # AUDITORIA[m
[31m-        ("idx_auditoria_pesquisa_user_id", "auditoria_pesquisa", "user_id"),[m
[31m-        ("idx_auditoria_pesquisa_modulo", "auditoria_pesquisa", "modulo"),[m
[31m-        ("idx_auditoria_pesquisa_acao", "auditoria_pesquisa", "acao"),[m
[31m-        ("idx_auditoria_pesquisa_timestamp", "auditoria_pesquisa", "timestamp"),[m
[32m+[m[32m        ("idx_auditoria_pesquisa_user_id", "auditoria_pesquisa", "user_id", False),[m
[32m+[m[32m        ("idx_auditoria_pesquisa_modulo", "auditoria_pesquisa", "modulo", False),[m
[32m+[m[32m        ("idx_auditoria_pesquisa_acao", "auditoria_pesquisa", "acao", False),[m
[32m+[m[32m        ("idx_auditoria_pesquisa_timestamp", "auditoria_pesquisa", "timestamp", False),[m
         ([m
             "idx_auditoria_pesquisa_modulo_timestamp",[m
             "auditoria_pesquisa",[m
             "modulo, timestamp",[m
[32m+[m[32m            False,[m
         ),[m
         ([m
             "idx_auditoria_pesquisa_user_timestamp",[m
             "auditoria_pesquisa",[m
             "user_id, timestamp",[m
[32m+[m[32m            False,[m
         ),[m
         # USUÁRIOS[m
[31m-        ("idx_usuarios_tipo", "usuarios", "tipo"),[m
[31m-        ("idx_usuarios_ativo", "usuarios", "ativo"),[m
[31m-        ("idx_usuarios_email", "usuarios", "email"),[m
[32m+[m[32m        ("idx_usuarios_tipo", "usuarios", "tipo", False),[m
[32m+[m[32m        ("idx_usuarios_ativo", "usuarios", "ativo", False),[m
[32m+[m[32m        ("idx_usuarios_email", "usuarios", "email", False),[m
         # PESQUISAS DE CÁLCULOS DE DISTÂNCIA[m
         ([m
             "idx_pesquisas_dist_user_id",[m
             "pesquisas_calculos_distancia",[m
             "user_id",[m
[32m+[m[32m            False,[m
         ),[m
         ([m
             "idx_pesquisas_dist_user_modulo",[m
             "pesquisas_calculos_distancia",[m
             "user_id, modulo",[m
[32m+[m[32m            False,[m
         ),[m
         ([m
             "idx_pesquisas_dist_origem_destino",[m
             "pesquisas_calculos_distancia",[m
             "origem, destino",[m
[32m+[m[32m            False,[m
[32m+[m[32m        ),[m
[32m+[m[32m        ([m
[32m+[m[32m            "idx_pesquisas_dist_user_modulo_origem_destino",[m
[32m+[m[32m            "pesquisas_calculos_distancia",[m
[32m+[m[32m            "user_id, modulo, origem, destino",[m
[32m+[m[32m            True,[m
         ),[m
         # TRABALHO ESCRAVO E PESQUISAS[m
[31m-        ("idx_trabalho_escravo_cnpjcpf", "trabalho_escravo", "cnpjcpf"),[m
[31m-        ("idx_trabalho_escravo_uf", "trabalho_escravo", "uf"),[m
[32m+[m[32m        ("idx_trabalho_escravo_cnpjcpf", "trabalho_escravo", "cnpjcpf", False),[m
[32m+[m[32m        ("idx_trabalho_escravo_uf", "trabalho_escravo", "uf", False),[m
         ([m
             "idx_pesquisas_te_user_modulo",[m
             "pesquisas_trabalho_escravo",[m
             "user_id, modulo",[m
[32m+[m[32m            False,[m
         ),[m
         ([m
             "idx_pesquisas_te_user_modulo_cnpjcpf",[m
             "pesquisas_trabalho_escravo",[m
             "user_id, modulo, cnpjcpf",[m
[32m+[m[32m            False,[m
[32m+[m[32m        ),[m
[32m+[m[32m        ([m
[32m+[m[32m            "idx_pesquisas_te_user_modulo_doc",[m
[32m+[m[32m            "pesquisas_trabalho_escravo",[m
[32m+[m[32m            "user_id, modulo, cnpjcpf",[m
[32m+[m[32m            True,[m
[32m+[m[32m        ),[m
[32m+[m[32m        # CONTEXTO CAR ESTADUAL/FEDERAL[m
[32m+[m[32m        ([m
[32m+[m[32m            "idx_pesquisas_car_estadual_federal_user_modulo",[m
[32m+[m[32m            "pesquisas_car_estadual_federal",[m
[32m+[m[32m            "user_id, modulo",[m
[32m+[m[32m            True,[m
         ),[m
[31m-[m
         # CONTROLE BASE GPKG[m
[31m-        ("idx_controle_base_gpkg_ativo", "controle_base_gpkg", "ativo"),[m
[31m-        ("idx_controle_base_gpkg_origem", "controle_base_gpkg", "origem"),[m
[32m+[m[32m        ("idx_controle_base_gpkg_ativo", "controle_base_gpkg", "ativo", False),[m
[32m+[m[32m        ("idx_controle_base_gpkg_origem", "controle_base_gpkg", "origem", False),[m
[32m+[m[32m        # CAR AUTOMÁTICO[m
[32m+[m[32m        ("idx_smtp_config_usuario", "smtp_config", "usuario_id", False),[m
[32m+[m[32m        ([m
[32m+[m[32m            "idx_car_auto_config_usuario",[m
[32m+[m[32m            "car_auto_configuracoes",[m
[32m+[m[32m            "usuario_id",[m
[32m+[m[32m            True,[m
[32m+[m[32m        ),[m
[32m+[m[32m        ("idx_car_auto_usuario", "car_envio_automatico", "usuario_id", False),[m
[32m+[m[32m        ([m
[32m+[m[32m            "idx_car_auto_ativo_envio",[m
[32m+[m[32m            "car_envio_automatico",[m
[32m+[m[32m            "ativo, enviar_auto, status_envio",[m
[32m+[m[32m            False,[m
[32m+[m[32m        ),[m
[32m+[m[32m        ("idx_car_auto_estadual", "car_envio_automatico", "car_estadual", False),[m
     ][m
 [m
     def _aplicar(cur: sqlite3.Cursor) -> None:[m
[31m-        for nome, tabela, colunas in indices:[m
[31m-            try:[m
[31m-                cur.execute([m
[31m-                    f"CREATE INDEX IF NOT EXISTS {nome} ON {tabela}({colunas})"[m
[32m+[m[32m        for nome, tabela, colunas, unico in indices:[m
[32m+[m[32m            if not _tabela_existe(cur, tabela):[m
[32m+[m[32m                print(f"  ⚠️ Tabela {tabela} ausente; índice {nome} adiado.")[m
[32m+[m[32m                continue[m
[32m+[m
[32m+[m[32m            existentes = _colunas_da_tabela(cur, tabela)[m
[32m+[m[32m            necessarias = [parte.strip() for parte in colunas.split(",")][m
[32m+[m[32m            faltando = [coluna for coluna in necessarias if coluna not in existentes][m
[32m+[m[32m            if faltando:[m
[32m+[m[32m                print([m
[32m+[m[32m                    f"  ⚠️ Índice {nome} adiado; faltam colunas: {', '.join(faltando)}"[m
                 )[m
[31m-                print(f"  ✅ Índice {nome}")[m
[31m-            except Exception as e:[m
[31m-                print(f"  ⚠️ Erro ao criar {nome}: {e}")[m
[32m+[m[32m                continue[m
[32m+[m
[32m+[m[32m            if unico and _tem_duplicidade(cur, tabela, colunas):[m
[32m+[m[32m                print([m
[32m+[m[32m                    f"  ⚠️ Índice UNIQUE {nome} adiado; há registros duplicados em {tabela}({colunas})."[m
[32m+[m[32m                )[m
[32m+[m[32m                continue[m
[32m+[m
[32m+[m[32m            tipo = "UNIQUE INDEX" if unico else "INDEX"[m
[32m+[m[32m            cur.execute([m
[32m+[m[32m                f"CREATE {tipo} IF NOT EXISTS {nome} ON {tabela}({colunas})"[m
[32m+[m[32m            )[m
[32m+[m[32m            print(f"  ✅ Índice {nome}")[m
 [m
     if cursor is not None:[m
         _aplicar(cursor)[m
[36m@@ -83,4 +185,4 @@[m [mdef criar_indices(cursor: sqlite3.Cursor | None = None) -> None:[m
             _aplicar(conn.cursor())[m
             conn.commit()[m
 [m
[31m-    print("✅ Índices criados/verificados!")[m
\ No newline at end of file[m
[32m+[m[32m    print("✅ Índices criados/verificados!")[m
