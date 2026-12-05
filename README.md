<div align="center">

# LinkTools

**Três ferramentas de linha de comando para entender para onde uma URL vai e o que acontece no caminho.**

Abre um link, mostra cada salto, expande uma lista inteira de links encurtados e grava as chamadas de API que uma página faz. Tudo sai em JSON, CSV ou Markdown, pronto pra colar em relatório, planilha ou documento.

</div>

## As três ferramentas

| Ferramenta | Em uma frase | Para quem |
| --- | --- | --- |
| [`redirect-lens`](redirect-lens) | Mostra **por onde** uma URL passa até chegar no destino | quem quer saber para onde um link vai antes de clicar |
| [`shortlink-resolver`](shortlink-resolver) | Transforma **centenas** de links encurtados nos links finais de uma vez | quem tem uma planilha ou banco cheio de `bit.ly` |
| [`api-flow-recorder`](api-flow-recorder) | Grava **todas as chamadas de API** de uma página e gera um mapa em Markdown | quem quer entender como um site funciona por dentro |

## Quando usar cada uma

**Use o `redirect-lens` quando você tem uma URL só e quer detalhes.**

Recebeu `https://bit.ly/abc` no Discord e quer saber para onde vai. O `redirect-lens` mostra:

```
[1] 302  https://bit.ly/abc
     -> https://tracking.exemplo.com/?utm=...
     cookies: __cf_bm
     tempo: 118 ms

[2] 302  https://tracking.exemplo.com/?utm=...
     -> https://loja.exemplo.com/produto

[3] 200  https://loja.exemplo.com/produto

DESTINO FINAL: https://loja.exemplo.com/produto
Saltos: 3   Tempo total: 1.240 ms
```

Serve também para achar redirect circular, ver cookie sendo setado no domínio errado e medir qual salto está lento.

**Use o `shortlink-resolver` quando você tem muitos links.**

Tem 300 links encurtados numa planilha. Coloca um por linha num `links.txt` e roda:

```bash
python shortlink-resolver/shortlink_resolver.py -f links.txt --format csv --out destinos.csv --dedupe
```

Sai um CSV com `source`, `destination`, `hops`, `status` e `error`. Duplicatas apontando para o mesmo destino são removidas com `--dedupe`.

**Use o `api-flow-recorder` quando você quer entender um site.**

Abre a página num navegador, captura Requisições, Respostas e WebSockets, e escreve um `api-flow.md` com:

- resumo por domínio e por tipo de recurso
- tabela com método, status e URL de cada chamada
- headers de request e response (com `Authorization` e `Cookie` removidos)
- corpo das requisições e respostas

É a ferramenta usada para mapear a API de sites que não documentam nada.

## Rode na sua máquina

Você precisa de **Python 3.10+** e `pip`.

```bash
git clone https://github.com/SEU-USUARIO/link-tools.git
cd link-tools
pip install -r requirements.txt
```

Para o `api-flow-recorder`, instale também o navegador:

```bash
python -m playwright install chromium
```

No Windows, dá para usar o Brave já instalado com `--brave`.

### Exemplos rápidos

```bash
# 1. inspecionar um link só
python redirect-lens/redirect_lens.py "https://bit.ly/abc"

# 2. expandir vários links
python shortlink-resolver/shortlink_resolver.py -f links.txt --format json --out destinos.jsonl

# 3. mapear as APIs de uma página
python api-flow-recorder/api_flow_recorder.py "https://exemplo.com" --wait 15 --out mapa.md --json-out bruto.json
```

Cada ferramenta tem seu próprio README com todas as opções.

## Por dentro do projeto

| Caminho | O que você encontra |
| --- | --- |
| [`redirect-lens`](redirect-lens) | Trace de redirects com `requests`, sem navegador |
| [`shortlink-resolver`](shortlink-resolver) | Expansão em lote, concorrente, com dedupe e exportação |
| [`api-flow-recorder`](api-flow-recorder) | Captura de rede com Playwright e gerador de Markdown |

Nenhuma ferramenta executa JavaScript das páginas, exceto o `api-flow-recorder`, que abre um navegador real somente para observar o tráfego.

## Licença

[MIT](LICENSE).
