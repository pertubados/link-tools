# redirect-lens

Diz **por onde** uma URL passa até chegar no destino final.

Você cola um link e ele mostra cada salto: status HTTP (302, 301, 200), Para onde foi (`Location`), cookies criados, cabeçalhos importantes e quanto tempo cada salto levou. Detecta também redirect circular.

Não abre navegador e não executa JavaScript — só acompanha os redirects, rápido.

## Uso

```bash
python redirect_lens.py "https://bit.ly/abc"
```

Com JSON:

```bash
python redirect_lens.py "https://bit.ly/abc" --json --out trace.json
```

## Opções

| Opção | O que faz |
| --- | --- |
| `--json` | saída em JSON |
| `--max-hops N` | limite de saltos, padrão `20` |
| `--timeout N` | timeout por requisição em segundos, padrão `10` |
| `-o, --out ARQUIVO` | salva a saída |

## Exemplo de saída

```
URL inicial : https://bit.ly/abc

[1] 302  https://bit.ly/abc  (118 ms)
     -> https://tracking.exemplo.com/?utm=...
     cookies: __cf_bm

[2] 302  https://tracking.exemplo.com/?utm=...  (640 ms)
     -> https://loja.exemplo.com/produto

[3] 200  https://loja.exemplo.com/produto  (482 ms)
     content-type: text/html

DESTINO FINAL: https://loja.exemplo.com/produto
Saltos: 3   Tempo total: 1240 ms
```

## Quando usar

- conferir para onde vai um link encurtado antes de abrir
- achar redirect circular
- ver cookie setado no domínio errado
- medir qual salto da cadeia está lento
