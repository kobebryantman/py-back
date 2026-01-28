import asyncio
from tortoise import Tortoise
from src.Mysql.config import TORTOISE_ORM


async def drop_comments_table():
    await Tortoise.init(config=TORTOISE_ORM)
    conn = Tortoise.get_connection("default")
    
    try:
        await conn.execute_query("DROP TABLE IF EXISTS comments")
        print("✓ comments 表已删除")
    except Exception as e:
        print(f"✗ 删除 comments 表失败: {e}")
    finally:
        await Tortoise.close_connections()


if __name__ == "__main__":
    asyncio.run(drop_comments_table())