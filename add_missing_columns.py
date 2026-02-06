import asyncio
import aiomysql

async def check_column_exists(cursor, table_name, column_name):
    """检查列是否存在"""
    await cursor.execute(f"""
        SELECT COLUMN_NAME 
        FROM INFORMATION_SCHEMA.COLUMNS 
        WHERE TABLE_SCHEMA = 'back' 
        AND TABLE_NAME = '{table_name}' 
        AND COLUMN_NAME = '{column_name}'
    """)
    result = await cursor.fetchone()
    return result is not None

async def add_missing_columns():
    """添加缺失的列到数据库表中"""
    conn = None
    cursor = None
    try:
        # 连接数据库
        conn = await aiomysql.connect(
            host='localhost',
            port=3306,
            user='root',
            password='123456',
            db='back',
            autocommit=True
        )
        
        cursor = await conn.cursor()
        
        # 添加缺失的列到 rooms 表
        print("正在添加缺失的列到 rooms 表...")
        
        # 检查并添加 screen_share_started_at 列
        if not await check_column_exists(cursor, 'rooms', 'screen_share_started_at'):
            try:
                await cursor.execute("""
                    ALTER TABLE rooms 
                    ADD COLUMN screen_share_started_at DATETIME NULL
                """)
                print("✓ 添加 screen_share_started_at 列成功")
            except Exception as e:
                print(f"⚠️ 添加 screen_share_started_at 列失败: {e}")
        else:
            print("✓ screen_share_started_at 列已存在")
        
        # 检查并添加 screen_sharer_id 列
        if not await check_column_exists(cursor, 'rooms', 'screen_sharer_id'):
            try:
                await cursor.execute("""
                    ALTER TABLE rooms 
                    ADD COLUMN screen_sharer_id INT NULL
                """)
                print("✓ 添加 screen_sharer_id 列成功")
            except Exception as e:
                print(f"⚠️ 添加 screen_sharer_id 列失败: {e}")
        else:
            print("✓ screen_sharer_id 列已存在")
        
        # 检查并添加 mediasoup_room_id 列
        if not await check_column_exists(cursor, 'rooms', 'mediasoup_room_id'):
            try:
                await cursor.execute("""
                    ALTER TABLE rooms 
                    ADD COLUMN mediasoup_room_id VARCHAR(100) NULL
                """)
                print("✓ 添加 mediasoup_room_id 列成功")
            except Exception as e:
                print(f"⚠️ 添加 mediasoup_room_id 列失败: {e}")
        else:
            print("✓ mediasoup_room_id 列已存在")
        
        # 检查并添加缺失的列到 room_participants 表
        print("\n正在添加缺失的列到 room_participants 表...")
        
        # 检查并添加 is_screen_sharing 列
        if not await check_column_exists(cursor, 'room_participants', 'is_screen_sharing'):
            try:
                await cursor.execute("""
                    ALTER TABLE room_participants 
                    ADD COLUMN is_screen_sharing BOOLEAN DEFAULT FALSE
                """)
                print("✓ 添加 is_screen_sharing 列成功")
            except Exception as e:
                print(f"⚠️ 添加 is_screen_sharing 列失败: {e}")
        else:
            print("✓ is_screen_sharing 列已存在")
        
        # 检查并添加 screen_producer_id 列
        if not await check_column_exists(cursor, 'room_participants', 'screen_producer_id'):
            try:
                await cursor.execute("""
                    ALTER TABLE room_participants 
                    ADD COLUMN screen_producer_id VARCHAR(100) NULL
                """)
                print("✓ 添加 screen_producer_id 列成功")
            except Exception as e:
                print(f"⚠️ 添加 screen_producer_id 列失败: {e}")
        else:
            print("✓ screen_producer_id 列已存在")
        
        # 检查并添加 peer_id 列
        if not await check_column_exists(cursor, 'room_participants', 'peer_id'):
            try:
                await cursor.execute("""
                    ALTER TABLE room_participants 
                    ADD COLUMN peer_id VARCHAR(100) NULL
                """)
                print("✓ 添加 peer_id 列成功")
            except Exception as e:
                print(f"⚠️ 添加 peer_id 列失败: {e}")
        else:
            print("✓ peer_id 列已存在")
        
        # 检查并添加 has_camera 列
        if not await check_column_exists(cursor, 'room_participants', 'has_camera'):
            try:
                await cursor.execute("""
                    ALTER TABLE room_participants 
                    ADD COLUMN has_camera BOOLEAN DEFAULT FALSE
                """)
                print("✓ 添加 has_camera 列成功")
            except Exception as e:
                print(f"⚠️ 添加 has_camera 列失败: {e}")
        else:
            print("✓ has_camera 列已存在")
        
        # 检查并添加 has_microphone 列
        if not await check_column_exists(cursor, 'room_participants', 'has_microphone'):
            try:
                await cursor.execute("""
                    ALTER TABLE room_participants 
                    ADD COLUMN has_microphone BOOLEAN DEFAULT FALSE
                """)
                print("✓ 添加 has_microphone 列成功")
            except Exception as e:
                print(f"⚠️ 添加 has_microphone 列失败: {e}")
        else:
            print("✓ has_microphone 列已存在")
        
        print("\n所有列添加操作完成!")
        
    except Exception as e:
        print(f"错误: {e}")
    finally:
        if cursor:
            await cursor.close()
        if conn:
            await conn.close()

if __name__ == "__main__":
    asyncio.run(add_missing_columns())
