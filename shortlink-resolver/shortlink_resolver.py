# language: Python 3.11, file: shortlink_resolver.py, target: qualquer URL HTTP(S), requires: requests
"""Expande muitos links encurtados de uma vez e exporta os destinos finais."""

from __future__ import annotations

import argparse
import csv
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional
from urllib.parse import urljoin

import requests

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

_local = threading.local()


def session() -> requests.Session:
    if not hasattr(_local, "session"):
        created = requests.Session()
        created.headers.update({
            "User-Agent": UA,
            "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
        })
        _local.session = created
    return _local.session


def expand(url: str, timeout: int, max_hops: int) -> dict:
    current = url
    visited: set[str] = set()
    hops = 0

    try:
        while hops < max_hops:
            if current in visited:
                return {
                    "source": url, "destination": None, "hops": hops,
                    "status": 0, "error": "redirect loop",
                }
            visited.add(current)
            response = session().get(
                current, allow_redirects=False, timeout=timeout,
            )
            hops += 1

            location = response.headers.get("Location")
            if response.is_redirect and location:
                current = urljoin(current, location)
                continue

            return {
                "source": url,
                "destination": current,
                "hops": hops,
                "status": response.status_code,
                "error": None,
            }
    except requests.RequestException as exc:
        return {
            "source": url, "destination": None, "hops": hops,
            "status": 0, "error": str(exc),
        }

    return {
        "source": url, "destination": None, "hops": hops,
        "status": 0, "error": "max hops reached",
    }


def load_urls(args: argparse.Namespace) -> list[str]:
    urls = list(args.urls)
    if args.file:
        with open(args.file, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line and not line.startswith("#"):
                    urls.append(line)
    return urls


def render(rows: list[dict], fmt: str) -> str:
    if fmt == "json":
        return "\n".join(json.dumps(row, ensure_ascii=False) for row in rows)

    if fmt == "csv":
        import io
        buffer = io.StringIO()
        writer = csv.DictWriter(
            buffer, fieldnames=["source", "destination", "hops", "status", "error"]
        )
        writer.writeheader()
        writer.writerows(rows)
        return buffer.getvalue().rstrip("\n")

    lines = []
    for row in rows:
        status = row["destination"] or "ERRO"
        lines.append(f"{row['source']}  ->  {status}  [{row['hops']} saltos]")
        if row["error"]:
            lines.append(f"    ! {row['error']}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Expanda links encurtados em lote."
    )
    parser.add_argument("urls", nargs="*", help="uma ou mais URLs")
    parser.add_argument("-f", "--file", help="arquivo com uma URL por linha")
    parser.add_argument("--format", choices=("text", "json", "csv"), default="text")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--timeout", type=int, default=10)
    parser.add_argument("--max-hops", type=int, default=10)
    parser.add_argument("--dedupe", action="store_true",
                        help="remove linhas com o mesmo destino final")
    parser.add_argument("-o", "--out", help="arquivo de saída")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    urls = load_urls(args)
    if not urls:
        print("ERRO: informe URLs ou --file", file=sys.stderr)
        return 2

    rows: list[Optional[dict]] = [None] * len(urls)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {
            pool.submit(expand, url, args.timeout, args.max_hops): index
            for index, url in enumerate(urls)
        }
        for future in as_completed(futures):
            rows[futures[future]] = future.result()

    results = [row for row in rows if row is not None]
    if args.dedupe:
        seen: set[str] = set()
        unique = []
        for row in results:
            key = row["destination"] or row["source"]
            if key in seen:
                continue
            seen.add(key)
            unique.append(row)
        results = unique

    output = render(results, args.format)
    print(output)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(output + "\n")

    return 0 if all(row["destination"] for row in results) else 1


if __name__ == "__main__":
    sys.exit(main())
