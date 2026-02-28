#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API 数据爬取模板

适用场景：目标数据通过 API 接口返回（F12 → Network → XHR 能找到数据请求）。
使用 httpx 异步客户端发送请求，解析 JSON 响应，分页遍历，输出 CSV。

使用方法：
  1. 将 URL, HEADERS, COOKIES, REQUEST_BODY 替换为实际值（从 cURL 命令或 F12 中获取）
  2. 修改 parse_item() 函数中的字段提取逻辑
  3. 修改 DATA_PATH 为 JSON 响应中数据列表的路径
  4. 修改分页逻辑（PAGINATION_FIELD, PAGE_SIZE）
  5. 运行: python api_crawler.py
"""

import asyncio
import csv
import random
import time
from typing import Any, Dict, List

import httpx

# ============================================================
# 配置区域 — 从 cURL 或 F12 中获取以下信息
# ============================================================

URL = "https://api.example.com/v1/data"
METHOD = "POST"  # GET 或 POST

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://example.com/",
    "Origin": "https://example.com",
    "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="131", "Google Chrome";v="131"',
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": '"Windows"',
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
}

COOKIES = {
    # "session_id": "xxx",
    # "token": "xxx",
}

PARAMS = {
    # URL 查询参数
    # "lang": "zh-CN",
}

REQUEST_BODY = {
    # POST 请求体（如果是 GET 请求，留空即可）
    "offset": 0,
    "size": 20,
}

# 数据在 JSON 响应中的路径（如 response["data"]["list"]，则填 "data.list"）
DATA_PATH = "data.list"
# 总数在 JSON 响应中的路径（用于计算分页，如 response["data"]["total"]）
TOTAL_PATH = "data.total"
# 分页字段名（在 REQUEST_BODY 或 PARAMS 中的 key）
PAGINATION_FIELD = "offset"
PAGE_SIZE = 20

OUTPUT_FILE = "output.csv"
DELAY_MIN = 0.5
DELAY_MAX = 1.5


# ============================================================
# 数据解析 — 根据实际 API 响应结构修改
# ============================================================

def parse_item(raw: Dict) -> Dict[str, Any]:
    """
    从 API 返回的单条数据中提取目标字段。

    根据实际数据结构修改此函数。字典的 key 将成为 CSV 的列名。
    """
    return {
        "id": raw.get("id", ""),
        "title": raw.get("title", ""),
        "content": raw.get("content", ""),
        "author": raw.get("author", {}).get("name", ""),
        "create_time": raw.get("createTime", ""),
        # 添加更多字段...
    }


# ============================================================
# 核心逻辑 — 通常不需要修改
# ============================================================

def extract_nested(data: Any, path: str, default: Any = None) -> Any:
    parts = path.split(".")
    current = data
    for part in parts:
        if isinstance(current, dict):
            current = current.get(part, default)
        else:
            return default
    return current


async def send_request(offset: int = 0) -> Dict[str, Any]:
    body = {**REQUEST_BODY, PAGINATION_FIELD: offset}
    async with httpx.AsyncClient() as client:
        if METHOD.upper() == "POST":
            response = await client.post(
                URL, params=PARAMS, json=body,
                headers=HEADERS, cookies=COOKIES, timeout=30,
            )
        else:
            params = {**PARAMS, PAGINATION_FIELD: str(offset)}
            response = await client.get(
                URL, params=params,
                headers=HEADERS, cookies=COOKIES, timeout=30,
            )
        response.raise_for_status()
        return response.json()


async def get_total() -> int:
    data = await send_request(0)
    total = extract_nested(data, TOTAL_PATH, 0)
    print(f"数据总量: {total}")
    return int(total)


async def fetch_all() -> List[Dict]:
    total = await get_total()
    all_items = []
    offset = 0

    while offset < total:
        print(f"请求数据: {PAGINATION_FIELD}={offset}")
        try:
            response_data = await send_request(offset)
            items = extract_nested(response_data, DATA_PATH, [])
            if not items:
                break
            for raw in items:
                all_items.append(parse_item(raw))
            print(f"  获取 {len(items)} 条，累计 {len(all_items)}/{total}")
        except Exception as e:
            print(f"  请求失败: {e}")
            break

        offset += PAGE_SIZE
        await asyncio.sleep(random.uniform(DELAY_MIN, DELAY_MAX))

    return all_items


def save_csv(data: List[Dict], filename: str):
    if not data:
        print("没有数据需要保存")
        return
    with open(filename, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    print(f"已保存 {len(data)} 条数据到 {filename}")


async def main():
    print(f"开始爬取: {URL}")
    start = time.time()
    data = await fetch_all()
    save_csv(data, OUTPUT_FILE)
    print(f"完成，耗时 {time.time() - start:.1f} 秒")


if __name__ == "__main__":
    asyncio.run(main())
