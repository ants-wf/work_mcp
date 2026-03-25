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