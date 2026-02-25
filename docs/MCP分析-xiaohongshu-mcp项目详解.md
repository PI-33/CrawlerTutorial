# MCP 详解 —— 以 xiaohongshu-mcp 项目为例

## 一、什么是 MCP（Model Context Protocol）

### 1.1 MCP 的定义

**MCP（Model Context Protocol，模型上下文协议）** 是由 Anthropic 提出的一种开放标准协议，旨在为 AI 大语言模型（LLM）提供与外部工具、数据源和服务进行交互的标准化方式。

简单来说，MCP 就是 **AI 的"USB 接口"**——正如 USB 让各种外设都能标准化接入电脑，MCP 让 AI 能标准化地调用各种外部工具和服务。

### 1.2 MCP 解决了什么问题

在没有 MCP 之前，AI 要和外部世界交互，每个 AI 客户端（如 Claude、Cursor、VSCode Copilot）都需要为每个工具写专用的集成代码。这导致了 **M×N 的适配问题**：

```
没有 MCP 时（M×N 适配）：
┌─────────┐     ┌──────────┐
│ Claude   │────>│ 小红书    │  需要专门写适配器
│ Cursor   │────>│ 小红书    │  又要写一个适配器
│ VSCode   │────>│ 小红书    │  再写一个适配器
│ Gemini   │────>│ 小红书    │  还要写一个适配器
└─────────┘     └──────────┘
```

有了 MCP 之后，只需一个标准化的 MCP Server，所有支持 MCP 的客户端都能接入：

```
有了 MCP 后（1+N 适配）：
┌─────────┐         ┌─────────────┐     ┌──────────┐
│ Claude   │──MCP──>│             │     │          │
│ Cursor   │──MCP──>│  MCP Server │────>│ 小红书    │
│ VSCode   │──MCP──>│             │     │          │
│ Gemini   │──MCP──>│             │     │          │
└─────────┘         └─────────────┘     └──────────┘
```

### 1.3 MCP 的核心概念

MCP 协议定义了三个核心角色：

| 角色 | 说明 | 在本项目中的体现 |
|------|------|------------------|
| **MCP Host** | 运行 AI 模型的应用（如 Claude Desktop、Cursor） | Claude Code CLI、Cursor 编辑器 |
| **MCP Client** | 由 Host 内建，负责与 Server 通信 | 集成在各 IDE 中 |
| **MCP Server** | 暴露工具和能力的服务端 | `xiaohongshu-mcp` 本身 |

MCP 协议基于 **JSON-RPC 2.0**，核心交互流程如下：

```
MCP Client                           MCP Server
    │                                     │
    │──── initialize (握手) ──────────>    │
    │<─── capabilities (能力声明) ─────    │
    │                                     │
    │──── tools/list (列出工具) ──────>    │
    │<─── 工具列表 + 参数Schema ──────    │
    │                                     │
    │──── tools/call (调用工具) ──────>    │
    │<─── 执行结果 ───────────────────    │
```

---

## 二、xiaohongshu-mcp 项目架构总览

### 2.1 项目基本信息

- **语言**：Go（Golang）
- **MCP SDK**：`github.com/modelcontextprotocol/go-sdk v0.7.0`（官方 Go SDK）
- **HTTP 框架**：Gin
- **浏览器自动化**：go-rod（类似 Puppeteer 的无头浏览器库）
- **传输协议**：Streamable HTTP（基于 HTTP 的 MCP 传输方式）

### 2.2 整体架构图

```
┌──────────────────────────────────────────────────────────────┐
│                      xiaohongshu-mcp                         │
│                                                              │
│  ┌──────────┐    ┌──────────────┐    ┌───────────────────┐  │
│  │  main.go  │───>│  AppServer   │───>│ XiaohongshuService│  │
│  │ (入口)    │    │ (应用服务器)  │    │   (业务服务层)     │  │
│  └──────────┘    └──────┬───────┘    └────────┬──────────┘  │
│                         │                      │             │
│              ┌──────────┼──────────┐           │             │
│              │          │          │           │             │
│        ┌─────▼────┐ ┌───▼────┐    │    ┌──────▼───────┐    │
│        │MCP Server│ │HTTP API│    │    │  go-rod      │    │
│        │(MCP协议) │ │(REST)  │    │    │ (无头浏览器)  │    │
│        └─────┬────┘ └───┬────┘    │    └──────┬───────┘    │
│              │          │          │           │             │
│              ▼          ▼          │           ▼             │
│        /mcp端点    /api/v1/*      │      小红书网页          │
│                                    │    (xiaohongshu.com)    │
└──────────────────────────────────────────────────────────────┘
```

### 2.3 目录结构解析

```
xiaohongshu-mcp/
├── main.go                 # 程序入口：解析命令行参数，初始化服务
├── app_server.go           # 应用服务器：整合 MCP Server + HTTP Server
├── mcp_server.go           # MCP 核心：定义和注册所有 MCP 工具
├── mcp_handlers.go         # MCP 工具的具体业务逻辑处理
├── handlers_api.go         # HTTP REST API 处理器（非 MCP 的传统API）
├── routes.go               # 路由配置：MCP 端点 + API 端点
├── service.go              # 业务服务层：调用浏览器自动化执行操作
├── types.go                # 类型定义：请求/响应数据结构
├── middleware.go            # Gin 中间件：CORS、错误处理
├── browser/                # 浏览器管理模块
│   └── browser.go          # 创建和配置无头浏览器实例
├── xiaohongshu/            # 小红书操作模块（核心自动化逻辑）
│   ├── login.go            # 登录相关操作
│   ├── publish.go          # 发布图文操作
│   ├── publish_video.go    # 发布视频操作
│   ├── search.go           # 搜索操作
│   ├── feeds.go            # 获取推荐列表
│   ├── feed_detail.go      # 获取帖子详情
│   ├── comment_feed.go     # 评论操作
│   ├── like_favorite.go    # 点赞/收藏操作
│   ├── user_profile.go     # 用户主页操作
│   ├── navigate.go         # 页面导航辅助
│   └── types.go            # 小红书数据类型定义
├── cookies/                # Cookie 管理
├── configs/                # 配置管理
├── pkg/                    # 公共工具包
│   ├── downloader/         # 图片下载器
│   └── xhsutil/            # 小红书工具函数
├── cmd/login/              # 独立登录工具命令行程序
├── docker/                 # Docker 部署配置
└── examples/               # 各客户端接入示例
```

---

## 三、MCP 协议在项目中的详细实现

### 3.1 MCP Server 初始化（mcp_server.go）

MCP Server 的初始化是整个 MCP 实现的起点：

```go
// 使用官方 Go SDK 创建 MCP Server 实例
func InitMCPServer(appServer *AppServer) *mcp.Server {
    server := mcp.NewServer(
        &mcp.Implementation{
            Name:    "xiaohongshu-mcp",  // Server 名称
            Version: "2.0.0",            // Server 版本
        },
        nil,  // 无额外配置
    )

    // 注册所有 13 个工具
    registerTools(server, appServer)

    return server
}
```

关键点：
- `mcp.Implementation` 用于标识这个 MCP Server 的身份，当 Client 连接时会获取到这些信息
- 所有工具通过 `registerTools()` 统一注册

### 3.2 MCP 工具注册机制

MCP 的核心能力就是 **Tools（工具）**。每个工具有三个要素：

1. **名称和描述**：告诉 AI 这个工具是做什么的
2. **参数 Schema**：告诉 AI 需要传什么参数
3. **处理函数**：实际执行的业务逻辑

以"搜索内容"工具为例：

```go
// 参数结构体 —— Go SDK 通过 jsonschema tag 自动生成 JSON Schema
type SearchFeedsArgs struct {
    Keyword string       `json:"keyword" jsonschema:"搜索关键词"`
    Filters FilterOption `json:"filters,omitempty" jsonschema:"筛选选项"`
}

// 注册工具
mcp.AddTool(server,
    &mcp.Tool{
        Name:        "search_feeds",            // 工具名称（AI 用此名称调用）
        Description: "搜索小红书内容（需要已登录）",   // 功能描述（AI 用此理解工具用途）
        Annotations: &mcp.ToolAnnotations{
            Title:        "Search Feeds",       // 人类可读的标题
            ReadOnlyHint: true,                 // 标注这是只读操作（不会修改数据）
        },
    },
    // 处理函数：接收 context、请求对象和解析好的参数
    func(ctx context.Context, req *mcp.CallToolRequest, args SearchFeedsArgs) (*mcp.CallToolResult, any, error) {
        result := appServer.handleSearchFeeds(ctx, args)
        return convertToMCPResult(result), nil, nil
    },
)
```

**Go SDK 的泛型魔法**：`mcp.AddTool` 使用了 Go 泛型，SDK 会自动：
1. 根据 `SearchFeedsArgs` 的字段和 `jsonschema` tag 生成 JSON Schema
2. 当 AI 调用这个工具时，自动将 JSON 参数反序列化为 `SearchFeedsArgs` 结构体
3. 开发者不需要手动解析参数

### 3.3 所有 13 个 MCP 工具一览

| # | 工具名称 | 功能 | 参数 | 读写性 |
|---|---------|------|------|--------|
| 1 | `check_login_status` | 检查登录状态 | 无 | 只读 |
| 2 | `get_login_qrcode` | 获取登录二维码 | 无 | 只读 |
| 3 | `delete_cookies` | 删除 cookies，重置登录 | 无 | 写（破坏性） |
| 4 | `publish_content` | 发布图文内容 | title, content, images, tags, schedule_at | 写（破坏性） |
| 5 | `list_feeds` | 获取首页推荐列表 | 无 | 只读 |
| 6 | `search_feeds` | 搜索内容 | keyword, filters | 只读 |
| 7 | `get_feed_detail` | 获取帖子详情+评论 | feed_id, xsec_token, load_all_comments... | 只读 |
| 8 | `user_profile` | 获取用户主页 | user_id, xsec_token | 只读 |
| 9 | `post_comment_to_feed` | 发表评论 | feed_id, xsec_token, content | 写（破坏性） |
| 10 | `reply_comment_in_feed` | 回复评论 | feed_id, xsec_token, comment_id, user_id, content | 写（破坏性） |
| 11 | `publish_with_video` | 发布视频内容 | title, content, video, tags, schedule_at | 写（破坏性） |
| 12 | `like_feed` | 点赞/取消点赞 | feed_id, xsec_token, unlike | 写（破坏性） |
| 13 | `favorite_feed` | 收藏/取消收藏 | feed_id, xsec_token, unfavorite | 写（破坏性） |

注意 `Annotations` 中的 `ReadOnlyHint` 和 `DestructiveHint`：
- `ReadOnlyHint: true` —— 告诉 AI 这个工具不会修改任何数据，可以安全调用
- `DestructiveHint: true` —— 告诉 AI 这个工具会修改数据，需要用户确认

### 3.4 MCP 传输层：Streamable HTTP

MCP 协议支持多种传输方式，本项目使用的是 **Streamable HTTP**：

```go
// routes.go 中的核心路由配置
mcpHandler := mcp.NewStreamableHTTPHandler(
    func(r *http.Request) *mcp.Server {
        return appServer.mcpServer  // 返回 MCP Server 实例
    },
    &mcp.StreamableHTTPOptions{
        JSONResponse: true,  // 使用 JSON 格式响应
    },
)
router.Any("/mcp", gin.WrapH(mcpHandler))        // 主 MCP 端点
router.Any("/mcp/*path", gin.WrapH(mcpHandler))   // 子路径也支持
```

**Streamable HTTP 的特点**：
- 基于标准 HTTP 协议，兼容性好
- 支持 JSON 和 SSE（Server-Sent Events）两种响应格式
- 不需要 WebSocket，部署更简单
- 适合无状态或轻量有状态的服务

客户端配置只需指向 `http://localhost:18060/mcp` 即可：

```json
// Cursor 配置（.cursor/mcp.json）
{
    "mcpServers": {
        "xiaohongshu-mcp": {
            "url": "http://localhost:18060/mcp"
        }
    }
}
```

### 3.5 MCP 工具结果返回

MCP 协议定义了标准的结果返回格式。本项目使用了一个内部中间类型 `MCPToolResult`，然后转换为官方 SDK 格式：

```go
// 内部结果类型
type MCPToolResult struct {
    Content []MCPContent `json:"content"`
    IsError bool         `json:"isError,omitempty"`
}

type MCPContent struct {
    Type     string `json:"type"`      // "text" 或 "image"
    Text     string `json:"text"`      // 文本内容
    MimeType string `json:"mimeType"`  // 图片 MIME 类型
    Data     string `json:"data"`      // Base64 编码的图片数据
}

// 转换为官方 SDK 格式
func convertToMCPResult(result *MCPToolResult) *mcp.CallToolResult {
    var contents []mcp.Content
    for _, c := range result.Content {
        switch c.Type {
        case "text":
            contents = append(contents, &mcp.TextContent{Text: c.Text})
        case "image":
            imageData, _ := base64.StdEncoding.DecodeString(c.Data)
            contents = append(contents, &mcp.ImageContent{
                Data:     imageData,
                MIMEType: c.MimeType,
            })
        }
    }
    return &mcp.CallToolResult{
        Content: contents,
        IsError: result.IsError,
    }
}
```

MCP 的结果可以包含多种内容类型：
- **TextContent**：文本结果（最常用）
- **ImageContent**：图片内容（如登录二维码）
- **IsError**：标记是否为错误结果

### 3.6 Panic Recovery 机制

项目为 MCP 工具实现了优雅的 panic 恢复，防止单个工具的异常导致整个服务崩溃：

```go
func withPanicRecovery[T any](
    toolName string,
    handler func(context.Context, *mcp.CallToolRequest, T) (*mcp.CallToolResult, any, error),
) func(context.Context, *mcp.CallToolRequest, T) (*mcp.CallToolResult, any, error) {

    return func(ctx context.Context, req *mcp.CallToolRequest, args T) (result *mcp.CallToolResult, resp any, err error) {
        defer func() {
            if r := recover(); r != nil {
                // 记录日志 + 返回友好错误信息给 AI
                result = &mcp.CallToolResult{
                    Content: []mcp.Content{
                        &mcp.TextContent{
                            Text: fmt.Sprintf("工具 %s 执行时发生内部错误: %v", toolName, r),
                        },
                    },
                    IsError: true,
                }
            }
        }()
        return handler(ctx, req, args)
    }
}
```

---

## 四、一次完整的 MCP 调用流程

以用户在 Claude Code 中说"帮我搜索小红书上关于美食的内容"为例：

```
用户输入: "帮我搜索小红书上关于美食的内容"
    │
    ▼
┌──────────────────────────────────────────────────┐
│ Step 1: AI 理解意图                                │
│ Claude 理解到需要搜索小红书内容                       │
│ 决定调用 search_feeds 工具                          │
└──────────────────────┬───────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│ Step 2: MCP Client 发送 JSON-RPC 请求              │
│ POST http://localhost:18060/mcp                   │
│ {                                                 │
│   "jsonrpc": "2.0",                               │
│   "method": "tools/call",                         │
│   "params": {                                     │
│     "name": "search_feeds",                       │
│     "arguments": {                                │
│       "keyword": "美食"                            │
│     }                                             │
│   },                                              │
│   "id": 1                                         │
│ }                                                 │
└──────────────────────┬───────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│ Step 3: MCP Server 路由匹配                        │
│ Gin 路由 /mcp → StreamableHTTPHandler             │
│ → MCP SDK 解析 JSON-RPC → 匹配 search_feeds 工具   │
│ → 自动反序列化参数为 SearchFeedsArgs                 │
└──────────────────────┬───────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│ Step 4: 执行业务逻辑（mcp_handlers.go）             │
│ handleSearchFeeds(ctx, SearchFeedsArgs{            │
│   Keyword: "美食",                                 │
│ })                                                │
│ → 调用 XiaohongshuService.SearchFeeds()            │
└──────────────────────┬───────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│ Step 5: 浏览器自动化（service.go + xiaohongshu/）   │
│ 1. 创建无头浏览器实例（加载已保存的 cookies）         │
│ 2. 导航到小红书搜索页面                              │
│ 3. 输入搜索关键词 "美食"                             │
│ 4. 等待页面加载                                     │
│ 5. 从 DOM 中提取搜索结果                             │
│ 6. 关闭浏览器                                       │
└──────────────────────┬───────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│ Step 6: 返回 MCP 格式结果                           │
│ {                                                 │
│   "jsonrpc": "2.0",                               │
│   "result": {                                     │
│     "content": [{                                 │
│       "type": "text",                             │
│       "text": "[搜索结果 JSON]"                    │
│     }]                                            │
│   },                                              │
│   "id": 1                                         │
│ }                                                 │
└──────────────────────┬───────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│ Step 7: AI 总结并回复用户                           │
│ Claude 解析搜索结果 JSON，用自然语言总结给用户        │
│ "我帮你搜索了小红书上关于美食的内容，找到了以下结果..." │
└──────────────────────────────────────────────────┘
```

---

## 五、项目的双重接口设计

本项目同时提供了两套接口，这是一个值得学习的架构设计：

### 5.1 MCP 接口（面向 AI）

- 端点：`/mcp`
- 协议：JSON-RPC 2.0 over Streamable HTTP
- 使用者：AI 客户端（Claude、Cursor、VSCode 等）
- 工具发现：AI 通过 `tools/list` 自动发现可用工具

### 5.2 REST API 接口（面向传统应用）

- 端点：`/api/v1/*`
- 协议：标准 HTTP REST
- 使用者：传统 Web/移动应用
- 端点示例：
  - `GET /api/v1/login/status` —— 检查登录状态
  - `POST /api/v1/publish` —— 发布内容
  - `GET /api/v1/feeds/list` —— 获取推荐列表
  - `POST /api/v1/feeds/search` —— 搜索内容

### 5.3 共享业务逻辑

两套接口共享同一个 `XiaohongshuService` 业务服务层：

```
MCP 工具处理器 ─────┐
                    ├──> XiaohongshuService ──> 浏览器自动化
REST API 处理器 ────┘
```

这种设计的好处：
- **代码复用**：业务逻辑只需写一次
- **灵活接入**：AI 用 MCP，传统应用用 REST
- **易于测试**：可以用 REST API 单独测试业务逻辑

---

## 六、浏览器自动化层（小红书操作的核心）

### 6.1 工作原理

项目使用 `go-rod` 库控制 Chromium 无头浏览器，模拟真人操作小红书网页：

```go
func newBrowser() *headless_browser.Browser {
    return browser.NewBrowser(
        configs.IsHeadless(),                              // 是否无头模式
        browser.WithBinPath(configs.GetBinPath()),         // 浏览器路径
    )
}
```

每次操作的流程：
1. **创建浏览器实例** → 加载已保存的 Cookies
2. **打开新页面** → 导航到目标 URL
3. **DOM 操作** → 模拟点击、输入、文件上传等
4. **提取数据** → 从页面 DOM 中提取所需信息
5. **关闭浏览器** → 释放资源

### 6.2 Cookies 持久化

登录状态通过 Cookies 文件持久化保存，实现"登录一次，长期使用"：

```go
// 保存 cookies
func saveCookies(page *rod.Page) error {
    cks, _ := page.Browser().GetCookies()
    data, _ := json.Marshal(cks)
    cookieLoader := cookies.NewLoadCookie(cookies.GetCookiesFilePath())
    return cookieLoader.SaveCookies(data)
}

// 加载 cookies（在创建浏览器时自动加载）
if data, err := cookieLoader.LoadCookies(); err == nil {
    opts = append(opts, headless_browser.WithCookies(string(data)))
}
```

---

## 七、MCP 与传统 API 的对比

| 维度 | MCP | 传统 REST API |
|------|-----|--------------|
| 调用者 | AI 大语言模型 | 程序/人 |
| 工具发现 | 自动（tools/list） | 手动（看文档） |
| 参数传递 | AI 根据 Schema 自动构造 | 开发者手动构造 |
| 结果理解 | AI 自然语言总结 | 程序解析 JSON |
| 错误处理 | AI 可以理解错误并重试 | 程序按状态码处理 |
| 组合调用 | AI 自动编排多工具 | 开发者手动编排 |
| 安全提示 | ReadOnlyHint/DestructiveHint | 需要额外文档说明 |

---

## 八、如何接入各种 MCP 客户端

本项目支持所有兼容 MCP Streamable HTTP 的客户端：

### Cursor

```json
// .cursor/mcp.json
{
    "mcpServers": {
        "xiaohongshu-mcp": {
            "url": "http://localhost:18060/mcp"
        }
    }
}
```

### VSCode

```json
// .vscode/mcp.json
{
    "servers": {
        "xiaohongshu-mcp": {
            "url": "http://localhost:18060/mcp",
            "type": "http"
        }
    }
}
```

### Claude Code CLI

```bash
claude mcp add --transport http xiaohongshu-mcp http://localhost:18060/mcp
```

### Gemini CLI

```json
// ~/.gemini/settings.json
{
    "mcpServers": {
        "xiaohongshu": {
            "httpUrl": "http://localhost:18060/mcp",
            "timeout": 30000
        }
    }
}
```

---

## 九、总结

### MCP 的核心要点

1. **标准化协议**：MCP 是 AI 与外部工具交互的标准协议，基于 JSON-RPC 2.0
2. **工具驱动**：MCP Server 通过注册 Tool 来声明能力，AI 自动发现和调用
3. **Schema 自描述**：每个工具通过 JSON Schema 描述参数，AI 能理解如何正确调用
4. **传输灵活**：支持 Streamable HTTP、SSE、Stdio 等多种传输方式
5. **生态通用**：一个 MCP Server 可以被所有支持 MCP 的 AI 客户端使用

### xiaohongshu-mcp 的设计亮点

1. **使用官方 Go SDK**：`modelcontextprotocol/go-sdk`，符合标准规范
2. **双接口设计**：同时提供 MCP + REST API，最大化兼容性
3. **泛型参数解析**：利用 Go 泛型 + jsonschema tag 自动生成工具 Schema
4. **Panic Recovery**：为每个工具包装了 panic 恢复，确保服务稳定
5. **工具注解**：使用 ReadOnlyHint/DestructiveHint 帮助 AI 理解工具安全性
6. **浏览器自动化**：通过 go-rod 控制无头浏览器，模拟真人操作
7. **Cookie 持久化**：登录一次即可长期使用，降低使用门槛
