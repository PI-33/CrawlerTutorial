# 反爬对抗技术参考

## 1. 常见反爬检测方式

| 检测方式 | 表现 | 应对策略 |
|---------|------|---------|
| UA 检测 | 403 / 空响应 | User-Agent 轮换 |
| 请求头不完整 | 403 | 使用完整浏览器请求头 |
| 频率检测 | 429 / 验证码 | 随机延迟 + 令牌桶限速 |
| Cookie 检测 | 302 跳转登录页 | 携带有效 Cookie |
| TLS 指纹 | 403 | curl_cffi 模拟 |
| Referer 检测 | 403 | 设置正确的 Referer |
| IP 封禁 | 连续 403 / 超时 | 代理 IP 池 |

## 2. 速率控制

### 随机延迟

```python
import asyncio
import random

await asyncio.sleep(random.uniform(0.5, 2.0))
```

### 令牌桶限速器

```python
import asyncio
import time


class TokenBucket:
    def __init__(self, rate: float, capacity: int = None):
        self.rate = rate
        self.capacity = capacity or int(rate)
        self.tokens = float(self.capacity)
        self.last_time = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self):
        async with self._lock:
            now = time.monotonic()
            self.tokens = min(
                float(self.capacity),
                self.tokens + (now - self.last_time) * self.rate,
            )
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


# 每秒最多 2 个请求
limiter = TokenBucket(rate=2.0)

async def fetch(url):
    async with limiter:
        ...
```

### 并发限制

```python
import asyncio

semaphore = asyncio.Semaphore(10)  # 最多 10 个并发

async def fetch(url):
    async with semaphore:
        ...
```

## 3. Cookie 管理

### 从浏览器复制 Cookie 字符串并解析

```python
def parse_cookie_str(cookie_str: str, domain: str) -> list:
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

### Cookie 持久化

```python
import json

def save_cookies(cookies: list, filepath: str):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(cookies, f, indent=2, ensure_ascii=False)

def load_cookies(filepath: str) -> list:
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)

def cookies_to_dict(cookies: list) -> dict:
    return {c["name"]: c["value"] for c in cookies}
```

## 4. 代理 IP

### httpx 使用代理

```python
import httpx

# HTTP 代理
proxy = "http://user:pass@proxy.example.com:8080"
async with httpx.AsyncClient(proxy=proxy) as client:
    response = await client.get("https://httpbin.org/ip")

# SOCKS5 代理
proxy = "socks5://user:pass@proxy.example.com:1080"
async with httpx.AsyncClient(proxy=proxy) as client:
    response = await client.get("https://httpbin.org/ip")
```

## 5. 重试机制

### 使用 tenacity

```python
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import httpx

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, max=10),
    retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
)
async def fetch_with_retry(client, url, **kwargs):
    response = await client.get(url, **kwargs)
    response.raise_for_status()
    return response
```

### 手动重试

```python
async def fetch_with_retry(client, url, max_retries=3, **kwargs):
    for attempt in range(max_retries):
        try:
            response = await client.get(url, timeout=30, **kwargs)
            if response.status_code == 429:
                wait = 2 ** (attempt + 1)
                await asyncio.sleep(wait)
                continue
            response.raise_for_status()
            return response
        except Exception as e:
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)
            else:
                raise
```

## 6. Playwright 反检测

### Stealth 脚本注入

```python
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
"""

async def create_stealth_context(browser):
    context = await browser.new_context(
        viewport={'width': 1920, 'height': 1080},
        user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        locale='zh-CN',
        timezone_id='Asia/Shanghai',
    )
    await context.add_init_script(STEALTH_JS)
    return context
```

### 资源拦截（加速页面加载）

```python
async def block_resources(route):
    blocked = {"image", "media", "font", "stylesheet"}
    if route.request.resource_type in blocked:
        await route.abort()
    else:
        await route.continue_()

await context.route("**/*", block_resources)
```

### 启动参数

```python
browser = await playwright.chromium.launch(
    headless=True,
    args=[
        '--disable-blink-features=AutomationControlled',
        '--disable-dev-shm-usage',
        '--no-sandbox',
    ],
)
```

## 7. 数据清洗常用函数

```python
import re
import html as html_module
from datetime import datetime, timedelta


def clean_html(text: str) -> str:
    """移除 HTML 标签"""
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<[^>]+>', '', text)
    return html_module.unescape(text).strip()


def normalize_whitespace(text: str) -> str:
    """标准化空白字符"""
    text = re.sub(r'[\t\r\f\v]', ' ', text)
    text = re.sub(r' +', ' ', text)
    text = re.sub(r'\n+', '\n', text)
    return text.strip()


def parse_chinese_number(text: str) -> float:
    """解析中文数字，如 1.5万 → 15000"""
    units = {'万': 10000, '亿': 100000000}
    text = str(text).strip().replace(',', '')
    multiplier = 1
    for unit, val in units.items():
        if unit in text:
            multiplier = val
            text = text.replace(unit, '')
            break
    match = re.search(r'-?\d+\.?\d*', text)
    return float(match.group()) * multiplier if match else 0.0


def parse_relative_time(text: str) -> str:
    """解析相对时间，如 3小时前 → 2025-01-15 10:30:00"""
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
            return handler(match).strftime('%Y-%m-%d %H:%M:%S')
    return text
```
