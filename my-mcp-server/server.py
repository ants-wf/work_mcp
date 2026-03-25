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