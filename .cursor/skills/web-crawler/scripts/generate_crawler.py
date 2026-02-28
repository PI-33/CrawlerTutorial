#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
爬虫代码生成器 — 根据配置生成完整的异步爬虫代码。

用法:
    # 从 JSON 配置文件生成
    python generate_crawler.py --config config.json --output my_crawler.py

    # 从 stdin 读取 JSON 配置
    echo '{"url":"...", "method":"GET", ...}' | python generate_crawler.py --output my_crawler.py

    # 代码调用
    from generate_crawler import generate_api_crawler, generate_html_crawler
    code = generate_api_crawler(config)
"""

import argparse
import json
import sys
import textwrap
from typing import Any, Dict, List, Optional


def generate_api_crawler(
    url: str,
    method: str = "GET",
    headers: Optional[Dict[str, str]] = None,
    cookies: Optional[Dict[str, str]] = None,
    params: Optional[Dict[str, str]] = None,
    body: Optional[Any] = None,
    body_type: str = "json",
    data_path: str = "data",
    fields: Optional[List[str]] = None,
    pagination_field: Optional[str] = None,
    pagination_step: int = 20,
    total_path: Optional[str] = None,
    max_pages: int = 100,
    output_file: str = "output.csv",
    delay_min: float = 0.5,
    delay_max: float = 1.5,
) -> str:
    """生成 API 爬虫代码。"""

    headers = headers or {}
    cookies = cookies or {}
    params = params or {}
    fields = fields or ["id", "title"]

    headers_str = _dict_to_code(headers, "HEADERS")
    cookies_str = _dict_to_code(cookies, "COOKIES") if cookies else ""
    params_str = _dict_to_code(params, "PARAMS") if params else ""

    body_str = ""
    if body:
        if body_type == "json":
            body_str = _dict_to_code(body, "REQUEST_BODY")
        else:
            body_str = _dict_to_code(body, "FORM_DATA")

    fields_str = json.dumps(fields)

    request_kwargs = _build_request_kwargs(cookies, params, body, body_type, pagination_field)

    data_extract = _build_data_extract(data_path)
    total_extract = _build_total_extract(total_path) if total_path else ""

    pagination_logic = _build_pagination(pagination_field, pagination_step, max_pages, total_path)

    code = textwrap.dedent(f'''\
        #!/usr/bin/env python3
        # -*- coding: utf-8 -*-
        """自动生成的 API 爬虫"""

        import asyncio
        import csv
        import random
        import time
        from typing import Any, Dict, List

        import httpx

        URL = {json.dumps(url)}
        METHOD = {json.dumps(method)}
        OUTPUT_FILE = {json.dumps(output_file)}
        FIELDS = {fields_str}
        DELAY_MIN = {delay_min}
        DELAY_MAX = {delay_max}

        {headers_str}
        {cookies_str}
        {params_str}
        {body_str}

        def extract_fields(item: Dict) -> Dict[str, Any]:
            """从原始数据中提取目标字段"""
            row = {{}}
            for field in FIELDS:
                parts = field.split(".")
                value = item
                for part in parts:
                    if isinstance(value, dict):
                        value = value.get(part, "")
                    else:
                        value = ""
                        break
                row[field] = value
            return row


        async def send_request({_pagination_param(pagination_field)}) -> Dict[str, Any]:
            """发送 API 请求"""
            async with httpx.AsyncClient() as client:
        {textwrap.indent(request_kwargs, "        ")}
                response = await client.request(METHOD, URL, **kwargs)
                response.raise_for_status()
                return response.json()


        async def fetch_all_data() -> List[Dict]:
            """获取所有数据"""
            all_items = []
        {textwrap.indent(pagination_logic, "    ")}
            return all_items


        def save_to_csv(data: List[Dict], filename: str):
            """保存到 CSV 文件"""
            if not data:
                print("没有数据需要保存")
                return
            with open(filename, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=data[0].keys())
                writer.writeheader()
                writer.writerows(data)
            print(f"已保存 {{len(data)}} 条数据到 {{filename}}")


        async def main():
            print(f"开始爬取: {{URL}}")
            start_time = time.time()
            data = await fetch_all_data()
            save_to_csv(data, OUTPUT_FILE)
            elapsed = time.time() - start_time
            print(f"爬取完成，耗时 {{elapsed:.1f}} 秒")


        if __name__ == "__main__":
            asyncio.run(main())
    ''')

    return code


def generate_html_crawler(
    url: str,
    headers: Optional[Dict[str, str]] = None,
    cookies: Optional[Dict[str, str]] = None,
    item_selector: str = "div.item",
    field_selectors: Optional[Dict[str, str]] = None,
    next_page_selector: str = "a.next::attr(href)",
    max_pages: int = 10,
    detail_url_selector: Optional[str] = None,
    detail_field_selectors: Optional[Dict[str, str]] = None,
    output_file: str = "output.csv",
    delay_min: float = 0.5,
    delay_max: float = 1.5,
) -> str:
    """生成 HTML 页面爬虫代码。"""

    headers = headers or {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    }
    cookies = cookies or {}
    field_selectors = field_selectors or {"title": "h2::text"}

    headers_str = _dict_to_code(headers, "HEADERS")
    cookies_str = _dict_to_code(cookies, "COOKIES") if cookies else ""

    field_extract_lines = []
    for name, selector in field_selectors.items():
        field_extract_lines.append(
            f'        item[{json.dumps(name)}] = el.css({json.dumps(selector)}).get("").strip()'
        )
    field_extract_code = "\n".join(field_extract_lines)

    detail_code = ""
    if detail_url_selector and detail_field_selectors:
        detail_field_lines = []
        for name, selector in detail_field_selectors.items():
            detail_field_lines.append(
                f'            item[{json.dumps(name)}] = sel.css({json.dumps(selector)}).get("").strip()'
            )
        detail_code = textwrap.dedent(f'''
        detail_url_raw = el.css({json.dumps(detail_url_selector)}).get("")
        if detail_url_raw:
            detail_url = detail_url_raw if detail_url_raw.startswith("http") else BASE_URL + detail_url_raw
            item["detail_url"] = detail_url
    ''')

    code = textwrap.dedent(f'''\
        #!/usr/bin/env python3
        # -*- coding: utf-8 -*-
        """自动生成的 HTML 页面爬虫"""

        import asyncio
        import csv
        import random
        import time
        from typing import Dict, List
        from urllib.parse import urljoin

        import httpx
        from parsel import Selector

        BASE_URL = {json.dumps(url)}
        OUTPUT_FILE = {json.dumps(output_file)}
        MAX_PAGES = {max_pages}
        ITEM_SELECTOR = {json.dumps(item_selector)}
        NEXT_PAGE_SELECTOR = {json.dumps(next_page_selector)}
        DELAY_MIN = {delay_min}
        DELAY_MAX = {delay_max}

        {headers_str}
        {cookies_str}

        async def parse_page(html: str) -> List[Dict]:
            """解析单页数据"""
            sel = Selector(text=html)
            items = []
            for el in sel.css(ITEM_SELECTOR):
                item = {{}}
        {field_extract_code}
                items.append(item)
            return items


        async def get_next_page_url(html: str, current_url: str) -> str:
            """获取下一页 URL"""
            sel = Selector(text=html)
            next_href = sel.css(NEXT_PAGE_SELECTOR).get("")
            if next_href:
                return urljoin(current_url, next_href)
            return ""


        async def crawl() -> List[Dict]:
            """爬取所有页面"""
            all_items = []
            current_url = BASE_URL
            kwargs = {{"headers": HEADERS, "follow_redirects": True}}
            {"kwargs['cookies'] = COOKIES" if cookies else ""}

            async with httpx.AsyncClient(**kwargs) as client:
                for page_num in range(1, MAX_PAGES + 1):
                    print(f"爬取第 {{page_num}} 页: {{current_url}}")
                    try:
                        response = await client.get(current_url, timeout=30)
                        if response.status_code != 200:
                            print(f"请求失败: {{response.status_code}}")
                            break
                    except Exception as e:
                        print(f"请求异常: {{e}}")
                        break

                    items = await parse_page(response.text)
                    all_items.extend(items)
                    print(f"  获取 {{len(items)}} 条数据")

                    next_url = await get_next_page_url(response.text, current_url)
                    if not next_url:
                        print("已到最后一页")
                        break
                    current_url = next_url
                    await asyncio.sleep(random.uniform(DELAY_MIN, DELAY_MAX))

            return all_items


        def save_to_csv(data: List[Dict], filename: str):
            """保存到 CSV"""
            if not data:
                print("没有数据需要保存")
                return
            with open(filename, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=data[0].keys())
                writer.writeheader()
                writer.writerows(data)
            print(f"已保存 {{len(data)}} 条数据到 {{filename}}")


        async def main():
            print(f"开始爬取: {{BASE_URL}}")
            start_time = time.time()
            data = await crawl()
            save_to_csv(data, OUTPUT_FILE)
            elapsed = time.time() - start_time
            print(f"爬取完成，耗时 {{elapsed:.1f}} 秒")


        if __name__ == "__main__":
            asyncio.run(main())
    ''')

    return code


def _dict_to_code(d: Any, var_name: str) -> str:
    """将字典转为 Python 代码字符串。"""
    formatted = json.dumps(d, indent=4, ensure_ascii=False)
    return f"{var_name} = {formatted}"


def _pagination_param(field: Optional[str]) -> str:
    if field:
        return f"offset: int = 0"
    return ""


def _build_request_kwargs(
    cookies: Dict, params: Dict, body: Any, body_type: str, pagination_field: Optional[str]
) -> str:
    lines = ['kwargs = {"headers": HEADERS, "timeout": 30}']
    if cookies:
        lines.append('kwargs["cookies"] = COOKIES')
    if params:
        lines.append('kwargs["params"] = {**PARAMS}')
    if body:
        if body_type == "json":
            lines.append("body = {**REQUEST_BODY}")
        else:
            lines.append("body = {**FORM_DATA}")
        if pagination_field:
            lines.append(f'body[{json.dumps(pagination_field)}] = offset')
        lines.append(f'kwargs[{"json" if body_type == "json" else "data"!r}] = body')
    elif pagination_field and params:
        lines.append(f'kwargs["params"][{json.dumps(pagination_field)}] = offset')
    return "\n".join(lines)


def _build_data_extract(data_path: str) -> str:
    parts = data_path.split(".")
    access = "response_data"
    for p in parts:
        access = f'{access}.get("{p}", {{}})'
    return access


def _build_total_extract(total_path: str) -> str:
    parts = total_path.split(".")
    access = "response_data"
    for p in parts:
        access = f'{access}.get("{p}", 0)'
    return access


def _build_pagination(
    field: Optional[str], step: int, max_pages: int, total_path: Optional[str]
) -> str:
    if not field:
        return textwrap.dedent(f"""\
            response_data = await send_request()
            items = _extract_items(response_data)
            for item in items:
                all_items.append(extract_fields(item))
        """)

    if total_path:
        total_extract = _build_total_extract(total_path)
        return textwrap.dedent(f"""\
            first_response = await send_request(offset=0)
            total = {total_extract.replace("response_data", "first_response")}
            print(f"数据总量: {{total}}")

            items = _extract_items(first_response)
            for item in items:
                all_items.append(extract_fields(item))

            offset = {step}
            while offset < total:
                response_data = await send_request(offset=offset)
                items = _extract_items(response_data)
                if not items:
                    break
                for item in items:
                    all_items.append(extract_fields(item))
                offset += {step}
                print(f"  已获取 {{len(all_items)}} 条 (offset={{offset}})")
                await asyncio.sleep(random.uniform(DELAY_MIN, DELAY_MAX))
        """)
    else:
        return textwrap.dedent(f"""\
            offset = 0
            for page in range(1, {max_pages} + 1):
                response_data = await send_request(offset=offset)
                items = _extract_items(response_data)
                if not items:
                    break
                for item in items:
                    all_items.append(extract_fields(item))
                offset += {step}
                print(f"  第 {{page}} 页: 已获取 {{len(all_items)}} 条")
                await asyncio.sleep(random.uniform(DELAY_MIN, DELAY_MAX))
        """)


def _extract_items_func(data_path: str) -> str:
    parts = data_path.split(".")
    lines = ["def _extract_items(data):", "    result = data"]
    for p in parts:
        lines.append(f'    result = result.get("{p}", []) if isinstance(result, dict) else result')
    lines.append("    return result if isinstance(result, list) else []")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="爬虫代码生成器")
    parser.add_argument("--config", help="JSON 配置文件路径")
    parser.add_argument("--output", "-o", default="generated_crawler.py", help="输出文件路径")
    parser.add_argument("--mode", choices=["api", "html"], default="api", help="爬虫模式")
    args = parser.parse_args()

    if args.config:
        with open(args.config, "r", encoding="utf-8") as f:
            config = json.load(f)
    elif not sys.stdin.isatty():
        config = json.load(sys.stdin)
    else:
        print("错误: 请通过 --config 或 stdin 提供配置")
        sys.exit(1)

    if args.mode == "api":
        code = generate_api_crawler(**config)
    else:
        code = generate_html_crawler(**config)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(code)
    print(f"爬虫代码已生成: {args.output}")


if __name__ == "__main__":
    main()
