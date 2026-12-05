# api-flow-recorder

Grava **todas as chamadas de rede** de uma página e gera um mapa das APIs em Markdown.

Você aponta pra um site, ele abre num navegador, observa requisições, respostas e WebSockets, e escreve um arquivo com:

- resumo por domínio e por tipo de recurso
- tabela com método, status e URL de cada chamada
- headers de request e response
- corpo das requisições e respostas

É a ferramenta para entender site que não tem documentação de API.

> `Authorization`, `Cookie` e `Set-Cookie` aparecem como `<redacted>` por padrão.

## Uso

```bash
python api_flow_recorder.py "https://exemplo.com" --wait 15 --out mapa.md --json-out bruto.json
```

Saída no terminal:

```
URL visitada : https://exemplo.com
URL final    : https://exemplo.com/
Requisições  : 42
Markdown     : mapa.md
JSON         : bruto.json
```

## Opções

| Opção | O que faz |
| --- | --- |
| `--wait N` | segundos observando depois do carregamento, padrão `10` |
| `--timeout N` | timeout de navegação em segundos, padrão `30` |
| `--max-body N` | máximo de caracteres por corpo, padrão `4000` |
| `--include-static` | inclui JS, CSS, imagens e CDNs |
| `--out ARQUIVO` | arquivo Markdown, padrão `api-flow.md` |
| `--json-out ARQUIVO` | registros brutos em JSON |
| `--brave` | usa o Brave instalado no lugar do Chromium |
| `--brave-path CAMINHO` | caminho explícito do `brave.exe` |
| `--headed` | mostra a janela do navegador |

## Exemplo do mapa gerado

```markdown
## Resumo

- Requisições capturadas: **38**
- Domínios distintos: **6**

| Domínio | Chamadas |
| --- | ---: |
| `api.exemplo.com` | 21 |
| `exemplo.com` | 9 |

## Mapa de requisições

| # | Método | Status | Tipo | URL |
| ---: | --- | ---: | --- | --- |
| 1 | GET | 200 | document | `https://exemplo.com/` |
| 2 | POST | 200 | fetch | `https://api.exemplo.com/graphql` |
```

## Quando usar

- descobrir quais endpoints um site usa
- ver o payload exato enviado por um formulário
- entender uma API sem documentação
- mapear chamadas antes de escrever um client
