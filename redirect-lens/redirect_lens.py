# language: Python 3.11, file: redirect_lens.py, target: qualquer URL HTTP(S), requires: requests
"""Mostra todos os saltos de uma URL, do clique até o destino final."""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass, field
from typing import Optional
from urllib.parse import urljoin

import requests

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

INTERESTING_HEADERS = (
    "location", "set-cookie", "content-type", "server", "cache-control",
    "strict-transport-security", "x-frame-options", "content-security-policy",
)


@dataclass
class Hop:
    step: int
    url: str
    status: int
    location: Optional[str] = None
    cookies: list[str] = field(default_factory=list)
    headers: dict = field(default_factory=dict)
    elapsed_ms: int = 0
    error: Optional[str] = None


@dataclass
class Trace:
    source: str
    final: str
    hops: list[Hop] = field(default_factory=list)
    loop_detected: bool = False
    total_ms: int = 0

    def as_dict(self) -> dict:
        data = asdict(self)
        return data


def cookie_names(response: requests.Response) -> list[str]:
    names: list[str] = []
    try:
        values = response.raw.headers.getlist("Set-Cookie")
    except AttributeError:
        single = response.headers.get("Set-Cookie")
        values = [single] if single else []
    for header in values:
        if "=" in header:
            names.append(header.split("=", 1)[0].strip())
    return names


def trace(url: str, max_hops: int, timeout: int) -> Trace:
    session = requests.Session()
    session.headers.update({"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8"})

    result = Trace(source=url, final=url)
    visited: set[str] = set()
    current = url
    started = time.monotonic()

    for step in range(1, max_hops + 1):
        if current in visited:
            result.loop_detected = True
            break
        visited.add(current)

        try:
            begin = time.monotonic()
            response = session.get(current, allow_redirects=False, timeout=timeout)
            elapsed = int((time.monotonic() - begin) * 1000)
        except requests.RequestException as exc:
            result.hops.append(Hop(
                step=step, url=current, status=0, elapsed_ms=0, error=str(exc)
            ))
            break

        location = response.headers.get("Location")
        headers = {
            key: value for key, value in response.headers.items()
            if key.lower() in INTERESTING_HEADERS
        }
        result.hops.append(Hop(
            step=step,
            url=current,
            status=response.status_code,
            location=location,
            cookies=cookie_names(response),
            headers=headers,
            elapsed_ms=elapsed,
        ))

        if response.is_redirect and location:
            current = urljoin(current, location)
            result.final = current
            continue

        result.final = current
        break

    result.total_ms = int((time.monotonic() - started) * 1000)
    return result


def render_trace(trace_result: Trace) -> str:
    lines = [f"URL inicial : {trace_result.source}"]
    for hop in trace_result.hops:
        status = hop.status if hop.status else "ERRO"
        lines.append(f"\n[{hop.step}] {status}  {hop.url}  ({hop.elapsed_ms} ms)")
        if hop.error:
            lines.append(f"     erro: {hop.error}")
        if hop.location:
            lines.append(f"     -> {hop.location}")
        if hop.cookies:
            lines.append(f"     cookies: {', '.join(hop.cookies)}")
        for key, value in hop.headers.items():
            if key.lower() == "location":
                continue
            lines.append(f"     {key}: {value[:160]}")
    lines.append(f"\nDESTINO FINAL: {trace_result.final}")
    lines.append(
        f"Saltos: {len(trace_result.hops)}   Tempo total: {trace_result.total_ms} ms"
    )
    if trace_result.loop_detected:
        lines.append("AVISO: redirect circular detectado.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Traceie todos os saltos de uma URL.")
    parser.add_argument("url")
    parser.add_argument("--json", action="store_true", help="saída em JSON")
    parser.add_argument("--max-hops", type=int, default=20)
    parser.add_argument("--timeout", type=int, default=10)
    parser.add_argument("-o", "--out", help="salvar resultado em arquivo")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    result = trace(args.url, args.max_hops, args.timeout)

    output = (
        json.dumps(result.as_dict(), ensure_ascii=False, indent=2)
        if args.json else render_trace(result)
    )

    print(output)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(output + "\n")
    return 0 if result.final and not result.loop_detected else 1


if __name__ == "__main__":
    sys.exit(main())
