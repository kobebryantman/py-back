#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
手动为resumes表添加template_id字段的脚本
"""

import asyncio
import pymysql
from pymysql.cursors import DictCursor

async def main():
    # 数据库连接信息
    host = 'localhost'
    port = 3306
    user = 'root'
    password = '123456'
    database = 'back'
    
    try:
        # 建立数据库连接
        connection = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
            charset='utf8mb4',
            cursorclass=DictCursor
        )
        
        print(f"已连接到数据库: {database}")
        
        try:
            with connection.cursor() as cursor:
                # 检查字段是否已存在
                cursor.execute("DESCRIBE resumes")
                columns = [column['Field'] for column in cursor.fetchall()]
                
                if 'template_id' in columns:
                    print("字段 'template_id' 已存在于 'resumes' 表中")
                    return
                
                # 添加字段
                sql = "ALTER TABLE resumes ADD COLUMN template_id INT NULL, ADD INDEX idx_template_id (template_id)"
                cursor.execute(sql)
                
                # 提交事务
                connection.commit()
                
                print("已成功添加 'template_id' 字段到 'resumes' 表中")
                
                # 验证添加结果
                cursor.execute("DESCRIBE resumes")
                columns = [column['Field'] for column in cursor.fetchall()]
                if 'template_id' in columns:
                    print("验证成功: 'template_id' 字段已添加到表结构中")
                else:
                    print("验证失败: 'template_id' 字段未添加到表结构中")
        finally:
            connection.close()
            print("已关闭数据库连接")
            
    except Exception as e:
        print(f"发生错误: {e}")

if __name__ == '__main__':
    asyncio.run(main())
