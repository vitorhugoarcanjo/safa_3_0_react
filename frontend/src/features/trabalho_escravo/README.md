# Trabalho Escravo

Consulta de registros na base `trabalho_escravo` por CPF ou CNPJ (com ou sem máscara).

## Fluxo
1. Usuário informa CPF/CNPJ e envia a consulta.
2. Backend remove caracteres não numéricos e filtra ignorando `.`, `-` e `/` no campo `cnpjcpf`.
3. Resultados vêm ordenados por `ano_acao_fiscal` decrescente.

## Estados da tela
- Inicial (sem pesquisa feita ainda)
- Carregando
- Sem resultados encontrados
- Erro na consulta
- Com registros (resumo + tabela/cards com os campos da base)