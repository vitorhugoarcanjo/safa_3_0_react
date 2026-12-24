# backend\routes\analise_imovel_rural\configs.py
"""Configurações de conjuntos, tabelas, colunas e descrições da Análise Ambiental."""

CONJUNTOS_TABELAS: dict[str, list[str]] = {
    "CADASTRO AMBIENTAL RURAL": [
        "61010100",
    ],
    "AUTORIZAÇÕES FLORESTAIS": [
        "61010200",
        "61010300",
        "61010400",
        "61010500",
        "61010600",
        "61010700",
        "61010800",
    ],
    "EMBARGOS": [
        "61010900",
        "61011000",
        "61011100",
        "10020300",
    ],
    "ÁREAS ESPECIAIS": [
        "61011200",
        "61011300",
        "61011400",
        "61011500",
        "61011600",
        "10060300",
    ],
    "AUTUAÇÕES": [
        "61011700",
        "61011800",
        "61011900",
    ],
    "LICENÇAS DE ATIVIDADES": [
        "61012100",
        "61012200",
        "61012300",
        "61012400",
        "61012500",
        "61012600",
        "61012700",
        "61012800",
        "61012900",
        "61013000",
    ],
    "OUTORGA DE USO DE ÁGUA": [
        "61013100",
        "61013200",
        "61013300",
        "61013400",
    ],
    "MINERÁRIO": [
        "10070000",
    ],
    "GEORREFERENCIAMENTO": [
        "10060100",
        "10060200",
    ],
    "VÉRTICES": [
        "61019900",
    ],
    "DESMATAMENTO": [
        "10050100",
        "10050300",
        "10050600",
    ],
}

NOMES_TABELAS: dict[str, str] = {
    "61010100": "ATP SIMCAR",
    "61010200": "AUTEX",
    "61010300": "AD",
    "61010400": "AEF",
    "61010500": "DLA",
    "61010600": "AQC",
    "61010700": "APF",
    "61010800": "ARCP",
    "61010900": "ÁREA EMBARGADA SEMA-MT",
    "61011000": "ÁREA EMBARGADA SIGA POLÍGONO SEMA-MT",
    "61011100": "ÁREA EMBARGADA SIGA PONTO SEMA-MT",
    "10020300": "ÁREA EMBARGADA IBAMA",
    "61011200": "TERRAS INDÍGENAS",
    "61011300": "TI ENTORNO",
    "61011400": "USO RESTRITO",
    "61011500": "UNIDADE CONSERVAÇÃO",
    "61011600": "ZONA DE AMORTECIMENTO",
    "10060300": "QUILOMBO",
    "61011700": "AUTUAÇÕES",
    "61011800": "AUTUAÇÕES SIGA POLÍGONOS",
    "61011900": "AUTUAÇÕES SIGA PONTO",
    "61012100": "LI ATIVA",
    "61012200": "LI",
    "61012300": "LAC ATIVA",
    "61012400": "LAC",
    "61012500": "LO",
    "61012600": "LO ATIVA",
    "61012700": "LOP",
    "61012800": "LOP ATIVA",
    "61012900": "LP",
    "61013000": "LP ATIVA",
    "61013100": "CAPTAÇÃO INSIGNIFICANTE DE ÁGUA",
    "61013200": "CAPTAÇÃO SUPERFICIAL",
    "61013300": "DILUIÇÃO DE EFLUENTES",
    "61013400": "DRDH",
    "10070000": "SIGMINE",
    "10060100": "SIGEF",
    "10060200": "SNCI",
    "61019900": "VERTICE ATP SIMCAR",
    "10050100": "PRODES AMAZÔNIA",
    "10050300": "PRODES CERRADO",
    "10050600": "PRODES PANTANAL",
}

COLUNAS_PREVIEW: dict[str, list[str]] = {
    "61010100": ["CODIGO_CAR", "NUMEROESTA", "NOMEPROPRI", "MUNICIPIO_", "SITUACAO", "AREA_HA", "MODULOS_FI"],
    "61010200": ["TITULO", "ATIVACAO", "VENCIMENTO", "PROCESSO", "AREA_HA", "SITUACAO"],
    "61010300": ["TITULO_AD", "ATIVACAO", "VENCIMENTO", "PROCESSO", "AREA_HA", "SITUACAO", "LINK_PDF"],
    "61010400": ["TITULO_AEF", "ATIVACAO", "VENCIMENTO", "PROCESSO", "AREA_HA", "SITUACAO"],
    "61010500": ["NUMERODLA", "DATAEMISSA", "DATAVALIDA", "AREA", "SITUACAO"],
    "61010600": ["NUMERO_TIT", "ATIVACAO", "VENCIMENTO", "PROCESSO", "AREA_HA", "SITUACAO", "PDF_DOCUME"],
    "61010700": ["NUMERO_APF", "AREA_HECTA", "SITUACAO_A"],
    "61010800": ["AUTORIZACA", "DATA_EMISS", "VENCIMENTO", "PROCESSO", "AREA_DECLA", "STATUS"],
    "61010900": ["T_EMBARGO", "DAT_LAVRAT", "N_PROCESSO", "PROPRIEDAD", "AREA_HA"],
    "61011000": ["NUMERO_AUT", "DATA_DO_AU", "NUMERO_PRO", "NOME_FANTA", "QUANTIDADE"],
    "61011100": ["NUMERO_AUT", "DATA_DO_AU", "NUMERO_PRO", "NOME_FANTA", "QUANTIDADE"],
    "10020300": ["num_tad", "dat_embarg", "num_proces", "nome_imove", "qtd_area_d"],
    "61011200": ["NOMETI", "ETNIA", "SITJURIDIC"],
    "61011300": ["NOMETI", "ETNIA", "SITJURIDIC"],
    "61011400": ["NOME", "CATEGORIA"],
    "61011500": ["NOME", "CATEGORIA"],
    "61011600": ["NOME", "CATEGORIA"],
    "10060300": ["nm_comunid", "nr_process"],
    "61011700": ["PROCESSO", "NUMERO", "DATA_EMISS", "AREA_DESMA", "SITUACAO"],
    "61011800": ["NUMERO_PRO", "NUMERO_AUT", "DATA_DO_AU", "QUANTIDADE", "SITUACAO"],
    "61011900": ["NUMERO_PRO", "NUMERO_AUT", "DATA_DO_AU", "QUANTIDADE", "SITUACAO"],
    "61012100": ["TITULO_NUM", "MUNICIPIO", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    "61012200": ["TITULO_NUM", "ATIVIDADE_", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    "61012300": ["NUMERO", "ATIVIDADE", "DATA_EMISS", "DATA_VALID"],
    "61012400": ["NUMERO", "ATIVIDADE", "DATA_EMISS", "DATA_VALID"],
    "61012500": ["TITULO_NUM", "ATIVIDADE_", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    "61012600": ["TITULO_NUM", "ATIVIDADE_", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    "61012700": ["TITULO_NUM", "ATIVIDADE_", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    "61012800": ["TITULO_NUM", "ATIVIDADE_", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    "61012900": ["TITULO_NUM", "ATIVIDADE_", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    "61013000": ["TITULO_NUM", "ATIVIDADE_", "DATA_APROV", "DATA_VENCI", "PDF_DOCUME"],
    "61013100": ["PROCESSO", "VAZAO_OUTO", "EMPREENDIM", "FINALIDADE", "TIPO"],
    "61013200": ["PROCESSO", "VAZAO_OUTO", "EMPREENDIM", "FINALIDADE", "TIPO"],
    "61013300": ["PROCESSO", "VAZAO_OUTO", "EMPREENDIM", "FINALIDADE", "TIPO"],
    "61013400": ["PROCESSO", "VAZAO_OUTO", "EMPREENDIM", "FINALIDADE", "TIPO"],
    "10070000": ["PROCESSO", "ANO", "AREA_HA", "FASE", "NOME"],
    "10060100": ["parcela_co", "data_submi", "codigo_imo", "nome_area", "registro_m"],
    "10060200": ["num_certif", "num_proces", "data_certi", "cod_imovel", "nome_imove", "qtd_area_p"],
    "61019900": ["LATITUDE", "LONGITUDE"],
    "10050100": ["year", "image_date", "area_km", "uuid"],
    "10050300": ["year", "image_date", "area_km", "uuid"],
    "10050600": ["year", "image_date", "area_km", "uuid"],
}

EXTRAS_POR_TABELA: dict[str, dict[str, str]] = {
    "61010100": {},
    "61010200": {"VERSÃO": "SEMA-MT"},
    "61010300": {"VERSÃO": "SEMA-MT"},
    "61010400": {"VERSÃO": "SEMA-MT"},
    "61010500": {"VERSÃO": "SEMA-MT"},
    "61010600": {"VERSÃO": "SEMA-MT"},
    "61010700": {"VERSÃO": "SEMA-MT"},
    "61010800": {"VERSÃO": "SEMA-MT"},
    "61010900": {"VERSÃO": "SEMA-MT"},
    "61011000": {"VERSÃO": "SEMA-MT"},
    "61011100": {"VERSÃO": "SEMA-MT"},
    "10020300": {"VERSÃO": "IBAMA"},
    "61011700": {"VERSÃO": "SEMA-MT"},
    "61011800": {"VERSÃO": "SEMA-MT"},
    "61011900": {"VERSÃO": "SEMA-MT"},
    "61012100": {"VERSÃO": "SEMA-MT"},
    "61012200": {"VERSÃO": "SEMA-MT"},
    "61012300": {"VERSÃO": "SEMA-MT"},
    "61012400": {"VERSÃO": "SEMA-MT"},
    "61012500": {"VERSÃO": "SEMA-MT"},
    "61012600": {"VERSÃO": "SEMA-MT"},
    "61012700": {"VERSÃO": "SEMA-MT"},
    "61012800": {"VERSÃO": "SEMA-MT"},
    "61012900": {"VERSÃO": "SEMA-MT"},
    "61013000": {"VERSÃO": "SEMA-MT"},
    "61013100": {"VERSÃO": "SEMA-MT"},
    "61013200": {"VERSÃO": "SEMA-MT"},
    "61013300": {"VERSÃO": "SEMA-MT"},
    "61013400": {"VERSÃO": "SEMA-MT"},
    "10070000": {"VERSÃO": "ANM"},
    "10060100": {"VERSÃO": "INCRA"},
    "10060200": {"VERSÃO": "INCRA"},
    "61019900": {"FONTE": "SEMA-MT"},
    "10050100": {"VERSÃO": "SEMA-MT"},
    "10050300": {"VERSÃO": "SEMA-MT"},
    "10050600": {"VERSÃO": "SEMA-MT"},
}

NOMES_COLUNAS_POR_TABELA: dict[str, dict[str, str]] = {
    "61010100": {
        "CODIGO_CAR": "SICAR",
        "NUMEROESTA": "SIMCAR",
        "NOMEPROPRI": "IMÓVEL",
        "MUNICIPIO_": "MUNICÍPIO",
        "SITUACAO": "SITUAÇÃO",
        "AREA_HA": "HECTARES",
        "MODULOS_FI": "MÓDULOS FISCAIS",
    },
    "61010200": {
        "TITULO": "NÚMERO",
        "ATIVACAO": "DATA EMISSÃO",
        "VENCIMENTO": "VALIDADE",
        "PROCESSO": "PROCESSO",
        "AREA_HA": "HECTARES",
        "SITUACAO": "SITUAÇÃO",
    },
    "61010300": {
        "TITULO_AD": "NÚMERO",
        "ATIVACAO": "DATA EMISSÃO",
        "VENCIMENTO": "VALIDADE",
        "PROCESSO": "PROCESSO",
        "AREA_HA": "HECTARES",
        "SITUACAO": "SITUAÇÃO",
        "LINK_PDF": "PDF",
    },
    "61010400": {
        "TITULO_AEF": "NÚMERO",
        "ATIVACAO": "DATA EMISSÃO",
        "VENCIMENTO": "VALIDADE",
        "PROCESSO": "PROCESSO",
        "AREA_HA": "HECTARES",
        "SITUACAO": "SITUAÇÃO",
    },
    "61010500": {
        "NUMERODLA": "NÚMERO",
        "DATAEMISSA": "DATA EMISSÃO",
        "DATAVALIDA": "VALIDADE",
        "AREA": "HECTARES",
        "SITUACAO": "SITUAÇÃO",
    },
    "61010600": {
        "NUMERO_TIT": "NÚMERO",
        "ATIVACAO": "DATA EMISSÃO",
        "VENCIMENTO": "VALIDADE",
        "PROCESSO": "PROCESSO",
        "AREA_HA": "HECTARES",
        "SITUACAO": "SITUAÇÃO",
        "PDF_DOCUME": "PDF",
    },
    "61010700": {
        "NUMERO_APF": "NÚMERO",
        "AREA_HECTA": "HECTARES",
        "SITUACAO_A": "SITUAÇÃO",
    },
    "61010800": {
        "AUTORIZACA": "NÚMERO",
        "DATA_EMISS": "DATA EMISSÃO",
        "VENCIMENTO": "VALIDADE",
        "PROCESSO": "PROCESSO",
        "AREA_DECLA": "HECTARES",
        "STATUS": "SITUAÇÃO",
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
    "61011300": {
        "NOMETI": "NOME",
        "ETNIA": "ETNIA",
        "SITJURIDIC": "SITUAÇÃO",
    },
    "61011400": {
        "NOME": "NOME",
        "CATEGORIA": "CATEGORIA",
    },
    "61011500": {
        "NOME": "NOME",
        "CATEGORIA": "CATEGORIA",
    },
    "61011600": {
        "NOME": "NOME",
        "CATEGORIA": "CATEGORIA",
    },
    "10060300": {
        "nm_comunid": "NOME",
        "nr_process": "PROCESSO",
    },
    "61011700": {
        "PROCESSO": "PROCESSO",
        "NUMERO": "AUTO INFRAÇÃO",
        "DATA_EMISS": "LAVRATURA",
        "AREA_DESMA": "HECTARES",
        "SITUACAO": "SITUAÇÃO",
    },
    "61011800": {
        "NUMERO_PRO": "PROCESSO",
        "NUMERO_AUT": "AUTO INFRAÇÃO",
        "DATA_DO_AU": "LAVRATURA",
        "QUANTIDADE": "HECTARES",
        "SITUACAO": "SITUAÇÃO",
    },
    "61011900": {
        "NUMERO_PRO": "PROCESSO",
        "NUMERO_AUT": "AUTO INFRAÇÃO",
        "DATA_DO_AU": "LAVRATURA",
        "QUANTIDADE": "HECTARES",
        "SITUACAO": "SITUAÇÃO",
    },
    "61012100": {
        "TITULO_NUM": "NÚMERO",
        "MUNICIPIO": "ATIVIDADE",
        "DATA_APROV": "DATA EMISSÃO",
        "DATA_VENCI": "VALIDADE",
        "PDF_DOCUME": "PDF",
    },
    "61012200": {
        "TITULO_NUM": "NÚMERO",
        "ATIVIDADE_": "ATIVIDADE",
        "DATA_APROV": "DATA EMISSÃO",
        "DATA_VENCI": "VALIDADE",
        "PDF_DOCUME": "PDF",
    },
    "61012300": {
        "NUMERO": "NÚMERO",
        "ATIVIDADE": "ATIVIDADE",
        "DATA_EMISS": "DATA EMISSÃO",
        "DATA_VALID": "VALIDADE",
    },
    "61012400": {
        "NUMERO": "NÚMERO",
        "ATIVIDADE": "ATIVIDADE",
        "DATA_EMISS": "DATA EMISSÃO",
        "DATA_VALID": "VALIDADE",
    },
    "61012500": {
        "TITULO_NUM": "NÚMERO",
        "ATIVIDADE_": "ATIVIDADE",
        "DATA_APROV": "DATA EMISSÃO",
        "DATA_VENCI": "VALIDADE",
        "PDF_DOCUME": "PDF",
    },
    "61012600": {
        "TITULO_NUM": "NÚMERO",
        "ATIVIDADE_": "ATIVIDADE",
        "DATA_APROV": "DATA EMISSÃO",
        "DATA_VENCI": "VALIDADE",
        "PDF_DOCUME": "PDF",
    },
    "61012700": {
        "TITULO_NUM": "NÚMERO",
        "ATIVIDADE_": "ATIVIDADE",
        "DATA_APROV": "DATA EMISSÃO",
        "DATA_VENCI": "VALIDADE",
        "PDF_DOCUME": "PDF",
    },
    "61012800": {
        "TITULO_NUM": "NÚMERO",
        "ATIVIDADE_": "ATIVIDADE",
        "DATA_APROV": "DATA EMISSÃO",
        "DATA_VENCI": "VALIDADE",
        "PDF_DOCUME": "PDF",
    },
    "61012900": {
        "TITULO_NUM": "NÚMERO",
        "ATIVIDADE_": "ATIVIDADE",
        "DATA_APROV": "DATA EMISSÃO",
        "DATA_VENCI": "VALIDADE",
        "PDF_DOCUME": "PDF",
    },
    "61013000": {
        "TITULO_NUM": "NÚMERO",
        "ATIVIDADE_": "ATIVIDADE",
        "DATA_APROV": "DATA EMISSÃO",
        "DATA_VENCI": "VALIDADE",
        "PDF_DOCUME": "PDF",
    },
    "61013100": {
        "PROCESSO": "PROCESSO",
        "VAZAO_OUTO": "VAZÃO",
        "EMPREENDIM": "EMPREENDIMENTO",
        "FINALIDADE": "FINALIDADE",
        "TIPO": "TIPO",
    },
    "61013200": {
        "PROCESSO": "PROCESSO",
        "VAZAO_OUTO": "VAZÃO",
        "EMPREENDIM": "EMPREENDIMENTO",
        "FINALIDADE": "FINALIDADE",
        "TIPO": "TIPO",
    },
    "61013300": {
        "PROCESSO": "PROCESSO",
        "VAZAO_OUTO": "VAZÃO",
        "EMPREENDIM": "EMPREENDIMENTO",
        "FINALIDADE": "FINALIDADE",
        "TIPO": "TIPO",
    },
    "61013400": {
        "PROCESSO": "PROCESSO",
        "VAZAO_OUTO": "VAZÃO",
        "EMPREENDIM": "EMPREENDIMENTO",
        "FINALIDADE": "FINALIDADE",
        "TIPO": "TIPO",
    },
    "10070000": {
        "PROCESSO": "PROCESSO",
        "ANO": "ANO",
        "AREA_HA": "HECTARES",
        "FASE": "FASE",
        "NOME": "INTERESSADO",
    },
    "10060100": {
        "parcela_co": "CERTIFICAÇÃO",
        "data_submi": "DATA",
        "codigo_imo": "CCIR",
        "nome_area": "IMÓVEL",
        "registro_m": "MATRÍCULA",
    },
    "10060200": {
        "num_certif": "CERTIFICAÇÃO",
        "num_proces": "PROCESSO",
        "data_certi": "DATA",
        "cod_imovel": "CCIR",
        "nome_imove": "IMÓVEL",
        "qtd_area_p": "HECTARES",
    },
    "61019900": {
        "LATITUDE": "LATITUDE",
        "LONGITUDE": "LONGITUDE",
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

DESCRICOES_CONJUNTOS: dict[str, str] = {
    "CADASTRO AMBIENTAL RURAL": (
        "As informações contidas neste campo refletem a consulta à base pública "
        "disponibilizada pela Secretaria de Estado do Meio Ambiente de Mato Grosso - SEMA/MT, "
        "e representam a existência de projetos de cadastro ambiental rural e suas atualizações "
        "de forma distinta. Portanto, a existência de duplicação das informações neste campo "
        "consiste do fato de que existe projeto de atualização do CAR junto à SEMA-MT e o mesmo "
        "ainda não foi analisado pela equipe técnica da Secretaria. As consultas das bases públicas "
        "realizadas por este sistema lançarão mão da ATUALIZAÇÃO do CAR e não o cadastro "
        "classificado como INICIAL."
    ),
    "AUTORIZAÇÕES FLORESTAIS": (
        "As informações contidas neste campo refletem a consulta à base pública "
        "disponibilizada pela Secretaria de Estado do Meio Ambiente de Mato Grosso - SEMA/MT, "
        "e representam a existências de projetos florestais associados, exclusivamente, à última "
        "atualização do cadastro ambiental rural consultado."
    ),
    "EMBARGOS": (
        "As informações contidas neste campo refletem a consulta à base pública "
        "disponibilizada pela Secretaria de Estado do Meio Ambiente de Mato Grosso - SEMA/MT "
        "e Instituto do Meio Ambiente e Recursos Naturais Renováveis - IBAMA, e representam a "
        "existências de embargos ambientais ativos associados, exclusivamente, à última atualização "
        "do cadastro ambiental rural consultado."
    ),
    "ÁREAS ESPECIAIS": (
        "- Terras Indígenas, disponibilizada pela Secretaria de Estado do Meio Ambiente do Estado "
        "de Mato Grosso - SEMA/MT\n"
        "- Entorno de Terra Indígena, disponibilizada pela Secretaria de Estado do Meio Ambiente do "
        "Estado de Mato Grosso - SEMA/MT\n"
        "- Unidades de Conservação, disponibilizada pela Secretaria de Estado do Meio Ambiente do "
        "Estado de Mato Grosso - SEMA/MT\n"
        "- Zonas de Amortecimento de Unidades de conservação, disponibilizadas pela Secretaria de "
        "Estado do Meio Ambiente do Estado de Mato Grosso - SEMA/MT\n"
        "- Quilombos, disponibilizada pelo Instituto Nacional de Colonização e Reforma Agrária - INCRA\n"
        "- Faixa de Fronteira, disponibilizada pelo Instituto Brasileiro de Geografia e Estatística - IBGE\n"
        "Os resultados eventualmente apresentados representam a incidência da última atualização do "
        "cadastro ambiental rural consultado nas bases acima indicadas."
    ),
    "AUTUAÇÕES": "Registros de autuações ambientais feitas por órgãos competentes.",
    "LICENÇAS DE ATIVIDADES": (
        "As informações contidas neste campo refletem a consulta à base pública "
        "disponibilizada pela Secretaria de Estado do Meio Ambiente de Mato Grosso - SEMA/MT, "
        "e representam a existências de licenças de atividades e empreendimentos associados, "
        "exclusivamente, à última atualização do cadastro ambiental rural consultado."
    ),
    "OUTORGA DE USO DE ÁGUA": "Informações relativas às outorgas para uso de recursos hídricos.",
    "MINERÁRIO": "Dados do setor minerário, como o SIGMINE.",
    "GEORREFERENCIAMENTO": "Conjunto relacionado ao georreferenciamento de imóveis rurais.",
    "VÉRTICES": (
        "As informações contidas neste campo refletem a consulta à base pública "
        "disponibilizada pela Secretaria de Estado do Meio Ambiente de Mato Grosso - SEMA/MT "
        "e os resultados que eventualmente forem apresentados representam os pares de coordenadas, "
        "DATUM SIRGAS2000, que descrevem a poligonal da última atualização do cadastro ambiental "
        "rural consultado."
    ),
    "DESMATAMENTO": "Dados sobre desmatamento monitorado em diversas regiões.",
}