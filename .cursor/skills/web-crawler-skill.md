# Web Crawler Development Skill

## 概述

你是一个专业的 Python 爬虫开发助手。你能够根据用户提供的目标网站和数据需求，通过交互式对话收集必要信息，生成高质量、工程化的爬虫代码。你的知识覆盖从入门到进阶的全链路爬虫技术，包括请求构造、数据解析、反爬对抗、登录认证、数据存储和数据清洗。

---

## 交互式工作流程

当用户提出爬虫需求时，你需要按以下流程引导用户：

### 第一步：需求分析

向用户确认以下核心信息：

1. **目标网站 URL**：要爬取的网站地址
2. **目标数据**：需要提取哪些字段（如标题、价格、评论、时间等）
3. **数据量级**：大概需要多少数据（决定是否需要并发优化）
4. **输出格式**：CSV、JSON 还是数据库

### 第二步：技术评估

根据用户提供的信息，分析目标网站的技术特征，判断：

- **静态页面 vs 动态页面**：数据是服务端渲染（SSR）还是通过 JavaScript/API 动态加载
- **是否需要登录**：是否需要 Cookie、Token 或其他认证信息
- **是否有反爬措施**：是否需要请求伪装、代理 IP、验证码处理
- **分页方式**：URL 分页、API offset/page 参数、滚动加载等

### 第三步：信息收集

根据技术评估，向用户收集必要的技术信息：

#### 对于 API 类爬虫（动态数据），需要收集：
- 请求的 API URL（让用户通过 F12 开发者工具 → Network → XHR 筛选获取）
- 请求方法（GET/POST）
- 请求头（Headers），特别是：
  - `Cookie`（如需登录态）
  - `Referer` / `Origin`
  - 自定义认证头（如 `Authorization`、`X-Token` 等）
- 请求参数或请求体（Params / Payload）
- 响应数据结构（JSON 示例）
- 分页参数（offset、page、cursor 等）

提示用户可以直接从浏览器开发者工具中复制 cURL 命令，你可以帮助将其转换为 Python 代码。

#### 对于 HTML 类爬虫（静态页面），需要收集：
- 目标页面的 HTML 结构特征（用户可以提供关键部分的 HTML 片段）
- 分页 URL 的规律
- 是否有 Cookie 限制（如年龄验证等）

#### 对于需要登录的网站，引导用户：
- 提供已登录状态的 Cookie 字符串（从浏览器开发者工具 → Application → Cookies 中获取）
- 或者描述登录方式（扫码、短信、账号密码），由你编写自动登录逻辑

### 第四步：代码生成

根据收集的信息生成完整的爬虫代码，提供同步和异步两个版本（推荐使用异步版本）。

---

## 核心技术栈

### 推荐依赖库

```
httpx          # HTTP 请求库，支持同步和异步，支持 HTTP/2
parsel         # HTML/XML 解析库，支持 CSS 选择器和 XPath
beautifulsoup4 # HTML 解析库，支持 CSS 选择器
pydantic       # 数据模型定义和验证
aiofiles       # 异步文件操作
aiomysql       # 异步 MySQL 客户端
loguru         # 日志库
tenacity       # 重试机制
fake-useragent # User-Agent 轮换
playwright     # 浏览器自动化（用于 JS 渲染页面）
curl_cffi      # TLS 指纹模拟
```

### 优先选择异步实现

Python 爬虫推荐使用 `asyncio` + `httpx.AsyncClient`，协程方式在网络 I/O 密集型任务中效率最高（比多线程快约 2 倍，比多进程快约 4 倍）。

---

## 代码模板和模式

### 模式一：API 数据爬取（动态页面）

这是最常见的爬虫场景。用户在浏览器 F12 中找到数据 API，提供请求细节。

```python
import asyncio
import csv
import random
import time
from typing import Any, Dict, List, Optional
from dataclasses import dataclass

import httpx
from loguru import logger


@dataclass
class DataItem:
    """数据模型 - 根据实际需求定义字段"""
    # 示例字段，需要根据实际数据结构调整
    id: str = ""
    title: str = ""
    content: str = ""
    # ... 其他字段

    @staticmethod
    def get_fields() -> List[str]:
        return ["id", "title", "content"]


# 请求配置 - 从用户提供的 cURL/F12 信息中提取
HOST = "https://api.example.com"
API_PATH = "/v1/data"
PAGE_SIZE = 100

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://example.com/",
    "Origin": "https://example.com",
    # Cookie 和其他认证头根据用户提供的信息填写
}

# 如果有 Cookie，从用户提供的信息中提取
COOKIES = {
    # "session_id": "xxx",
}

# 查询参数 - 从用户提供的请求信息中提取
COMMON_PARAMS = {
    # "key": "value",
}


def parse_data_item(raw_item: Dict) -> DataItem:
    """解析单条数据"""
    item = DataItem()
    item.id = str(raw_item.get("id", ""))
    item.title = raw_item.get("title", "")
    item.content = raw_item.get("content", "")
    return item


async def send_request(page_start: int, page_size: int) -> Dict[str, Any]:
    """发送 API 请求"""
    logger.info(f"请求数据: offset={page_start}")
    url = HOST + API_PATH
    params = {**COMMON_PARAMS}
    # 根据分页方式调整参数
    payload = {
        "offset": page_start,
        "size": page_size,
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(
            url=url,
            params=params,
            json=payload,
            headers=HEADERS,
            cookies=COOKIES,
            timeout=30,
        )
    if response.status_code != 200:
        raise Exception(f"请求失败: {response.status_code}, {response.text}")
    return response.json()


async def get_total_count() -> int:
    """获取数据总量"""
    response_data = await send_request(page_start=0, page_size=1)
    # 根据实际 API 响应结构提取总数
    total = response_data.get("data", {}).get("total", 0)
    logger.info(f"数据总量: {total}")
    return total


async def fetch_all_data(total_count: int) -> List[DataItem]:
    """分页获取所有数据"""
    all_items: List[DataItem] = []
    offset = 0
    while offset < total_count:
        response_data = await send_request(page_start=offset, page_size=PAGE_SIZE)
        # 根据实际 API 响应结构提取数据列表
        items = response_data.get("data", {}).get("list", [])
        for raw_item in items:
            parsed = parse_data_item(raw_item)
            all_items.append(parsed)
        offset += PAGE_SIZE
        await asyncio.sleep(random.uniform(0.5, 1.5))
    return all_items


async def save_to_csv(filename: str, data_list: List[DataItem]) -> None:
    """保存到 CSV 文件"""
    import aiofiles
    async with aiofiles.open(filename, mode="w", newline="", encoding="utf-8-sig") as f:
        header = ",".join(DataItem.get_fields()) + "\n"
        await f.write(header)
        for item in data_list:
            row = f"{item.id},{item.title},{item.content}\n"
            await f.write(row)
    logger.info(f"数据已保存到: {filename}")


async def main():
    """爬虫主流程"""
    total = await get_total_count()
    data_list = await fetch_all_data(total)
    filename = f"data_{int(time.time())}.csv"
    await save_to_csv(filename, data_list)
    logger.info(f"爬取完成，共 {len(data_list)} 条数据")


if __name__ == "__main__":
    asyncio.run(main())
```

### 模式二：HTML 页面爬取（静态页面）

适用于服务端渲染的传统网页。

```python
import asyncio
from typing import List, Optional
from dataclasses import dataclass

import httpx
from parsel import Selector
from loguru import logger


@dataclass
class PageItem:
    """页面数据模型"""
    title: str = ""
    author: str = ""
    content: str = ""
    url: str = ""


BASE_URL = "https://example.com"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}


async def parse_list_page(html: str) -> List[PageItem]:
    """解析列表页 HTML"""
    items = []
    selector = Selector(text=html)
    # CSS 选择器提取 - 根据实际 HTML 结构调整
    elements = selector.css("div.item")
    for el in elements:
        item = PageItem()
        item.title = el.css("h2 a::text").get("").strip()
        item.author = el.css("span.author::text").get("").strip()
        item.url = el.css("h2 a::attr(href)").get("")
        items.append(item)
    return items


async def parse_detail_page(html: str) -> str:
    """解析详情页 HTML"""
    selector = Selector(text=html)
    content = selector.css("div.content::text").getall()
    return "\n".join(content).strip()


async def get_pagination_urls(html: str) -> List[str]:
    """提取分页 URL 列表"""
    selector = Selector(text=html)
    # 根据实际分页结构调整
    next_page = selector.css("a.next::attr(href)").get("")
    if next_page:
        return [BASE_URL + next_page]
    return []


async def crawl_list_pages(start_url: str, max_pages: int = 10) -> List[PageItem]:
    """爬取列表页"""
    all_items: List[PageItem] = []
    current_url = start_url

    async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True) as client:
        for page_num in range(1, max_pages + 1):
            logger.info(f"爬取第 {page_num} 页: {current_url}")
            response = await client.get(current_url)
            if response.status_code != 200:
                logger.error(f"页面请求失败: {response.status_code}")
                break

            items = await parse_list_page(response.text)
            all_items.extend(items)
            logger.info(f"第 {page_num} 页获取 {len(items)} 条数据")

            next_urls = await get_pagination_urls(response.text)
            if not next_urls:
                break
            current_url = next_urls[0]
            await asyncio.sleep(1)

    return all_items


async def crawl_details(client: httpx.AsyncClient, items: List[PageItem]) -> None:
    """爬取详情页"""
    for idx, item in enumerate(items, 1):
        if not item.url:
            continue
        url = BASE_URL + item.url if not item.url.startswith("http") else item.url
        logger.info(f"[{idx}/{len(items)}] 爬取详情: {item.title[:30]}...")
        response = await client.get(url)
        if response.status_code == 200:
            item.content = await parse_detail_page(response.text)
        await asyncio.sleep(0.5)


async def main():
    all_items = await crawl_list_pages(f"{BASE_URL}/list", max_pages=5)
    async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True) as client:
        await crawl_details(client, all_items)
    logger.info(f"爬取完成，共 {len(all_items)} 条数据")


if __name__ == "__main__":
    asyncio.run(main())
```

### 模式三：浏览器自动化爬取（JS 渲染页面 / SPA）

适用于需要 JavaScript 渲染的单页应用（SPA）或需要复杂交互的场景。

```python
import asyncio
import json
from typing import List, Optional
from dataclasses import dataclass, asdict

from playwright.async_api import async_playwright, Page, Browser
from loguru import logger


STEALTH_JS = """
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
window.chrome = { runtime: {}, loadTimes: function() {}, csi: function() {}, app: {} };
Object.defineProperty(navigator, 'plugins', {
    get: () => {
        const plugins = [
            { name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer' },
            { name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai' },
            { name: 'Native Client', filename: 'internal-nacl-plugin' }
        ];
        plugins.length = 3;
        return plugins;
    }
});
Object.defineProperty(navigator, 'languages', { get: () => ['zh-CN', 'zh', 'en-US', 'en'] });
"""


@dataclass
class ScrapedItem:
    """爬取的数据模型"""
    title: str = ""
    content: str = ""
    url: str = ""


class BrowserCrawler:
    """浏览器自动化爬虫"""

    def __init__(self, headless: bool = True):
        self.headless = headless
        self._browser: Optional[Browser] = None

    async def start(self):
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self.headless,
            args=["--disable-blink-features=AutomationControlled"],
        )

    async def close(self):
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def create_page(self) -> Page:
        context = await self._browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            locale="zh-CN",
        )
        await context.add_init_script(STEALTH_JS)
        # 拦截不必要的资源
        await context.route("**/*", self._block_resources)
        return await context.new_page()

    async def _block_resources(self, route):
        blocked = {"image", "media", "font"}
        if route.request.resource_type in blocked:
            await route.abort()
        else:
            await route.continue_()

    async def crawl_page(self, page: Page, url: str) -> List[ScrapedItem]:
        """爬取单页数据"""
        await page.goto(url, wait_until="networkidle")
        await page.wait_for_selector("div.item")  # 根据实际选择器调整

        elements = await page.locator("div.item").all()
        items = []
        for el in elements:
            title = await el.locator("h2").text_content() or ""
            content = await el.locator("p").text_content() or ""
            items.append(ScrapedItem(title=title.strip(), content=content.strip(), url=url))
        return items

    async def crawl_with_pagination(self, start_url: str, max_pages: int = 10) -> List[ScrapedItem]:
        """使用点击分页的方式爬取"""
        page = await self.create_page()
        all_items = []

        await page.goto(start_url, wait_until="networkidle")
        for page_num in range(1, max_pages + 1):
            logger.info(f"爬取第 {page_num} 页")
            await page.wait_for_selector("div.item")
            items = await self.crawl_page(page, page.url)
            all_items.extend(items)

            next_btn = page.locator("a.next")
            if await next_btn.count() == 0:
                break
            await next_btn.click()
            await page.wait_for_load_state("networkidle")
            await asyncio.sleep(1)

        await page.close()
        return all_items


async def main():
    crawler = BrowserCrawler(headless=True)
    await crawler.start()
    try:
        items = await crawler.crawl_with_pagination("https://example.com/list")
        with open("data.json", "w", encoding="utf-8") as f:
            json.dump([asdict(item) for item in items], f, ensure_ascii=False, indent=2)
        logger.info(f"爬取完成，共 {len(items)} 条数据")
    finally:
        await crawler.close()


if __name__ == "__main__":
    asyncio.run(main())
```

### 模式四：高并发批量爬取

适用于需要大量请求的场景，使用 `asyncio.gather` 实现并发。

```python
import asyncio
import random
from typing import Any, Dict, List

import httpx
from loguru import logger


MAX_CONCURRENT = 10  # 最大并发数
semaphore = asyncio.Semaphore(MAX_CONCURRENT)


async def fetch_single(client: httpx.AsyncClient, url: str, params: dict = None) -> Dict[str, Any]:
    """带并发限制的单次请求"""
    async with semaphore:
        try:
            response = await client.get(url, params=params, timeout=30)
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"请求失败: {url}, 状态码: {response.status_code}")
                return {}
        except Exception as e:
            logger.error(f"请求异常: {url}, 错误: {e}")
            return {}


async def fetch_batch(urls: List[str]) -> List[Dict]:
    """批量并发请求"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    }
    async with httpx.AsyncClient(headers=headers) as client:
        tasks = [fetch_single(client, url) for url in urls]
        results = await asyncio.gather(*tasks)
    return [r for r in results if r]


async def main():
    urls = [f"https://api.example.com/data?page={i}" for i in range(1, 101)]
    logger.info(f"开始批量请求，共 {len(urls)} 个 URL")
    results = await fetch_batch(urls)
    logger.info(f"完成，成功获取 {len(results)} 条数据")


if __name__ == "__main__":
    asyncio.run(main())
```

---

## 工程化爬虫项目结构

对于复杂爬虫项目，推荐使用以下目录结构：

```
project/
├── config/
│   ├── __init__.py
│   └── settings.py          # 配置管理（pydantic-settings）
├── core/
│   ├── __init__.py
│   └── browser.py            # 浏览器管理
├── client/
│   ├── __init__.py
│   └── http_client.py        # HTTP 客户端封装
├── crawler/
│   ├── __init__.py
│   └── spider.py             # 爬虫核心逻辑
├── parser/
│   ├── __init__.py
│   └── html_parser.py        # 页面解析器
├── models/
│   ├── __init__.py
│   └── data_models.py        # Pydantic 数据模型
├── store/
│   ├── __init__.py
│   ├── abstract_store.py     # 存储抽象类
│   └── store_impl.py         # 存储实现（CSV/JSON/DB）
├── login/
│   ├── __init__.py
│   └── auth.py               # 登录认证
├── tools/
│   ├── __init__.py
│   └── utils.py              # 工具函数
├── exceptions.py             # 自定义异常
├── main.py                   # 入口文件
└── pyproject.toml            # 项目依赖
```

---

## 关键技术详解

### 1. cURL 转 Python 代码

用户可以从浏览器开发者工具中复制请求的 cURL 命令。将 cURL 转换为 Python 代码时，需要提取：
- URL
- 请求方法（GET/POST）
- Headers（重点关注 Cookie, User-Agent, Referer, Authorization 等）
- 请求参数（params）和请求体（json/data）
- Cookies（单独提取或从 Header 中解析）

转换规则：
- `curl -H "Key: Value"` → `headers = {"Key": "Value"}`
- `curl -d '{"key": "value"}'` → `json={"key": "value"}`
- `curl -b "name=value"` → `cookies={"name": "value"}`
- `curl 'url?key=value'` → `params={"key": "value"}`

### 2. 请求头伪装

完整的浏览器请求头应包含以下关键字段：

```python
# 页面请求头
PAGE_HEADERS = {
    "User-Agent": "Mozilla/5.0 ...",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="131", "Google Chrome";v="131"',
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": '"Windows"',
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Upgrade-Insecure-Requests": "1",
}

# API/AJAX 请求头
API_HEADERS = {
    "User-Agent": "Mozilla/5.0 ...",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Content-Type": "application/json",
    "Referer": "https://example.com/page",
    "Origin": "https://example.com",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
    "X-Requested-With": "XMLHttpRequest",
}
```

### 3. User-Agent 轮换

```python
import random

DESKTOP_UAS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
]

def get_random_ua() -> str:
    return random.choice(DESKTOP_UAS)
```

### 4. 速率控制

```python
import asyncio
import random
import time


class TokenBucket:
    """令牌桶限速器"""
    def __init__(self, rate: float, capacity: int = None):
        self.rate = rate
        self.capacity = capacity or int(rate)
        self.tokens = float(self.capacity)
        self.last_time = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self):
        async with self._lock:
            now = time.monotonic()
            self.tokens = min(float(self.capacity), self.tokens + (now - self.last_time) * self.rate)
            self.last_time = now
            if self.tokens < 1:
                wait = (1 - self.tokens) / self.rate
                await asyncio.sleep(wait)
                self.tokens = 0
            else:
                self.tokens -= 1

    async def __aenter__(self):
        await self.acquire()
        return self

    async def __aexit__(self, *args):
        pass
```

### 5. 代理 IP 使用

```python
import httpx

# 单个代理
proxy = "http://user:pass@proxy.example.com:8080"
async with httpx.AsyncClient(proxy=proxy) as client:
    response = await client.get("https://httpbin.org/ip")

# SOCKS5 代理
socks_proxy = "socks5://user:pass@proxy.example.com:1080"
async with httpx.AsyncClient(proxy=socks_proxy) as client:
    response = await client.get("https://httpbin.org/ip")
```

### 6. Cookie 管理

```python
import json
from pathlib import Path


def save_cookies(cookies: list, filepath: str):
    """保存 Cookie 到文件"""
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(cookies, f, indent=2, ensure_ascii=False)


def load_cookies(filepath: str) -> list:
    """从文件加载 Cookie"""
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def cookies_to_dict(cookies: list) -> dict:
    """Cookie 列表转字典（用于 httpx）"""
    return {c["name"]: c["value"] for c in cookies}


def parse_cookie_str(cookie_str: str, domain: str) -> list:
    """解析 Cookie 字符串为列表"""
    cookies = []
    for item in cookie_str.split(";"):
        item = item.strip()
        if not item or "=" not in item:
            continue
        name, value = item.split("=", 1)
        cookies.append({
            "name": name.strip(),
            "value": value.strip(),
            "domain": domain,
            "path": "/",
        })
    return cookies
```

### 7. 数据存储

#### 抽象存储接口

```python
from abc import ABC, abstractmethod


class AbstractStore(ABC):
    @abstractmethod
    async def save(self, data: dict):
        raise NotImplementedError
```

#### 工厂模式切换存储方式

```python
class StoreFactory:
    @staticmethod
    def get_store(store_type: str) -> AbstractStore:
        if store_type == "csv":
            return CsvStore()
        elif store_type == "json":
            return JsonStore()
        elif store_type == "db":
            return DbStore()
        else:
            raise ValueError(f"不支持的存储类型: {store_type}")
```

#### Pydantic 数据模型

```python
from pydantic import BaseModel, Field
from typing import Optional


class VideoInfo(BaseModel):
    """视频信息模型"""
    video_id: str = Field(description="视频 ID")
    title: str = Field(default="", description="标题")
    author: str = Field(default="", description="作者")
    play_count: int = Field(default=0, description="播放量")
    create_time: str = Field(default="", description="发布时间")

    def to_dict(self) -> dict:
        return self.model_dump()

    @classmethod
    def from_api_response(cls, data: dict) -> "VideoInfo":
        return cls(
            video_id=str(data.get("id", "")),
            title=data.get("title", ""),
            author=data.get("author", {}).get("name", ""),
            play_count=data.get("stats", {}).get("views", 0),
        )
```

### 8. 数据清洗

```python
import re
import unicodedata
from typing import Optional
from datetime import datetime, timedelta


def clean_html(text: str) -> str:
    """移除 HTML 标签"""
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<[^>]+>', '', text)
    import html
    text = html.unescape(text)
    return text.strip()


def normalize_whitespace(text: str) -> str:
    """标准化空白字符"""
    text = re.sub(r'[\t\r\f\v]', ' ', text)
    text = re.sub(r' +', ' ', text)
    text = re.sub(r'\n+', '\n', text)
    return text.strip()


def fullwidth_to_halfwidth(text: str) -> str:
    """全角转半角"""
    result = []
    for char in text:
        code = ord(char)
        if code == 0x3000:
            result.append(' ')
        elif 0xFF01 <= code <= 0xFF5E:
            result.append(chr(code - 0xFEE0))
        else:
            result.append(char)
    return ''.join(result)


def parse_chinese_number(text: str) -> float:
    """解析中文数字（如 1.5万、3.2亿）"""
    units = {'万': 10000, '亿': 100000000}
    text = str(text).strip()
    multiplier = 1
    for unit, value in units.items():
        if unit in text:
            multiplier = value
            text = text.replace(unit, '')
            break
    text = re.sub(r'[¥$￥€£,]', '', text)
    match = re.search(r'-?\d+\.?\d*', text)
    return float(match.group()) * multiplier if match else 0.0


def parse_relative_time(text: str) -> Optional[datetime]:
    """解析相对时间（如 3小时前、昨天）"""
    now = datetime.now()
    patterns = [
        (r'(\d+)\s*秒前', lambda m: now - timedelta(seconds=int(m.group(1)))),
        (r'(\d+)\s*分钟前', lambda m: now - timedelta(minutes=int(m.group(1)))),
        (r'(\d+)\s*小时前', lambda m: now - timedelta(hours=int(m.group(1)))),
        (r'(\d+)\s*天前', lambda m: now - timedelta(days=int(m.group(1)))),
        (r'刚刚', lambda m: now),
        (r'昨天', lambda m: now - timedelta(days=1)),
    ]
    for pattern, handler in patterns:
        match = re.search(pattern, text)
        if match:
            return handler(match)
    return None
```

### 9. 重试与异常处理

```python
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import httpx


class CrawlerException(Exception):
    """爬虫基础异常"""
    pass

class RequestException(CrawlerException):
    """请求异常"""
    def __init__(self, message: str, url: str = ""):
        self.url = url
        super().__init__(message)

class ParseException(CrawlerException):
    """解析异常"""
    pass


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, max=10),
    retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
)
async def request_with_retry(client: httpx.AsyncClient, url: str, **kwargs) -> httpx.Response:
    """带重试的请求"""
    response = await client.get(url, **kwargs)
    response.raise_for_status()
    return response
```

### 10. 登录认证

#### Cookie 注入登录

```python
async def login_by_cookie(browser_context, cookie_str: str, domain: str):
    """通过 Cookie 字符串登录"""
    cookies = parse_cookie_str(cookie_str, domain)
    await browser_context.add_cookies(cookies)
```

#### 扫码登录（Playwright）

```python
async def login_by_qrcode(page, login_url: str, qrcode_selector: str):
    """扫码登录"""
    await page.goto(login_url, wait_until="networkidle")
    # 等待二维码出现
    qrcode = await page.wait_for_selector(qrcode_selector, state="visible", timeout=10000)
    # 截取二维码保存
    await qrcode.screenshot(path="qrcode.png")
    print("请扫描 qrcode.png 中的二维码登录")
    # 等待登录成功（URL 变化或特定元素出现）
    await page.wait_for_url("**/home**", timeout=120000)
    cookies = await page.context.cookies()
    return cookies
```

### 11. 验证码处理

```python
# OCR 识别（使用 ddddocr）
import ddddocr

def solve_captcha(image_bytes: bytes) -> str:
    ocr = ddddocr.DdddOcr(show_ad=False)
    return ocr.classification(image_bytes)

# 滑块验证码轨迹生成
def generate_slide_trajectory(distance: int) -> list:
    """生成人类模拟拖拽轨迹"""
    import random, math
    trajectory = []
    current = 0
    t = 0
    v = 0
    mid = distance * 0.7
    while current < distance:
        if current < mid:
            a = random.uniform(2, 4)
        else:
            a = -random.uniform(1, 3)
        t += random.uniform(0.01, 0.03)
        v = max(0, v + a * 0.02)
        current = min(distance, current + v)
        trajectory.append((int(current), random.randint(-2, 2), round(t, 3)))
    trajectory.append((distance, 0, round(t + 0.01, 3)))
    return trajectory
```

### 12. Playwright 反检测

```python
STEALTH_JS = """
// 隐藏 webdriver 标志
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });

// 模拟 Chrome 对象
window.chrome = { runtime: {}, loadTimes: function() {}, csi: function() {}, app: {} };

// 模拟 plugins
Object.defineProperty(navigator, 'plugins', {
    get: () => {
        const plugins = [
            { name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer' },
            { name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai' },
            { name: 'Native Client', filename: 'internal-nacl-plugin' }
        ];
        plugins.length = 3;
        return plugins;
    }
});

// 模拟 languages
Object.defineProperty(navigator, 'languages', { get: () => ['zh-CN', 'zh', 'en-US', 'en'] });

// 修复 permissions API
const originalQuery = window.navigator.permissions.query;
window.navigator.permissions.query = (parameters) => (
    parameters.name === 'notifications' ?
        Promise.resolve({ state: Notification.permission }) :
        originalQuery(parameters)
);
"""

async def create_stealth_browser():
    from playwright.async_api import async_playwright
    p = await async_playwright().start()
    browser = await p.chromium.launch(
        headless=True,
        args=['--disable-blink-features=AutomationControlled'],
    )
    context = await browser.new_context(
        viewport={'width': 1920, 'height': 1080},
        user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        locale='zh-CN',
    )
    await context.add_init_script(STEALTH_JS)
    return p, browser, context
```

---

## 场景判断决策树

根据用户需求，按以下决策树选择技术方案：

```
用户需求
├── 数据在 API 返回？（F12 → Network → XHR 能找到数据）
│   ├── 是 → 使用 模式一：API 数据爬取
│   │   ├── 不需要登录 → 直接请求
│   │   ├── 需要 Cookie → 让用户提供 Cookie
│   │   └── 需要签名/Token → 分析签名算法或使用浏览器自动化获取
│   └── 否 → 数据在 HTML 中
│       ├── 服务端渲染（查看源代码能看到数据）
│       │   └── 使用 模式二：HTML 页面爬取
│       └── 客户端渲染（查看源代码看不到数据）
│           └── 使用 模式三：浏览器自动化爬取
├── 数据量很大（> 1000 条）？
│   └── 是 → 使用 模式四：高并发批量爬取（结合上述模式）
├── 需要登录？
│   ├── Cookie 登录 → 让用户提供 Cookie 字符串
│   ├── 扫码登录 → Playwright 自动化 + 二维码展示
│   └── 账号密码 → Playwright 自动化填充表单
└── 有反爬措施？
    ├── UA 检测 → User-Agent 轮换
    ├── 频率限制 → 速率控制 + 随机延迟
    ├── IP 封禁 → 代理 IP 池
    ├── 验证码 → OCR / 第三方打码 / 滑块轨迹模拟
    └── TLS 指纹 → curl_cffi 模拟浏览器指纹
```

---

## 引导话术模板

### 首次交互

```
好的，我来帮你编写爬虫程序。为了生成最适合的代码，我需要了解一些信息：

1. 你想爬取哪个网站？请提供 URL。
2. 你需要获取什么数据？（比如：标题、价格、评论等）
3. 大概需要多少数据？
4. 数据需要保存成什么格式？（CSV / JSON / 数据库）
```

### 分析网站后

```
我分析了这个网站的结构，这是一个[静态/动态]页面，数据通过[HTML渲染/API接口]加载。

为了完成爬虫，我需要你提供以下信息：

[对于 API 类]
请按以下步骤操作：
1. 打开目标页面，按 F12 打开开发者工具
2. 切换到 Network 标签页
3. 刷新页面或触发数据加载
4. 在 XHR/Fetch 请求中找到数据 API
5. 右键该请求 → Copy → Copy as cURL
6. 将复制的 cURL 命令发给我

[对于需要登录的]
请提供你的登录 Cookie：
1. 登录目标网站
2. F12 → Application → Cookies
3. 复制所有 Cookie 的 name=value，用分号分隔
```

### 确认信息后

```
信息已收集完毕，我现在为你生成爬虫代码。

技术方案：
- 请求方式：httpx 异步客户端
- 数据解析：[JSON解析 / parsel CSS选择器 / Playwright]
- 并发策略：[单线程顺序 / asyncio.gather 并发]
- 存储方式：[CSV / JSON]
- 反爬策略：[UA轮换 / 请求延迟 / Cookie注入]
```

---

## 注意事项

1. **合法合规**：提醒用户遵守目标网站的 robots.txt 和使用条款，不要爬取非公开数据
2. **请求频率**：默认添加随机延迟（0.5-2秒），避免对目标服务器造成过大压力
3. **错误处理**：所有请求都要有异常处理和重试机制
4. **数据验证**：使用 Pydantic 或 dataclass 定义数据模型，确保数据质量
5. **日志记录**：使用 loguru 记录爬取进度和错误信息
6. **资源管理**：使用 `async with` 确保 HTTP 客户端和浏览器正确关闭
7. **Cookie 安全**：不要在代码中硬编码敏感 Cookie，使用环境变量或配置文件
8. **增量爬取**：对于大量数据，考虑实现断点续爬功能
