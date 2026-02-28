#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cURL 命令解析器 — 将浏览器复制的 cURL 命令转换为结构化的爬虫配置。

用法:
    # 命令行模式
    python curl_to_config.py "curl 'https://api.example.com/...' -H 'Cookie: ...' ..."

    # 代码调用
    from curl_to_config import parse_curl
    config = parse_curl(curl_command)
"""

import json
import re
import shlex
import sys
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse


def parse_curl(curl_command: str) -> Dict[str, Any]:
    """
    解析 cURL 命令为结构化配置。

    Args:
        curl_command: 浏览器复制的 cURL 命令字符串

    Returns:
        包含 url, method, headers, cookies, params, body 的字典
    """
    curl_command = curl_command.strip()
    if curl_command.startswith("$"):
        curl_command = curl_command[1:].strip()
    curl_command = curl_command.replace("\\\n", " ").replace("\\\r\n", " ")

    try:
        tokens = shlex.split(curl_command)
    except ValueError:
        tokens = _fallback_split(curl_command)

    config: Dict[str, Any] = {
        "url": "",
        "method": "GET",
        "headers": {},
        "cookies": {},
        "params": {},
        "body": None,
        "body_type": None,
    }

    i = 0
    while i < len(tokens):
        token = tokens[i]

        if token.lower() == "curl":
            i += 1
            continue

        if token.startswith("http://") or token.startswith("https://"):
            config["url"] = token
            i += 1
            continue

        if token in ("-H", "--header"):
            i += 1
            if i < len(tokens):
                key, value = _parse_header(tokens[i])
                if key.lower() == "cookie":
                    config["cookies"].update(_parse_cookie_string(value))
                else:
                    config["headers"][key] = value
            i += 1
            continue

        if token in ("-X", "--request"):
            i += 1
            if i < len(tokens):
                config["method"] = tokens[i].upper()
            i += 1
            continue

        if token in ("-d", "--data", "--data-raw", "--data-binary"):
            i += 1
            if i < len(tokens):
                config["method"] = "POST" if config["method"] == "GET" else config["method"]
                raw_body = tokens[i]
                config["body"], config["body_type"] = _parse_body(raw_body)
            i += 1
            continue

        if token == "--json":
            i += 1
            if i < len(tokens):
                config["method"] = "POST" if config["method"] == "GET" else config["method"]
                config["body"], config["body_type"] = _parse_body(tokens[i])
                if config["body_type"] != "json":
                    config["body_type"] = "json"
            i += 1
            continue

        if token in ("-b", "--cookie"):
            i += 1
            if i < len(tokens):
                config["cookies"].update(_parse_cookie_string(tokens[i]))
            i += 1
            continue

        if token == "--compressed":
            i += 1
            continue

        if not token.startswith("-") and not config["url"]:
            config["url"] = token

        i += 1

    if config["url"]:
        parsed = urlparse(config["url"])
        if parsed.query:
            config["params"] = {
                k: v[0] if len(v) == 1 else v
                for k, v in parse_qs(parsed.query).items()
            }
            config["url"] = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"

    _clean_headers(config["headers"])

    return config


def config_to_python(config: Dict[str, Any]) -> str:
    """将配置转换为可执行的 Python 代码片段。"""
    lines = ["import httpx", "import asyncio", ""]

    if config["cookies"]:
        lines.append(f"COOKIES = {json.dumps(config['cookies'], indent=4, ensure_ascii=False)}")
        lines.append("")

    lines.append(f"HEADERS = {json.dumps(config['headers'], indent=4, ensure_ascii=False)}")
    lines.append("")

    if config["params"]:
        lines.append(f"PARAMS = {json.dumps(config['params'], indent=4, ensure_ascii=False)}")
        lines.append("")

    if config["body"]:
        if config["body_type"] == "json":
            lines.append(f"JSON_DATA = {json.dumps(config['body'], indent=4, ensure_ascii=False)}")
        else:
            lines.append(f"FORM_DATA = {json.dumps(config['body'], indent=4, ensure_ascii=False)}")
        lines.append("")

    lines.append("")
    lines.append("async def fetch():")
    lines.append("    async with httpx.AsyncClient() as client:")

    method = config["method"].lower()
    url_repr = json.dumps(config["url"])

    kwargs_parts = [f"        url={url_repr},"]
    if config["params"]:
        kwargs_parts.append("        params=PARAMS,")
    kwargs_parts.append("        headers=HEADERS,")
    if config["cookies"]:
        kwargs_parts.append("        cookies=COOKIES,")
    if config["body"]:
        if config["body_type"] == "json":
            kwargs_parts.append("        json=JSON_DATA,")
        else:
            kwargs_parts.append("        data=FORM_DATA,")
    kwargs_parts.append("        timeout=30,")

    lines.append(f"        response = await client.{method}(")
    lines.extend(kwargs_parts)
    lines.append("        )")
    lines.append("        response.raise_for_status()")
    lines.append("        return response.json()")
    lines.append("")
    lines.append("")
    lines.append('if __name__ == "__main__":')
    lines.append("    result = asyncio.run(fetch())")
    lines.append("    import pprint; pprint.pprint(result)")

    return "\n".join(lines)


def _parse_header(header_str: str) -> Tuple[str, str]:
    parts = header_str.split(":", 1)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return header_str.strip(), ""


def _parse_cookie_string(cookie_str: str) -> Dict[str, str]:
    cookies = {}
    for item in cookie_str.split(";"):
        item = item.strip()
        if "=" in item:
            name, value = item.split("=", 1)
            cookies[name.strip()] = value.strip()
    return cookies


def _parse_body(raw_body: str) -> Tuple[Any, str]:
    raw_body = raw_body.strip()
    try:
        parsed = json.loads(raw_body)
        return parsed, "json"
    except (json.JSONDecodeError, TypeError):
        pass

    if "=" in raw_body and not raw_body.startswith("{"):
        form_data = {}
        for pair in raw_body.split("&"):
            if "=" in pair:
                k, v = pair.split("=", 1)
                form_data[k] = v
        return form_data, "form"

    return raw_body, "raw"


def _clean_headers(headers: Dict[str, str]):
    """移除不需要在代码中设置的 hop-by-hop 头。"""
    skip_keys = {
        "accept-encoding", "connection", "content-length",
        "host", "transfer-encoding", "upgrade",
    }
    for key in list(headers.keys()):
        if key.lower() in skip_keys:
            del headers[key]


def _fallback_split(cmd: str) -> List[str]:
    """当 shlex.split 失败时的回退分割。"""
    tokens = []
    current = ""
    in_quote = None
    for ch in cmd:
        if ch in ("'", '"') and in_quote is None:
            in_quote = ch
        elif ch == in_quote:
            in_quote = None
        elif ch == " " and in_quote is None:
            if current:
                tokens.append(current)
                current = ""
            continue
        else:
            current += ch
    if current:
        tokens.append(current)
    return tokens


def main():
    if len(sys.argv) < 2:
        print("用法: python curl_to_config.py <curl_command>")
        print('示例: python curl_to_config.py "curl \'https://api.example.com/data\' -H \'Cookie: x=1\'"')
        sys.exit(1)

    curl_cmd = " ".join(sys.argv[1:])
    config = parse_curl(curl_cmd)

    print("=" * 60)
    print("解析结果")
    print("=" * 60)
    print(json.dumps(config, indent=2, ensure_ascii=False))
    print()
    print("=" * 60)
    print("Python 代码")
    print("=" * 60)
    print(config_to_python(config))


if __name__ == "__main__":
    main()
