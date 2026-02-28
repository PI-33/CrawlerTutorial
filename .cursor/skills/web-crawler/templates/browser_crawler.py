#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Playwright 浏览器自动化爬虫模板

适用场景：
  - 数据通过 JavaScript 渲染（SPA / 客户端渲染），查看源代码看不到数据
  - 需要模拟用户交互（点击、滚动、填表）
  - 需要处理复杂的反爬检测

使用方法：
  1. 修改 START_URL 和选择器配置
  2. 修改 extract_page_data() 中的数据提取逻辑
  3. 运行: python browser_crawler.py

依赖: pip install playwright && playwright install chromium
"""

import asyncio
import csv
import json
import random
import time
from typing import Dict, List, Optional

from playwright.async_api import async_playwright, Page, Browser, BrowserContext

# ============================================================
# 配置区域
# ============================================================

START_URL = "https://example.com/list"

HEADLESS = True
MAX_PAGES = 10
OUTPUT_FILE = "output.csv"
DELAY_MIN = 1.0
DELAY_MAX = 2.0

# CSS 选择器
ITEM_SELECTOR = "div.item"
NEXT_BUTTON_SELECTOR = "button.next"  # 下一页按钮（或 "a.next"）

# 如果需要 Cookie 登录，填入 Cookie 字符串
COOKIE_STRING = ""
COOKIE_DOMAIN = "example.com"

# ============================================================
# 反检测 stealth 脚本
# ============================================================

STEALTH_JS = """
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
window.chrome = { runtime: {}, loadTimes: function() {}, csi: function() {}, app: {} };
Object.defineProperty(navigator, 'plugins', {
    get: () => {
        const p = [
            { name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer' },
            { name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai' },
            { name: 'Native Client', filename: 'internal-nacl-plugin' }
        ];
        p.length = 3;
        return p;
    }
});
Object.defineProperty(navigator, 'languages', { get: () => ['zh-CN', 'zh', 'en-US', 'en'] });
const origQuery = window.navigator.permissions.query;
window.navigator.permissions.query = (params) => (
    params.name === 'notifications'
        ? Promise.resolve({ state: Notification.permission })
        : origQuery(params)
);
"""


# ============================================================
# 数据提取 — 根据实际页面结构修改
# ============================================================

async def extract_page_data(page: Page) -> List[Dict]:
    """
    从当前页面提取数据。

    修改选择器以匹配目标网站的 HTML 结构。
    """
    await page.wait_for_selector(ITEM_SELECTOR, timeout=10000)
    elements = await page.locator(ITEM_SELECTOR).all()

    items = []
    for el in elements:
        item = {}

        # === 修改以下提取逻辑 ===
        item["title"] = (await el.locator("h2").text_content() or "").strip()
        item["author"] = (await el.locator("span.author").text_content() or "").strip()
        item["date"] = (await el.locator("span.date").text_content() or "").strip()

        link = await el.locator("a").first.get_attribute("href")
        item["url"] = link or ""
        # === 提取逻辑修改结束 ===

        if item.get("title"):
            items.append(item)

    return items


# ============================================================
# 核心逻辑 — 通常不需要修改
# ============================================================

def parse_cookie_string(cookie_str: str, domain: str) -> List[Dict]:
    cookies = []
    for item in cookie_str.split(";"):
        item = item.strip()
        if not item or "=" not in item:
            continue
        name, value = item.split("=", 1)
        cookies.append({
            "name": name.strip(),
            "value": value.strip(),
            "domain": f".{domain}" if not domain.startswith(".") else domain,
            "path": "/",
        })
    return cookies


async def setup_browser():
    """启动浏览器并注入反检测脚本。"""
    pw = await async_playwright().start()
    browser = await pw.chromium.launch(
        headless=HEADLESS,
        args=["--disable-blink-features=AutomationControlled"],
    )
    context = await browser.new_context(
        viewport={"width": 1920, "height": 1080},
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        ),
        locale="zh-CN",
        timezone_id="Asia/Shanghai",
    )
    await context.add_init_script(STEALTH_JS)

    # 拦截不必要的资源以提升速度
    async def block_resources(route):
        blocked = {"image", "media", "font"}
        if route.request.resource_type in blocked:
            await route.abort()
        else:
            await route.continue_()
    await context.route("**/*", block_resources)

    # 注入 Cookie
    if COOKIE_STRING:
        cookies = parse_cookie_string(COOKIE_STRING, COOKIE_DOMAIN)
        await context.add_cookies(cookies)

    page = await context.new_page()
    return pw, browser, context, page


async def crawl() -> List[Dict]:
    pw, browser, context, page = await setup_browser()
    all_items = []

    try:
        print(f"访问: {START_URL}")
        await page.goto(START_URL, wait_until="networkidle")

        for page_num in range(1, MAX_PAGES + 1):
            print(f"爬取第 {page_num} 页...")

            items = await extract_page_data(page)
            all_items.extend(items)
            print(f"  获取 {len(items)} 条，累计 {len(all_items)}")

            # 尝试点击下一页
            next_btn = page.locator(NEXT_BUTTON_SELECTOR)
            if await next_btn.count() == 0:
                print("  已到最后一页")
                break

            is_disabled = await next_btn.get_attribute("disabled")
            if is_disabled is not None:
                print("  下一页按钮已禁用")
                break

            await next_btn.click()
            await page.wait_for_load_state("networkidle")
            await asyncio.sleep(random.uniform(DELAY_MIN, DELAY_MAX))

    except Exception as e:
        print(f"爬取异常: {e}")

    finally:
        await browser.close()
        await pw.stop()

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
    print(f"开始爬取: {START_URL}")
    start = time.time()
    data = await crawl()
    save_csv(data, OUTPUT_FILE)
    print(f"完成，耗时 {time.time() - start:.1f} 秒，共 {len(data)} 条")


if __name__ == "__main__":
    asyncio.run(main())
