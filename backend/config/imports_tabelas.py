# backend\config\imports_tabelas.py
"""Registro centralizado da criação/atualização de tabelas do banco fixo."""

from backend.models.auditoria.auditoria_pesquisa import criar_tabela_auditoria_pesquisa
from backend.models.auth import criar_tabela_usuarios
from backend.models.calculo_distancia import criar_tabela_calculos_distancia
from backend.models.car_automatico import inicializar_tabelas_car_automatico
from backend.models.car_estadual_federal.car_estadual_federal import (
    criar_tabela_contexto_pesquisa,
)
from backend.models.trabalho_escravo import criar_tabela_trabalho_escravo
from backend.models.trabalho_escravo.pesquisa_trabalho_escravo import (
    criar_tabela_pesquisas_trabalho_escravo,
)
from backend.models.importar_banco import criar_tabela_controle_base_gpkg

############################################
# --- Inicialização das tabelas por domínio ---
############################################


def criar_tabelas() -> None:
    """Cria e atualiza as tabelas necessárias no banco validacion.db."""
    criar_tabela_usuarios()
    criar_tabela_calculos_distancia()
    criar_tabela_trabalho_escravo()
    criar_tabela_pesquisas_trabalho_escravo()
    criar_tabela_auditoria_pesquisa()
    criar_tabela_contexto_pesquisa()
    inicializar_tabelas_car_automatico()
    criar_tabela_controle_base_gpkg()
