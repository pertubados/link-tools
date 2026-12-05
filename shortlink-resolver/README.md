# shortlink-resolver

Transforma **muitos** links encurtados nos links finais de uma vez.

Você tem uma planilha com 300 `bit.ly`, `tinyurl`, `cutt.ly` e afins. Coloca um por linha num arquivo, roda o comando e recebe uma tabela com o destino de cada um, quantos saltos houve e se deu erro.

Também funciona para qualquer URL com redirect — não é limitado a uma lista de domínios.

## Uso

`links.txt`:

```
https://bit.ly/abc
https://tinyurl.com/exemplo
# linhas começando com # são ignoradas
https://cutt.ly/xyz
```

```bash
python shortlink_resolver.py -f links.txt --format csv --out destinos.csv --dedupe
```

Resultado:

```csv
source,destination,hops,status,error
https://bit.ly/abc,https://loja.exemplo.com/produto,3,200,
https://tinyurl.com/exemplo,https://exemplo.com/post,2,200,
```

## Opções

| Opção | O que faz |
| --- | --- |
| `-f, --file ARQUIVO` | arquivo com uma URL por linha |
| `--format text\|json\|csv` | formato da saída, padrão `text` |
| `--workers N` | requisições simultâneas, padrão `8` |
| `--timeout N` | timeout em segundos, padrão `10` |
| `--max-hops N` | limite de saltos por link, padrão `10` |
| `--dedupe` | remove linhas com o mesmo destino final |
| `-o, --out ARQUIVO` | salva a saída |

Também aceita URLs direto no comando:

```bash
python shortlink_resolver.py "https://bit.ly/abc" "https://tinyurl.com/exemplo" --json
```

## Quando usar

- limpar planilha de campanha
- achar links duplicados apontando pro mesmo lugar
- separar links quebrados antes de mandar pra moderação
- alimentar outras ferramentas com as URLs já expandidas
