# backend/routes/protocolo_primi/configs.py
"""Configurações de conjuntos, tabelas, colunas e descrições do Protocolo Primi."""

CONJUNTOS_TABELAS_PROTOCOLO_PRIMI: dict[str, list[str]] = {
    "CADASTRO AMBIENTAL RURAL": ["61010100"],
    "EMBARGOS AMBIENTAIS": ["61010900", "61011000", "61011100", "10020300"],
    "TERRAS INDÍGENAS": ["61011200"],
    "DESMATAMENTO ILEGAL": ["10050100", "10050300", "10050600"],
    "QUILOMBOS": ["10060300"],
    "UNIDADE CONSERVAÇÃO": ["61011500"],
}

NOMES_TABELAS_PROTOCOLO_PRIMI: dict[str, str] = {
    "61010100": "ATP SIMCAR",
    "61010700": "APF",
    "61010900": "ÁREA EMBARGADA SEMA-MT",
    "61011000": "ÁREA EMBARGADA SIGA POLÍGONO SEMA-MT",
    "61011100": "ÁREA EMBARGADA SIGA PONTO SEMA-MT",
    "10020300": "ÁREA EMBARGADA IBAMA",
    "61011200": "TERRAS INDÍGENAS",
    "61011500": "UNIDADE CONSERVAÇÃO",
    "10060300": "QUILOMBO",
    "10050100": "PRODES AMAZÔNIA",
    "10050300": "PRODES CERRADO",
    "10050600": "PRODES PANTANAL",
}

COLUNAS_PREVIEW_PROTOCOLO_PRIMI: dict[str, list[str]] = {
    "61010100": [
        "CODIGO_CAR",
        "NUMEROESTA",
        "NOMEPROPRI",
        "MUNICIPIO_",
        "SITUACAO",
        "AREA_HA",
        "MODULOS_FI",
    ],
    "61010900": ["T_EMBARGO", "DAT_LAVRAT", "N_PROCESSO", "PROPRIEDAD", "AREA_HA"],
    "61011000": ["NUMERO_AUT", "DATA_DO_AU", "NUMERO_PRO", "NOME_FANTA", "QUANTIDADE"],
    "61011100": ["NUMERO_AUT", "DATA_DO_AU", "NUMERO_PRO", "NOME_FANTA", "QUANTIDADE"],
    "10020300": ["num_tad", "dat_embarg", "num_proces", "nome_imove", "qtd_area_d"],
    "61011200": ["NOMETI", "ETNIA", "SITJURIDIC"],
    "61011500": ["NOME", "CATEGORIA"],
    "10060300": ["nm_comunid", "nr_process"],
    "10050100": ["year", "image_date", "area_km", "uuid"],
    "10050300": ["year", "image_date", "area_km", "uuid"],
    "10050600": ["year", "image_date", "area_km", "uuid"],
}

EXTRAS_POR_TABELA_PROTOCOLO_PRIMI: dict[str, dict[str, str]] = {
    "61010100": {},
    "61010900": {"VERSÃO": "SEMA-MT"},
    "61011000": {"VERSÃO": "SEMA-MT"},
    "61011100": {"VERSÃO": "SEMA-MT"},
    "10020300": {"VERSÃO": "IBAMA"},
    "61011200": {},
    "61011500": {},
    "10060300": {},
    "10050100": {"VERSÃO": "SEMA-MT"},
    "10050300": {"VERSÃO": "SEMA-MT"},
    "10050600": {"VERSÃO": "SEMA-MT"},
}

NOMES_COLUNAS_POR_TABELA_PROTOCOLO_PRIMI: dict[str, dict[str, str]] = {
    "61010100": {
        "CODIGO_CAR": "SICAR",
        "NUMEROESTA": "SIMCAR",
        "NOMEPROPRI": "IMÓVEL",
        "MUNICIPIO_": "MUNICÍPIO",
        "SITUACAO": "SITUAÇÃO",
        "AREA_HA": "HECTARES",
        "MODULOS_FI": "MÓDULOS FISCAIS",
    },
    "61010900": {
        "T_EMBARGO": "TERMO DE EMBARGO",
        "DAT_LAVRAT": "DATA EMISSÃO",
        "N_PROCESSO": "PROCESSO",
        "PROPRIEDAD": "IMÓVEL",
        "AREA_HA": "HECTARES",
    },
    "61011000": {
        "NUMERO_AUT": "TERMO DE EMBARGO",
        "DATA_DO_AU": "DATA EMISSÃO",
        "NUMERO_PRO": "PROCESSO",
        "NOME_FANTA": "IMÓVEL",
        "QUANTIDADE": "HECTARES",
    },
    "61011100": {
        "NUMERO_AUT": "TERMO DE EMBARGO",
        "DATA_DO_AU": "DATA EMISSÃO",
        "NUMERO_PRO": "PROCESSO",
        "NOME_FANTA": "IMÓVEL",
        "QUANTIDADE": "HECTARES",
    },
    "10020300": {
        "num_tad": "TERMO DE EMBARGO",
        "dat_embarg": "DATA EMISSÃO",
        "num_proces": "PROCESSO",
        "nome_imove": "IMÓVEL",
        "qtd_area_d": "HECTARES",
    },
    "61011200": {
        "NOMETI": "NOME",
        "ETNIA": "ETNIA",
        "SITJURIDIC": "SITUAÇÃO",
    },
    "61011500": {
        "NOME": "NOME",
        "CATEGORIA": "CATEGORIA",
    },
    "10060300": {
        "nm_comunid": "NOME",
        "nr_process": "PROCESSO",
    },
    "10050100": {
        "year": "ANO",
        "image_date": "DATA PROVÁVEL",
        "area_km": "HECTARES",
        "uuid": "IDENTIFICADOR",
    },
    "10050300": {
        "year": "ANO",
        "image_date": "DATA PROVÁVEL",
        "area_km": "HECTARES",
        "uuid": "IDENTIFICADOR",
    },
    "10050600": {
        "year": "ANO",
        "image_date": "DATA PROVÁVEL",
        "area_km": "HECTARES",
        "uuid": "IDENTIFICADOR",
    },
}

DESCRICOES_CONJUNTOS_PROTOCOLO_PRIMI: dict[str, str] = {
    "CADASTRO AMBIENTAL RURAL": (
        "As informações contidas neste campo refletem a consulta à base pública "
        "disponibilizada pela Secretaria de Estado do Meio Ambiente de Mato Grosso - SEMA/MT, "
        "e representam a existência de projetos de cadastro ambiental rural e suas atualizações "
        "de forma distinta. As consultas das bases públicas realizadas por este sistema lançarão "
        "mão da ATUALIZAÇÃO do CAR e não o cadastro classificado como INICIAL."
    ),
    "EMBARGOS AMBIENTAIS": (
        "As informações contidas neste campo refletem a consulta à base pública "
        "disponibilizada pela Secretaria de Estado do Meio Ambiente de Mato Grosso - SEMA/MT e "
        "Instituto do Meio Ambiente e Recursos Naturais Renováveis - IBAMA, e representam a "
        "existência de embargos ambientais ativos associados à última atualização do cadastro "
        "ambiental rural consultado."
    ),
    "TERRAS INDÍGENAS": (
        "Terras Indígenas consultadas nas bases oficiais disponíveis. Os resultados "
        "eventualmente apresentados representam a incidência do cadastro ambiental rural "
        "consultado na base indicada."
    ),
    "DESMATAMENTO ILEGAL": (
        "Dados sobre desmatamento monitorado (PRODES Amazônia, Cerrado e Pantanal) nas "
        "bases disponíveis para avaliação do Protocolo Primi."
    ),
    "QUILOMBOS": (
        "Quilombos consultados na base oficial disponível. Os resultados eventualmente "
        "apresentados representam a incidência do cadastro ambiental rural consultado."
    ),
    "UNIDADE CONSERVAÇÃO": (
        "Unidades de Conservação consultadas na base oficial disponível. Os resultados "
        "eventualmente apresentados representam a incidência do cadastro ambiental rural "
        "consultado."
    ),
    "PRODUTIVIDADE": (
        "Estimativa de produtividade com base na área de pastagem/APF registrada na base."
    ),
}

PREFIXOS_UC_PROTECAO_INTEGRAL: list[str] = [
    "Estação Ecológica",
    "Reserva Biológica",
    "Parque Nacional",
    "Monumento Natural",
    "Refúgio da Vida Silvestre",
    "Refugio da Vida Silvestre",
]

LIMITE_DISTANCIA_KM = 10.0
REDUCAO_MAXIMA_AREA_PCT = 0.10