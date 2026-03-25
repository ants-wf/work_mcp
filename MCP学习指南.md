# MCP (Model Context Protocol) 从零开始完全学习指南

> 本文档面向零基础读者，从概念到实战，手把手指导你搭建自己的 MCP Server。

---

## 目录

1. [什么是 MCP](#1-什么是-mcp)
2. [为什么需要 MCP](#2-为什么需要-mcp)
3. [核心概念与架构](#3-核心概念与架构)
4. [环境准备](#4-环境准备)
5. [第一个 MCP Server（Python）](#5-第一个-mcp-serverpython)
6. [第一个 MCP Server（TypeScript）](#6-第一个-mcp-servertypescript)
7. [在 Claude Desktop 中使用](#7-在-claude-desktop-中使用)
8. [在 VS Code Copilot 中使用](#8-在-vs-code-copilot-中使用)
9. [深入理解：Tools、Resources、Prompts](#9-深入理解toolsresourcesprompts)
10. [实战项目：搭建数据库查询 MCP Server](#10-实战项目搭建数据库查询-mcp-server)
11. [实战项目：搭建 Web 搜索 MCP Server](#11-实战项目搭建-web-搜索-mcp-server)
12. [远程部署（SSE 传输）](#12-远程部署sse-传输)
13. [调试与排错](#13-调试与排错)
14. [安全注意事项](#14-安全注意事项)
15. [学习资源汇总](#15-学习资源汇总)

---

## 1. 什么是 MCP

**MCP（Model Context Protocol，模型上下文协议）** 是 Anthropic 于 2024 年 11 月发布的一个**开放标准协议**。

**一句话解释**：MCP 就是 AI 应用与外部工具/数据之间的"USB-C 接口"——一个统一的连接标准。

### 类比理解

| 传统方式 | MCP 方式 |
|---|---|
| 每个 AI 应用为每个工具单独写集成代码 | 工具只需实现 MCP 协议，所有 AI 应用都能用 |
| N 个应用 × M 个工具 = N×M 个适配器 | N 个应用 + M 个工具 = N+M 个实现 |
| 像每种设备一种充电线 | 像所有设备都用 USB-C |

### MCP 不是什么

- **不是** 一个具体的软件或产品
- **不是** 只能在 Claude 中使用（VS Code、Cursor 等都支持）
- **不是** 替代 Function Calling（而是一种更标准化的方式来暴露可调用的函数）

---

## 2. 为什么需要 MCP

### 没有 MCP 之前的痛点

```
你的 AI 应用
    ├── 自己写代码连接 GitHub API
    ├── 自己写代码连接数据库
    ├── 自己写代码连接文件系统
    └── 自己写代码连接 Slack...
    （每换一个 AI 应用，全部重写）
```

### 有了 MCP 之后

```
MCP Server: GitHub     ─┐
MCP Server: 数据库      ─┼─ (标准 MCP 协议) ─── 任何支持 MCP 的 AI 应用
MCP Server: 文件系统    ─┤                        ├── Claude Desktop
MCP Server: Slack      ─┘                        ├── VS Code Copilot
                                                  └── Cursor 等
```

**核心价值**：写一次 MCP Server，到处可用。

---

## 3. 核心概念与架构

### 3.1 三个角色

```
┌─────────────────────────────────────────────┐
│                 MCP Host                     │
│         (Claude Desktop / VS Code)           │
│                                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │MCP Client│  │MCP Client│  │MCP Client│  │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  │
└───────┼──────────────┼──────────────┼────────┘
        │              │              │
   ┌────▼─────┐  ┌────▼─────┐  ┌────▼─────┐
   │MCP Server│  │MCP Server│  │MCP Server│
   │ (GitHub) │  │(Database)│  │ (Files)  │
   └──────────┘  └──────────┘  └──────────┘
```

| 角色 | 说明 | 示例 |
|---|---|---|
| **Host（宿主）** | 运行 AI 的应用程序 | Claude Desktop、VS Code |
| **Client（客户端）** | Host 内部负责与某个 Server 通信的模块 | 由 Host 自动管理，你不用写 |
| **Server（服务端）** | 暴露工具/数据的轻量级程序 | **你要写的就是这个** |

### 3.2 通信协议

MCP 基于 **JSON-RPC 2.0** 进行通信，支持两种传输方式：

| 传输方式 | 适用场景 | 特点 |
|---|---|---|
| **stdio** | 本地使用 | Host 直接启动 Server 进程，通过标准输入/输出通信。最简单、最常用 |
| **SSE** | 远程服务 | 通过 HTTP + Server-Sent Events 通信。适合部署在远程服务器上 |

**初学者建议**：从 stdio 开始，完全够用。

### 3.3 MCP Server 的三大能力

```
MCP Server 可以暴露:
│
├── 🔧 Tools（工具）
│   AI 可以**调用**的函数
│   例: 查询数据库、发送邮件、创建文件
│   → 类似 API 的 endpoint
│
├── 📦 Resources（资源）
│   AI 可以**读取**的数据
│   例: 文件内容、数据库记录、配置信息
│   → 类似 GET 请求获取数据
│
└── 💬 Prompts（提示模板）
    预定义的对话模板
    例: "代码审查模板"、"SQL生成模板"
    → 类似函数模板
```

### 3.4 生命周期

```
1. Host 启动 → 根据配置启动 MCP Server 进程
2. 握手 → Client 与 Server 交换能力信息（initialize）
3. 使用 → AI 根据需要调用 Tools / 读取 Resources
4. 关闭 → Host 退出时关闭 Server 进程
```

---

## 4. 环境准备

### 4.1 Python 路线（推荐新手）

#### 安装 Python

1. 去 https://www.python.org/downloads/ 下载 Python 3.10+
2. 安装时 **勾选 "Add Python to PATH"**
3. 验证安装：

```powershell
python --version
# 输出类似: Python 3.12.x
```

#### 安装 uv（推荐的 Python 包管理器）

```powershell
# Windows PowerShell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

验证安装：

```powershell
uv --version
```

#### 创建项目

```powershell
# 创建项目目录
mkdir my-mcp-server
cd my-mcp-server

# 用 uv 初始化项目
uv init

# 安装 MCP Python SDK
uv add mcp
```

### 4.2 TypeScript/Node.js 路线

#### 安装 Node.js

1. 去 https://nodejs.org/ 下载 LTS 版本（20+）
2. 安装后验证：

```powershell
node --version
npm --version
```

#### 创建项目

```powershell
mkdir my-mcp-server
cd my-mcp-server

npm init -y
npm install @modelcontextprotocol/sdk zod
npm install -D typescript @types/node
npx tsc --init
```

---

## 5. 第一个 MCP Server（Python）

### 5.1 最简示例：计算器

创建文件 `server.py`：

```python
from mcp.server.fastmcp import FastMCP

# 创建 MCP Server 实例，名字随意取
mcp = FastMCP("my-calculator")

# ===== 定义 Tool（工具）=====

@mcp.tool()
def add(a: float, b: float) -> float:
    """两个数相加"""
    return a + b

@mcp.tool()
def multiply(a: float, b: float) -> float:
    """两个数相乘"""
    return a * b

@mcp.tool()
def divide(a: float, b: float) -> str:
    """两个数相除"""
    if b == 0:
        return "错误：除数不能为零"
    return str(a / b)

# ===== 启动 Server =====
if __name__ == "__main__":
    mcp.run()
```

### 5.2 代码逐行解析

```python
from mcp.server.fastmcp import FastMCP
# FastMCP 是 Python SDK 提供的高级 API，帮你处理所有协议细节
# 你只需要写业务逻辑

mcp = FastMCP("my-calculator")
# 创建实例，"my-calculator" 是 Server 的名字（会显示在 Host 的 UI 中）

@mcp.tool()
# 这个装饰器把一个普通 Python 函数注册为 MCP Tool
# SDK 会自动从函数签名和 docstring 中提取：
#   - 参数名和类型 → 告诉 AI 该传什么参数
#   - docstring → 告诉 AI 这个工具是干什么的（很重要！）

def add(a: float, b: float) -> float:
    """两个数相加"""        # ← AI 靠这段文字决定什么时候该用这个工具
    return a + b

mcp.run()
# 启动 Server，默认使用 stdio 传输
```

### 5.3 本地测试

MCP SDK 自带一个测试工具叫 `mcp dev`：

```powershell
# 在项目目录中运行
uv run mcp dev server.py
```

这会启动一个 Web UI（通常在 http://localhost:5173），你可以：

1. 查看 Server 暴露的所有 Tools
2. 手动输入参数测试每个 Tool
3. 查看通信日志

### 5.4 用 MCP Inspector 测试

```powershell
npx @modelcontextprotocol/inspector uv run server.py
```

会打开浏览器，提供可视化的测试界面。

---

## 6. 第一个 MCP Server（TypeScript）

### 6.1 最简示例

创建文件 `src/index.ts`：

```typescript
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

// 创建 Server 实例
const server = new McpServer({
  name: "my-calculator",
  version: "1.0.0",
});

// 注册 Tool: 加法
server.tool(
  "add",                           // 工具名称
  "两个数相加",                      // 工具描述（AI 看这个决定何时调用）
  {                                 // 参数 schema（用 zod 定义）
    a: z.number().describe("第一个数"),
    b: z.number().describe("第二个数"),
  },
  async ({ a, b }) => ({           // 处理函数
    content: [{ type: "text", text: String(a + b) }],
  })
);

// 注册 Tool: 乘法
server.tool(
  "multiply",
  "两个数相乘",
  {
    a: z.number().describe("第一个数"),
    b: z.number().describe("第二个数"),
  },
  async ({ a, b }) => ({
    content: [{ type: "text", text: String(a * b) }],
  })
);

// 启动 Server
async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("Calculator MCP Server running on stdio");
}

main().catch(console.error);
```

### 6.2 编译与运行

在 `tsconfig.json` 中确保：

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "Node16",
    "moduleResolution": "Node16",
    "outDir": "./dist",
    "strict": true,
    "esModuleInterop": true
  },
  "include": ["src/**/*"]
}
```

在 `package.json` 中添加：

```json
{
  "type": "module",
  "scripts": {
    "build": "tsc",
    "start": "node dist/index.js"
  }
}
```

```powershell
npm run build
npx @modelcontextprotocol/inspector node dist/index.js
```

---

## 7. 在 Claude Desktop 中使用

### 7.1 找到配置文件

Claude Desktop 的 MCP 配置文件位置：

- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`

### 7.2 编辑配置

```json
{
  "mcpServers": {
    "my-calculator": {
      "command": "uv",
      "args": [
        "run",
        "--directory", "C:\\Users\\admin\\Desktop\\work\\my-mcp-server",
        "server.py"
      ]
    }
  }
}
```

**TypeScript 版本**：

```json
{
  "mcpServers": {
    "my-calculator": {
      "command": "node",
      "args": ["C:\\Users\\admin\\Desktop\\work\\my-mcp-server\\dist\\index.js"]
    }
  }
}
```

### 7.3 验证

1. **重启** Claude Desktop
2. 在聊天界面底部应该出现一个 🔨 图标
3. 点击可以看到你的 Tools
4. 尝试发送："帮我算一下 123.45 乘以 67.89"
5. Claude 会自动调用你的 `multiply` 工具

### 7.4 常见问题

| 问题 | 解决方案 |
|---|---|
| 看不到工具图标 | 检查 JSON 语法是否正确，路径中反斜杠用 `\\` 转义 |
| Server 启动失败 | 确保 `uv` / `node` 命令在系统 PATH 中 |
| 工具调用报错 | 查看 Claude Desktop 日志：`%APPDATA%\Claude\logs\` |

---

## 8. 在 VS Code Copilot 中使用

### 8.1 配置方式

在项目根目录创建 `.vscode/mcp.json`：

```json
{
  "servers": {
    "my-calculator": {
      "type": "stdio",
      "command": "uv",
      "args": [
        "run",
        "--directory", "${workspaceFolder}",
        "server.py"
      ]
    }
  }
}
```

### 8.2 使用方法

1. 打开 VS Code，确保安装了 GitHub Copilot 扩展
2. 打开 Copilot Chat（Ctrl+Shift+I 或点击侧栏图标）
3. 选择 Agent 模式（而非 Ask 或 Edit 模式）
4. Copilot 会自动发现并可以调用你的 MCP Tools

### 8.3 环境变量

如果你的 MCP Server 需要 API Key 等敏感信息：

```json
{
  "servers": {
    "my-server": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "server.py"],
      "env": {
        "API_KEY": "${input:apiKey}"
      }
    }
  },
  "inputs": [
    {
      "id": "apiKey",
      "type": "promptString",
      "description": "请输入 API Key",
      "password": true
    }
  ]
}
```

---

## 9. 深入理解：Tools、Resources、Prompts

### 9.1 Tools（工具）— 让 AI "做事"

Tools 是最常用的能力，AI 可以**主动调用**它们来执行操作。

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("demo")

# 简单 Tool
@mcp.tool()
def get_weather(city: str) -> str:
    """获取指定城市的天气信息"""
    # 实际项目中这里会调用天气 API
    return f"{city}今天: 晴, 25°C"

# 带复杂参数的 Tool
@mcp.tool()
def search_files(
    directory: str,
    pattern: str = "*.txt",
    max_results: int = 10
) -> str:
    """
    在指定目录中搜索匹配模式的文件。

    Args:
        directory: 要搜索的目录路径
        pattern: 文件名匹配模式，默认为 *.txt
        max_results: 最多返回结果数，默认为 10
    """
    # 实际搜索逻辑...
    return "找到 3 个文件..."
```

**关键点**：
- **docstring 非常重要**！AI 靠它决定何时调用这个工具
- 类型注解会被自动转为 JSON Schema，发给 AI
- 默认值会被自动处理为可选参数

### 9.2 Resources（资源）— 让 AI "读取数据"

Resources 暴露数据，AI 可以读取它们获取上下文信息。

```python
# 静态 Resource —— URI 是固定的
@mcp.resource("config://app-settings")
def get_app_settings() -> str:
    """返回应用配置信息"""
    return """
    app_name: MyApp
    version: 2.0
    debug: false
    """

# 动态 Resource 模板 —— URI 包含参数
@mcp.resource("users://{user_id}/profile")
def get_user_profile(user_id: str) -> str:
    """获取用户资料"""
    # 实际项目会查数据库
    return f"用户 {user_id} 的资料: ..."

# 返回二进制数据
@mcp.resource("images://logo.png")
def get_logo() -> bytes:
    """返回应用 Logo"""
    with open("logo.png", "rb") as f:
        return f.read()
```

**Resource vs Tool 的区别**：

| 特性 | Tool | Resource |
|---|---|---|
| 用途 | 执行操作 | 提供数据 |
| 触发 | AI 主动调用 | AI/用户请求读取 |
| 副作用 | 可以有（如写数据库） | 不应该有（只读） |
| 类比 | POST/PUT 请求 | GET 请求 |

### 9.3 Prompts（提示模板）— 预定义对话模板

```python
@mcp.prompt()
def code_review(code: str, language: str = "python") -> str:
    """生成代码审查的 Prompt"""
    return f"""请审查以下 {language} 代码，关注：
1. 潜在的 bug
2. 性能问题
3. 安全漏洞
4. 代码风格

```{language}
{code}
```
"""

@mcp.prompt()
def sql_helper(table_schema: str, question: str) -> str:
    """根据表结构和自然语言问题生成 SQL"""
    return f"""你是一个 SQL 专家。
根据以下表结构：
{table_schema}

请生成 SQL 回答这个问题：{question}

要求：
- 只使用标准 SQL 语法
- 添加适当的注释
"""
```

---

## 10. 实战项目：搭建数据库查询 MCP Server

### 10.1 场景

让 AI 能够查询你的 SQLite 数据库，自动编写并执行 SQL。

### 10.2 完整代码

创建文件 `db_server.py`：

```python
import sqlite3
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("db-query")

DATABASE_PATH = "example.db"

def get_connection():
    """获取数据库连接"""
    return sqlite3.connect(DATABASE_PATH)

def setup_demo_db():
    """创建演示数据库"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            category TEXT,
            stock INTEGER DEFAULT 0
        );

        INSERT OR IGNORE INTO products (id, name, price, category, stock) VALUES
        (1, 'MacBook Pro', 14999.00, '电脑', 50),
        (2, 'iPhone 15', 5999.00, '手机', 200),
        (3, 'AirPods Pro', 1899.00, '配件', 500),
        (4, 'iPad Air', 4799.00, '平板', 100),
        (5, 'Apple Watch', 2999.00, '手表', 150);

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY,
            product_id INTEGER,
            quantity INTEGER,
            order_date TEXT,
            FOREIGN KEY (product_id) REFERENCES products(id)
        );

        INSERT OR IGNORE INTO orders (id, product_id, quantity, order_date) VALUES
        (1, 1, 2, '2024-01-15'),
        (2, 2, 5, '2024-01-16'),
        (3, 3, 10, '2024-01-16'),
        (4, 2, 3, '2024-01-17'),
        (5, 4, 1, '2024-01-18');
    """)
    conn.commit()
    conn.close()

@mcp.resource("schema://tables")
def get_schema() -> str:
    """获取数据库中所有表的结构信息"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()

    schema_info = []
    for (table_name,) in tables:
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = cursor.fetchall()
        cols = [f"  {col[1]} ({col[2]})" for col in columns]
        schema_info.append(f"表 {table_name}:\n" + "\n".join(cols))

    conn.close()
    return "\n\n".join(schema_info)

@mcp.tool()
def query_database(sql: str) -> str:
    """
    执行 SQL 查询并返回结果。

    仅支持 SELECT 查询（只读），不允许修改数据。
    AI 应先读取 schema://tables 资源了解表结构，然后再生成查询。

    Args:
        sql: 要执行的 SELECT SQL 语句
    """
    # 安全检查：只允许 SELECT
    sql_stripped = sql.strip().upper()
    if not sql_stripped.startswith("SELECT"):
        return "错误：只允许执行 SELECT 查询"

    # 拒绝危险操作
    dangerous_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE"]
    for keyword in dangerous_keywords:
        if keyword in sql_stripped:
            return f"错误：不允许执行包含 {keyword} 的语句"

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql)
        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()

        if not rows:
            return "查询结果为空"

        # 格式化为表格
        result = " | ".join(columns) + "\n"
        result += " | ".join(["---"] * len(columns)) + "\n"
        for row in rows:
            result += " | ".join(str(v) for v in row) + "\n"

        result += f"\n共 {len(rows)} 条记录"
        return result
    except Exception as e:
        return f"查询错误：{e}"
    finally:
        conn.close()

@mcp.tool()
def list_tables() -> str:
    """列出数据库中所有的表名"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    conn.close()
    return "数据库中的表：\n" + "\n".join(f"- {t}" for t in tables)

if __name__ == "__main__":
    setup_demo_db()         # 首次运行创建演示数据
    mcp.run()
```

### 10.3 配置与使用

Claude Desktop 配置：

```json
{
  "mcpServers": {
    "db-query": {
      "command": "uv",
      "args": [
        "run",
        "--directory", "C:\\你的项目路径",
        "db_server.py"
      ]
    }
  }
}
```

然后你可以这样和 AI 对话：

- "数据库里有哪些表？"
- "帮我查一下所有价格超过 3000 元的产品"
- "统计一下每个产品的总销量"

AI 会自动调用你的工具来执行查询。

---

## 11. 实战项目：搭建 Web 搜索 MCP Server

### 11.1 完整代码

创建文件 `web_search_server.py`：

```python
import urllib.request
import urllib.parse
import json
import os
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("web-search")

@mcp.tool()
def fetch_url(url: str) -> str:
    """
    获取指定 URL 的网页内容（仅文本）。

    Args:
        url: 要访问的网页 URL，必须以 http:// 或 https:// 开头
    """
    # 安全检查
    if not url.startswith(("http://", "https://")):
        return "错误：URL 必须以 http:// 或 https:// 开头"

    # 阻止内网访问（防 SSRF）
    parsed = urllib.parse.urlparse(url)
    hostname = parsed.hostname or ""
    if hostname in ("localhost", "127.0.0.1", "0.0.0.0") or hostname.startswith("192.168.") or hostname.startswith("10."):
        return "错误：不允许访问内网地址"

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "MCP-WebFetch/1.0"})
        with urllib.request.urlopen(req, timeout=10) as response:
            content = response.read().decode("utf-8", errors="replace")
            # 限制返回长度
            if len(content) > 10000:
                content = content[:10000] + "\n\n... (内容已截断)"
            return content
    except Exception as e:
        return f"获取失败：{e}"

@mcp.tool()
def read_local_file(file_path: str) -> str:
    """
    读取本地文本文件内容。

    Args:
        file_path: 文件的绝对路径
    """
    # 限制可访问的目录（安全考虑）
    allowed_dirs = [
        os.path.expanduser("~/Documents"),
        os.path.expanduser("~/Desktop"),
    ]
    abs_path = os.path.abspath(file_path)

    if not any(abs_path.startswith(d) for d in allowed_dirs):
        return f"错误：只允许访问以下目录: {', '.join(allowed_dirs)}"

    try:
        with open(abs_path, "r", encoding="utf-8") as f:
            content = f.read()
        if len(content) > 50000:
            content = content[:50000] + "\n\n... (文件内容已截断)"
        return content
    except FileNotFoundError:
        return f"文件不存在: {file_path}"
    except Exception as e:
        return f"读取失败: {e}"

if __name__ == "__main__":
    mcp.run()
```

---

## 12. 远程部署（SSE 传输）

当你想让 MCP Server 运行在远程服务器上，需要使用 SSE 传输。

### 12.1 Python SSE Server

```python
from mcp.server.fastmcp import FastMCP

# 指定使用 sse 传输，配置 Host 和端口
mcp = FastMCP(
    "remote-server",
    host="0.0.0.0",
    port=8080
)

@mcp.tool()
def hello(name: str) -> str:
    """打招呼"""
    return f"Hello, {name}! (来自远程 MCP Server)"

if __name__ == "__main__":
    mcp.run(transport="sse")
```

### 12.2 客户端配置

```json
{
  "mcpServers": {
    "remote-server": {
      "url": "http://your-server-ip:8080/sse"
    }
  }
}
```

### 12.3 生产环境注意事项

| 事项 | 建议 |
|---|---|
| 认证 | 在 Server 前面加反向代理（如 Nginx），处理认证 |
| HTTPS | 生产环境必须使用 HTTPS |
| 速率限制 | 防止滥用，限制调用频率 |
| 日志 | 记录所有调用，方便排查问题 |

---

## 13. 调试与排错

### 13.1 使用 MCP Inspector

这是最有用的调试工具：

```powershell
# Python Server
npx @modelcontextprotocol/inspector uv run server.py

# Node.js Server
npx @modelcontextprotocol/inspector node dist/index.js
```

### 13.2 使用 mcp dev

```powershell
uv run mcp dev server.py
```

### 13.3 查看 Claude Desktop 日志

```powershell
# Windows
Get-Content "$env:APPDATA\Claude\logs\mcp*.log" -Tail 50
```

### 13.4 在代码中添加调试日志

```python
import sys

# MCP 使用 stdout 通信，所以日志要输出到 stderr
def log(msg):
    print(f"[DEBUG] {msg}", file=sys.stderr)

@mcp.tool()
def my_tool(param: str) -> str:
    """我的工具"""
    log(f"my_tool 被调用，参数: {param}")
    result = do_something(param)
    log(f"结果: {result}")
    return result
```

### 13.5 常见报错与解决

| 错误信息 | 可能原因 | 解决方案 |
|---|---|---|
| `spawn ENOENT` | 命令不在 PATH 中 | 用绝对路径，如 `C:\\Python312\\python.exe` |
| `Connection refused` | Server 未启动或端口不对 | 检查 Server 是否正常运行 |
| `Tool not found` | 工具名拼写错误 | 用 Inspector 确认工具名 |
| `JSON parse error` | Server 输出了非 JSON 内容到 stdout | 确保 `print()` 输出到 `stderr` |
| Server 在 Claude 中不显示 | 配置文件 JSON 格式错误 | 用 JSON 验证器检查配置文件 |

---

## 14. 安全注意事项

### 14.1 输入验证（必做）

```python
@mcp.tool()
def query_database(sql: str) -> str:
    """查询数据库"""
    # ✅ 只允许 SELECT
    if not sql.strip().upper().startswith("SELECT"):
        return "错误：只允许 SELECT 查询"

    # ✅ 使用参数化查询（如果有用户输入的值）
    # cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
```

### 14.2 文件系统访问控制

```python
import os

ALLOWED_DIRS = ["/safe/path"]

@mcp.tool()
def read_file(path: str) -> str:
    """读取文件"""
    abs_path = os.path.realpath(path)  # 解析符号链接

    # ✅ 限制访问范围
    if not any(abs_path.startswith(d) for d in ALLOWED_DIRS):
        return "错误：不允许访问该路径"
```

### 14.3 网络请求防护

```python
# ✅ 防止 SSRF（服务端请求伪造）
# 不允许访问内网地址
# 不允许访问 file:// 协议
# 设置请求超时
```

### 14.4 敏感信息

```python
import os

# ✅ 通过环境变量传递 API Key，不要硬编码
API_KEY = os.environ.get("MY_API_KEY")
if not API_KEY:
    raise ValueError("请设置 MY_API_KEY 环境变量")
```

---

## 15. 学习资源汇总

### 官方资源

| 资源 | 链接 | 说明 |
|---|---|---|
| MCP 官方文档 | https://modelcontextprotocol.io | **最权威，首选阅读** |
| MCP 协议规范 | https://spec.modelcontextprotocol.io | 协议细节，进阶阅读 |
| Python SDK | https://github.com/modelcontextprotocol/python-sdk | Python 开发者看这个 |
| TypeScript SDK | https://github.com/modelcontextprotocol/typescript-sdk | TS/JS 开发者看这个 |
| 官方 MCP Servers | https://github.com/modelcontextprotocol/servers | 大量现成示例 |
| Anthropic 博客 | https://www.anthropic.com/news/model-context-protocol | 了解设计理念 |
| VS Code MCP 文档 | https://code.visualstudio.com/docs/copilot/chat/mcp-servers | VS Code 集成指南 |

### 推荐学习路径

```
Week 1: 理解概念
├── 阅读官方文档 Introduction 和 Core Architecture
├── 阅读 Anthropic 博客了解设计理念
└── 用 Python 写第一个 Hello World MCP Server

Week 2: 动手实践
├── 完成本文档中的计算器示例
├── 在 Claude Desktop 或 VS Code 中配置并使用
├── 用 MCP Inspector 调试
└── 完成数据库查询实战项目

Week 3: 进阶
├── 阅读官方 servers 仓库源码（重点看 filesystem、sqlite）
├── 研究 Resources 和 Prompts 的用法
├── 尝试 SSE 远程部署
└── 给你自己的项目/工作流写一个实用的 MCP Server

Week 4: 深入
├── 阅读 MCP 协议规范
├── 研究 Sampling（让 Server 请求 AI 生成内容）
├── 研究多 Server 协作
└── 关注社区新的 MCP Server 和最佳实践
```

### 社区现成 MCP Server 推荐（直接用/学习参考）

| Server | 功能 | 适合学习 |
|---|---|---|
| `@modelcontextprotocol/server-filesystem` | 文件读写 | 入门 |
| `@modelcontextprotocol/server-sqlite` | SQLite 数据库 | 入门 |
| `@modelcontextprotocol/server-github` | GitHub 操作 | 中级 |
| `@modelcontextprotocol/server-puppeteer` | 浏览器自动化 | 中级 |
| `@modelcontextprotocol/server-brave-search` | 网页搜索 | 中级 |
| `@modelcontextprotocol/server-postgres` | PostgreSQL | 进阶 |

---

## 附录 A: 快速参考卡片

### Python 最小模板

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("server-name")

@mcp.tool()
def my_tool(param: str) -> str:
    """工具描述（AI 看这个）"""
    return "结果"

@mcp.resource("data://my-resource")
def my_resource() -> str:
    """资源描述"""
    return "数据"

if __name__ == "__main__":
    mcp.run()
```

### Claude Desktop 配置模板

```json
{
  "mcpServers": {
    "server-name": {
      "command": "uv",
      "args": ["run", "--directory", "项目绝对路径", "server.py"],
      "env": {
        "KEY": "value"
      }
    }
  }
}
```

### VS Code 配置模板

```json
{
  "servers": {
    "server-name": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "server.py"],
      "env": {
        "KEY": "value"
      }
    }
  }
}
```

### 常用命令

```powershell
# 安装 Python SDK
uv add mcp

# 安装 TypeScript SDK
npm install @modelcontextprotocol/sdk

# 测试 Server（Inspector）
npx @modelcontextprotocol/inspector uv run server.py

# 测试 Server（Dev UI）
uv run mcp dev server.py

# 安装官方 Server
npx -y @modelcontextprotocol/server-filesystem /path/to/dir
```

---

> **最后一句话**：MCP 的核心就是"用标准方式给 AI 提供工具和数据"。不要被概念吓到，从一个简单的 `@mcp.tool()` 开始，边做边学。
