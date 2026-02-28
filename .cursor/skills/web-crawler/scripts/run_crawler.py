#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用爬虫执行器 — 支持 API 和 HTML 两种模式，输出 CSV 文件。

用法:
    # API 模式
    python run_crawler.py \
      --url "https://api.example.com/data" \
      --method POST \
      --headers '{"Cookie":"xxx"}' \
      --body '{"page":1,"size":20}' \
      --data-path "data.list" \
      --fields "id,title,price" \
      --pagination-field "page" \
      --pagination-start 1 \
      --pagination-step 1 \
      --total-path "data.total" \
      --output data.csv

    # HTML 模式
    python run_crawler.py \
      --url "https://example.com/list" \
      --mode html \
      --item-selector "div.item" \
      --field-selectors '{"title":"h2::text","price":"span.price::text"}' \
      --next-page-selector "a.next::attr(href)" \
      --max-pages 10 \
      --output data.csv
"""

import argparse
import asyncio
import csv
import json
import random
import sys
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

try:
    import httpx
except ImportError:
    print("错误: 需要安装 httpx。运行: pip install httpx")
    sys.exit(1)


DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

DEFAULT_PAGE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


def extract_nested(data: Any, path: str, default: Any = None) -> Any:
    """从嵌套字典中按点分路径提取值。"""
    if not path:
        return data
    parts = path.split(".")
    current = data
    for part in parts:
        if isinstance(current, dict):
            current = current.get(part, default)
        elif isinstance(current, list) and part.isdigit():
            idx = int(part)
            current = current[idx] if idx < len(current) else default
        else:
            return default
    return current


def flatten_item(item: Dict, fields: List[str]) -> Dict[str, Any]:
    """从原始数据提取指定字段（支持嵌套路径）。"""
    row = {}
    for field in fields:
        val = extract_nested(item, field, "")
        col_name = field.replace(".", "_")
        if isinstance(val, (list, dict)):
            row[col_name] = json.dumps(val, ensure_ascii=False)
        else:
            row[col_name] = val
    return row


def save_csv(data: List[Dict], filename: str):
    """保存数据到 CSV 文件。"""
    if not data:
        print("没有数据需要保存")
        return
    with open(filename, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    print(f"已保存 {len(data)} 条数据到 {filename}")


async def run_api_crawler(args) -> List[Dict]:
    """API 模式爬虫。"""
    headers = {**DEFAULT_HEADERS}
    if args.headers:
        headers.update(json.loads(args.headers))

    cookies = json.loads(args.cookies) if args.cookies else {}
    params = json.loads(args.params) if args.params else {}
    body_template = json.loads(args.body) if args.body else None

    fields = [f.strip() for f in args.fields.split(",")]
    data_path = args.data_path
    total_path = args.total_path

    all_items = []
    page_val = args.pagination_start
    max_retries = 3

    for page_num in range(1, args.max_pages + 1):
        request_kwargs: Dict[str, Any] = {
            "headers": headers,
            "timeout": 30,
        }
        if cookies:
            request_kwargs["cookies"] = cookies
        if params:
            request_kwargs["params"] = {**params}

        if body_template is not None:
            body = {**body_template}
            if args.pagination_field:
                body[args.pagination_field] = page_val
            request_kwargs["json" if args.body_type == "json" else "data"] = body
        elif args.pagination_field and params:
            request_kwargs["params"][args.pagination_field] = page_val

        response_data = None
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.request(
                        args.method, args.url, **request_kwargs
                    )
                    if response.status_code == 429:
                        wait = 2 ** (attempt + 1)
                        print(f"  被限流，等待 {wait} 秒后重试...")
                        await asyncio.sleep(wait)
                        continue
                    response.raise_for_status()
                    response_data = response.json()
                    break
            except Exception as e:
                if attempt < max_retries - 1:
                    print(f"  请求失败 ({e})，重试 {attempt + 2}/{max_retries}...")
                    await asyncio.sleep(2 ** attempt)
                else:
                    print(f"  请求最终失败: {e}")

        if response_data is None:
            break

        items = extract_nested(response_data, data_path, [])
        if not isinstance(items, list):
            items = [items] if items else []

        if not items:
            print(f"  第 {page_num} 页无数据，停止")
            break

        for item in items:
            all_items.append(flatten_item(item, fields))

        print(f"  第 {page_num} 页: +{len(items)} 条，累计 {len(all_items)} 条")

        if total_path:
            total = extract_nested(response_data, total_path, 0)
            if total and len(all_items) >= int(total):
                print(f"  已获取全部 {total} 条数据")
                break

        if not args.pagination_field:
            break

        page_val += args.pagination_step
        await asyncio.sleep(random.uniform(args.delay_min, args.delay_max))

    return all_items


async def run_html_crawler(args) -> List[Dict]:
    """HTML 模式爬虫。"""
    try:
        from parsel import Selector
    except ImportError:
        print("错误: HTML 模式需要安装 parsel。运行: pip install parsel")
        sys.exit(1)

    headers = {**DEFAULT_PAGE_HEADERS}
    if args.headers:
        headers.update(json.loads(args.headers))

    cookies = json.loads(args.cookies) if args.cookies else {}
    field_selectors = json.loads(args.field_selectors) if args.field_selectors else {}

    if not field_selectors:
        print("错误: HTML 模式需要 --field-selectors")
        sys.exit(1)

    all_items = []
    current_url = args.url

    client_kwargs: Dict[str, Any] = {"headers": headers, "follow_redirects": True}
    if cookies:
        client_kwargs["cookies"] = cookies

    async with httpx.AsyncClient(**client_kwargs) as client:
        for page_num in range(1, args.max_pages + 1):
            print(f"  爬取第 {page_num} 页: {current_url}")

            try:
                response = await client.get(current_url, timeout=30)
                if response.status_code != 200:
                    print(f"  请求失败: {response.status_code}")
                    break
            except Exception as e:
                print(f"  请求异常: {e}")
                break

            sel = Selector(text=response.text)
            elements = sel.css(args.item_selector)

            page_count = 0
            for el in elements:
                item = {}
                for name, selector in field_selectors.items():
                    item[name] = el.css(selector).get("").strip()
                all_items.append(item)
                page_count += 1

            print(f"    获取 {page_count} 条，累计 {len(all_items)} 条")

            next_href = sel.css(args.next_page_selector).get("")
            if not next_href:
                print("  已到最后一页")
                break
            current_url = urljoin(current_url, next_href)
            await asyncio.sleep(random.uniform(args.delay_min, args.delay_max))

    return all_items


async def async_main(args):
    print(f"爬虫启动 [{args.mode.upper()} 模式]")
    print(f"目标: {args.url}")
    start = time.time()

    if args.mode == "api":
        data = await run_api_crawler(args)
    else:
        data = await run_html_crawler(args)

    save_csv(data, args.output)
    elapsed = time.time() - start
    print(f"完成，耗时 {elapsed:.1f} 秒")


def main():
    parser = argparse.ArgumentParser(
        description="通用爬虫执行器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument("--url", required=True, help="目标 URL")
    parser.add_argument("--mode", choices=["api", "html"], default="api", help="爬虫模式")
    parser.add_argument("--method", default="GET", help="HTTP 方法 (仅 API 模式)")
    parser.add_argument("--headers", help="额外请求头 (JSON 字符串)")
    parser.add_argument("--cookies", help="Cookie (JSON 字符串)")
    parser.add_argument("--params", help="URL 查询参数 (JSON 字符串)")
    parser.add_argument("--body", help="请求体 (JSON 字符串, 仅 API 模式)")
    parser.add_argument("--body-type", choices=["json", "form"], default="json")
    parser.add_argument("--output", "-o", default="output.csv", help="输出文件名")
    parser.add_argument("--delay-min", type=float, default=0.5, help="最小请求间隔 (秒)")
    parser.add_argument("--delay-max", type=float, default=1.5, help="最大请求间隔 (秒)")
    parser.add_argument("--max-pages", type=int, default=100, help="最大页数")

    api_group = parser.add_argument_group("API 模式选项")
    api_group.add_argument("--data-path", default="data", help="JSON 响应中数据列表的路径 (如 data.list)")
    api_group.add_argument("--fields", default="id,title", help="要提取的字段 (逗号分隔, 支持嵌套如 user.name)")
    api_group.add_argument("--pagination-field", help="分页参数字段名 (如 offset, page)")
    api_group.add_argument("--pagination-start", type=int, default=0, help="分页起始值")
    api_group.add_argument("--pagination-step", type=int, default=20, help="分页步长")
    api_group.add_argument("--total-path", help="JSON 响应中总数的路径 (如 data.total)")

    html_group = parser.add_argument_group("HTML 模式选项")
    html_group.add_argument("--item-selector", default="div.item", help="数据项 CSS 选择器")
    html_group.add_argument("--field-selectors", help='字段选择器 (JSON, 如 {"title":"h2::text"})')
    html_group.add_argument("--next-page-selector", default='a.next::attr(href)', help="下一页链接选择器")

    args = parser.parse_args()
    asyncio.run(async_main(args))


if __name__ == "__main__":
    main()
