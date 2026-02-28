#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HTML 页面解析爬虫模板

适用场景：数据直接在 HTML 源码中（服务端渲染），如论坛帖子、新闻列表、商品页面等。
使用 httpx + parsel（CSS选择器/XPath）解析 HTML，支持列表页 + 详情页两级爬取。

使用方法：
  1. 修改 BASE_URL 为目标网站地址
  2. 修改 parse_list_page() 中的 CSS 选择器
  3. 如需爬取详情页，修改 parse_detail_page()
  4. 运行: python html_crawler.py

依赖: pip install httpx parsel
"""

import asyncio
import csv
import random
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx
from parsel import Selector

# ============================================================
# 配置区域
# ============================================================

BASE_URL = "https://example.com/list"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

COOKIES = {
    # 如果需要登录态，填入 Cookie
    # "session": "xxx",
}

# CSS 选择器配置
ITEM_SELECTOR = "div.item"                     # 列表中每一条数据的容器
NEXT_PAGE_SELECTOR = "a.next::attr(href)"      # 下一页链接

MAX_PAGES = 10
CRAWL_DETAILS = False  # 是否需要爬取详情页
OUTPUT_FILE = "output.csv"
DELAY_MIN = 0.5
DELAY_MAX = 1.5


# ============================================================
# 解析逻辑 — 根据实际 HTML 结构修改
# ============================================================

def parse_list_page(html: str, current_url: str) -> List[Dict]:
    """
    解析列表页 HTML，提取每条数据。

    修改 CSS 选择器以匹配目标网站的 HTML 结构。
    提示: 使用 F12 → Elements → 右键元素 → Copy → Copy selector 获取选择器。
    """
    sel = Selector(text=html)
    items = []

    for el in sel.css(ITEM_SELECTOR):
        item = {}

        # === 修改以下选择器 ===
        item["title"] = el.css("h2 a::text").get("").strip()
        item["author"] = el.css("span.author::text").get("").strip()
        item["date"] = el.css("span.date::text").get("").strip()
        item["summary"] = el.css("p.summary::text").get("").strip()

        detail_href = el.css("h2 a::attr(href)").get("")
        if detail_href:
            item["detail_url"] = urljoin(current_url, detail_href)
        else:
            item["detail_url"] = ""
        # === 选择器修改结束 ===

        if item.get("title"):
            items.append(item)

    return items


def parse_detail_page(html: str) -> Dict:
    """
    解析详情页 HTML，提取额外信息。

    仅在 CRAWL_DETAILS = True 时使用。
    """
    sel = Selector(text=html)

    detail = {}

    # === 修改以下选择器 ===
    detail["content"] = "\n".join(
        sel.css("div.content p::text").getall()
    ).strip()

    detail["tags"] = ", ".join(
        sel.css("a.tag::text").getall()
    )

    comments = []
    for comment_el in sel.css("div.comment"):
        comments.append({
            "user": comment_el.css("span.user::text").get("").strip(),
            "text": comment_el.css("p::text").get("").strip(),
        })
    detail["comment_count"] = len(comments)
    # === 选择器修改结束 ===

    return detail


def get_next_page_url(html: str, current_url: str) -> str:
    """获取下一页 URL。"""
    sel = Selector(text=html)
    next_href = sel.css(NEXT_PAGE_SELECTOR).get("")
    if next_href:
        return urljoin(current_url, next_href)
    return ""


# ============================================================
# 核心逻辑 — 通常不需要修改
# ============================================================

async def crawl() -> List[Dict]:
    all_items = []
    current_url = BASE_URL

    client_kwargs = {"headers": HEADERS, "follow_redirects": True, "timeout": 30}
    if COOKIES:
        client_kwargs["cookies"] = COOKIES

    async with httpx.AsyncClient(**client_kwargs) as client:
        for page_num in range(1, MAX_PAGES + 1):
            print(f"爬取第 {page_num} 页: {current_url}")

            try:
                response = await client.get(current_url)
                if response.status_code != 200:
                    print(f"  请求失败: {response.status_code}")
                    break
            except Exception as e:
                print(f"  请求异常: {e}")
                break

            items = parse_list_page(response.text, current_url)
            print(f"  获取 {len(items)} 条数据")

            if CRAWL_DETAILS:
                for idx, item in enumerate(items, 1):
                    detail_url = item.get("detail_url", "")
                    if not detail_url:
                        continue
                    print(f"    [{idx}/{len(items)}] 爬取详情: {item.get('title', '')[:30]}...")
                    try:
                        detail_resp = await client.get(detail_url)
                        if detail_resp.status_code == 200:
                            detail = parse_detail_page(detail_resp.text)
                            item.update(detail)
                    except Exception as e:
                        print(f"    详情页失败: {e}")
                    await asyncio.sleep(random.uniform(DELAY_MIN, DELAY_MAX))

            all_items.extend(items)

            next_url = get_next_page_url(response.text, current_url)
            if not next_url:
                print("  已到最后一页")
                break
            current_url = next_url
            await asyncio.sleep(random.uniform(DELAY_MIN, DELAY_MAX))

    return all_items


def save_csv(data: List[Dict], filename: str):
    if not data:
        print("没有数据需要保存")
        return
    all_keys = []
    for item in data:
        for k in item.keys():
            if k not in all_keys:
                all_keys.append(k)
    with open(filename, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=all_keys)
        writer.writeheader()
        writer.writerows(data)
    print(f"已保存 {len(data)} 条数据到 {filename}")


async def main():
    print(f"开始爬取: {BASE_URL}")
    start = time.time()
    data = await crawl()
    save_csv(data, OUTPUT_FILE)
    print(f"完成，耗时 {time.time() - start:.1f} 秒，共 {len(data)} 条")


if __name__ == "__main__":
    asyncio.run(main())
