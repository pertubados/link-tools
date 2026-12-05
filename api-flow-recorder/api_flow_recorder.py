# language: Python 3.11, file: api_flow_recorder.py, target: qualquer site, requires: playwright
"""Grava as chamadas de rede de uma página e gera um mapa das APIs em Markdown."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

STATIC_PATTERN = re.compile(
    r"\.(js|css|png|jpe?g|gif|svg|webp|ico|woff2?|ttf|eot|map|mp4|mp3|wasm)(\?|$)",
    re.I,
)
STATIC_HOSTS = (
    "googleapis.com", "gstatic.com", "cdnjs.cloudflare.com", "jsdelivr.net",
    "unpkg.com", "cloudflareinsights.com", "hotjar.com",
)
REDACT = ("authorization", "cookie", "set-cookie", "x-api-key", "proxy-authorization")

BRAVE_PATHS = (
    r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
    r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe",
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "BraveSoftware", "Brave-Browser", "Application", "brave.exe"),
    "/usr/bin/brave-browser",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
)


def find_brave() -> str:
    for path in BRAVE_PATHS:
        if path and os.path.isfile(path):
            return path
    raise RuntimeError("Brave nao encontrado; use --brave-path")


@dataclass
class FlowRecord:
    index: int
    method: str
    url: str
    resource_type: str = ""
    status: int = 0
    content_type: str = ""
    request_headers: dict = field(default_factory=dict)
    request_body: str = ""
    response_headers: dict = field(default_factory=dict)
    response_body: str = ""
    elapsed_ms: int = 0
    error: str = ""


def clean_headers(headers: dict) -> dict:
    return {
        key: ("<redacted>" if key.lower() in REDACT else str(value)[:300])
        for key, value in headers.items()
    }


def is_static(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return bool(STATIC_PATTERN.search(url)) or any(
        host == item or host.endswith("." + item) for item in STATIC_HOSTS
    )


def clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit] + f"\n... [{len(text) - limit} bytes cortados]"


def make_markdown(url: str, records: list[FlowRecord]) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    domains = Counter(urlparse(item.url).hostname or "?" for item in records)
    types = Counter(item.resource_type or "?" for item in records)

    lines = [
        f"# API Flow — {url}",
        "",
        f"Gravado em {now}.",
        "",
        "## Resumo",
        "",
        f"- Requisições capturadas: **{len(records)}**",
        f"- Domínios distintos: **{len(domains)}**",
        "",
        "| Domínio | Chamadas |",
        "| --- | ---: |",
    ]
    for domain, count in domains.most_common():
        lines.append(f"| `{domain}` | {count} |")

    lines += [
        "",
        "Tipos de recurso: " + ", ".join(
            f"`{kind}` ({count})" for kind, count in types.most_common()
        ),
        "",
        "## Mapa de requisições",
        "",
        "| # | Método | Status | Tipo | URL |",
        "| ---: | --- | ---: | --- | --- |",
    ]
    for item in records:
        status = item.status or ("ERRO" if item.error else "-")
        safe_url = item.url.replace("|", "\\|")
        lines.append(
            f"| {item.index} | {item.method} | {status} | "
            f"{item.resource_type or '-'} | `{safe_url}` |"
        )

    lines += ["", "## Detalhes", ""]
    for item in records:
        lines += [
            f"### {item.index}. {item.method} {item.url}",
            "",
            f"- Status: {item.status or '—'}",
            f"- Content-Type: {item.content_type or '—'}",
            f"- Duração: {item.elapsed_ms} ms",
        ]
        if item.error:
            lines.append(f"- Erro: {item.error}")
        if item.request_headers:
            lines += ["", "**Request headers**", "", "```http"]
            lines += [f"{k}: {v}" for k, v in item.request_headers.items()]
            lines += ["```"]
        if item.request_body:
            lines += ["", "**Request body**", "", "```text", item.request_body, "```"]
        if item.response_headers:
            lines += ["", "**Response headers**", "", "```http"]
            lines += [f"{k}: {v}" for k, v in item.response_headers.items()]
            lines += ["```"]
        if item.response_body:
            lines += ["", "**Response body**", "", "```text", item.response_body, "```"]
        lines.append("")

    return "\n".join(lines)


def capture(url: str, args: argparse.Namespace) -> tuple[list[FlowRecord], str]:
    from playwright.sync_api import sync_playwright

    records: list[FlowRecord] = []
    request_map: dict = {}
    counter = [0]

    with sync_playwright() as pw:
        launch = {
            "headless": not args.headed,
            "args": ["--disable-blink-features=AutomationControlled", "--no-first-run"],
        }
        if args.brave:
            launch["executable_path"] = args.brave_path or find_brave()

        browser = pw.chromium.launch(**launch)
        context = browser.new_context(user_agent=UA, locale="pt-BR")
        started = time.monotonic()

        def on_request(request) -> None:
            if not args.include_static and is_static(request.url):
                return
            counter[0] += 1
            record_obj = FlowRecord(
                index=counter[0],
                method=request.method,
                url=request.url,
                resource_type=request.resource_type,
                request_headers=clean_headers(request.headers),
                request_body=clip(request.post_data or "", args.max_body),
            )
            request_map[id(request)] = record_obj
            records.append(record_obj)

        def on_response(response) -> None:
            request = response.request
            record_obj = request_map.get(id(request))
            if record_obj is None:
                return
            try:
                headers = response.headers
            except Exception:
                headers = {}
            record_obj.status = response.status
            record_obj.content_type = headers.get("content-type", "")
            record_obj.response_headers = clean_headers(headers)
            record_obj.elapsed_ms = int((time.monotonic() - started) * 1000)
            try:
                record_obj.response_body = clip(response.text(), args.max_body)
            except Exception as exc:
                record_obj.error = str(exc)[:200]

        def on_request_failed(request) -> None:
            record_obj = request_map.get(id(request))
            if record_obj is not None:
                failure = request.failure
                record_obj.error = str(failure) if failure else "request failed"

        def on_websocket(socket) -> None:
            counter[0] += 1
            try:
                headers = clean_headers(socket.headers or {})
            except Exception:
                headers = {}
            records.append(FlowRecord(
                index=counter[0], method="WS", url=socket.url,
                resource_type="websocket",
                request_headers=headers,
            ))

        context.on("request", on_request)
        context.on("response", on_response)
        context.on("requestfailed", on_request_failed)
        context.on("websocket", on_websocket)

        page = context.new_page()
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=args.timeout * 1000)
        except Exception as exc:
            records.append(FlowRecord(
                index=counter[0] + 1, method="NAV", url=url, error=str(exc)[:300]
            ))
        page.wait_for_timeout(args.wait * 1000)
        context.close()
        browser.close()

    return records, page.url


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Grave chamadas de rede e gere um mapa de APIs em Markdown."
    )
    parser.add_argument("url")
    parser.add_argument("-o", "--out", default="api-flow.md", help="arquivo Markdown")
    parser.add_argument("--json-out", help="arquivo JSON com os registros brutos")
    parser.add_argument("--wait", type=int, default=10,
                        help="segundos observando depois do load")
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--max-body", type=int, default=4000)
    parser.add_argument("--include-static", action="store_true",
                        help="inclui JS, CSS, imagens e CDNs")
    parser.add_argument("--brave", action="store_true")
    parser.add_argument("--brave-path")
    parser.add_argument("--headed", action="store_true")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    records, final_url = capture(args.url, args)

    markdown = make_markdown(args.url, records)
    with open(args.out, "w", encoding="utf-8") as handle:
        handle.write(markdown + "\n")

    if args.json_out:
        payload = [
            {
                key: value for key, value in item.__dict__.items()
                if key != "request_ref"
            }
            for item in records
        ]
        with open(args.json_out, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)

    print(f"URL visitada : {args.url}")
    print(f"URL final    : {final_url}")
    print(f"Requisições  : {len(records)}")
    print(f"Markdown     : {args.out}")
    if args.json_out:
        print(f"JSON         : {args.json_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
