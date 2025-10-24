"""
数据库模型 - 定义SQLite数据库表结构
"""

import sqlite3
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from contextlib import contextmanager

# 配置将在运行时加载
config = None


class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self, db_path: Optional[str] = None):
        """
        初始化数据库管理器
        
        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path or "data/sa_monitor.db"
        self.logger = logging.getLogger(__name__)
        
        # 确保数据库目录存在
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # 初始化数据库
        self._init_database()
    
    @contextmanager
    def get_connection(self):
        """获取数据库连接的上下文管理器"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # 使结果可以通过列名访问
        try:
            yield conn
        except Exception as e:
            conn.rollback()
            self.logger.error(f"数据库操作失败: {e}")
            raise
        finally:
            conn.close()
    
    def _init_database(self) -> None:
        """初始化数据库表结构"""
        with self.get_connection() as conn:
            # 服务器表
            conn.execute('''
                CREATE TABLE IF NOT EXISTS servers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT 1
                )
            ''')
            
            # SA记录表
            conn.execute('''
                CREATE TABLE IF NOT EXISTS sa_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    server_name TEXT NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    sa REAL DEFAULT 0,
                    sa_cu REAL DEFAULT 0,
                    sa_cm REAL DEFAULT 0,
                    sa_ct REAL DEFAULT 0,
                    ping_10010 INTEGER DEFAULT 0,
                    ping_189 INTEGER DEFAULT 0,
                    ping_10086 INTEGER DEFAULT 0,
                    weight INTEGER DEFAULT 10000,
                    FOREIGN KEY (server_name) REFERENCES servers (name)
                )
            ''')
            
            # Global SA记录表
            conn.execute('''
                CREATE TABLE IF NOT EXISTS global_sa_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    global_sa REAL DEFAULT 0,
                    record_type TEXT NOT NULL,  -- 'hourly' or 'daily'
                    period_start TIMESTAMP NOT NULL,
                    period_end TIMESTAMP NOT NULL,
                    server_count INTEGER DEFAULT 0
                )
            ''')
            
            # 创建索引
            conn.execute('CREATE INDEX IF NOT EXISTS idx_sa_records_server_timestamp ON sa_records(server_name, timestamp)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_sa_records_timestamp ON sa_records(timestamp)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_global_sa_records_type_timestamp ON global_sa_records(record_type, timestamp)')
            
            conn.commit()
            self.logger.info("数据库初始化完成")
    
    def add_or_update_server(self, name: str) -> Optional[int]:
        """
        添加或更新服务器记录
        
        Args:
            name: 服务器名称
            
        Returns:
            服务器ID
        """
        with self.get_connection() as conn:
            # 尝试更新现有服务器
            cursor = conn.execute('''
                UPDATE servers 
                SET updated_at = CURRENT_TIMESTAMP, is_active = 1 
                WHERE name = ?
            ''', (name,))
            
            if cursor.rowcount == 0:
                # 插入新服务器
                cursor = conn.execute('''
                    INSERT INTO servers (name) VALUES (?)
                ''', (name,))
                server_id = cursor.lastrowid
            else:
                # 获取现有服务器ID
                cursor = conn.execute('SELECT id FROM servers WHERE name = ?', (name,))
                row = cursor.fetchone()
                server_id = row['id'] if row else None
            
            conn.commit()
            return server_id
    
    def deactivate_server(self, name: str) -> None:
        """
        停用服务器记录
        
        Args:
            name: 服务器名称
        """
        with self.get_connection() as conn:
            conn.execute('''
                UPDATE servers 
                SET is_active = 0, updated_at = CURRENT_TIMESTAMP 
                WHERE name = ?
            ''', (name,))
            conn.commit()
            self.logger.info(f"已停用服务器: {name}")
    
    def insert_sa_record(self, server_name: str, sa_data: Dict[str, Any]) -> None:
        """
        插入SA记录
        
        Args:
            server_name: 服务器名称
            sa_data: SA数据字典
        """
        with self.get_connection() as conn:
            conn.execute('''
                INSERT INTO sa_records (
                    server_name, sa, sa_cu, sa_cm, sa_ct,
                    ping_10010, ping_189, ping_10086, weight
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                server_name,
                sa_data.get('sa', 0),
                sa_data.get('sa_cu', 0),
                sa_data.get('sa_cm', 0),
                sa_data.get('sa_ct', 0),
                sa_data.get('ping_10010', 0),
                sa_data.get('ping_189', 0),
                sa_data.get('ping_10086', 0),
                sa_data.get('weight', 10000)
            ))
            conn.commit()
    
    def insert_global_sa_record(self, global_sa: float, record_type: str, 
                              period_start: datetime, period_end: datetime, 
                              server_count: int) -> None:
        """
        插入Global SA记录
        
        Args:
            global_sa: Global SA值
            record_type: 记录类型 ('hourly' 或 'daily')
            period_start: 周期开始时间
            period_end: 周期结束时间
            server_count: 服务器数量
        """
        with self.get_connection() as conn:
            conn.execute('''
                INSERT INTO global_sa_records (
                    global_sa, record_type, period_start, period_end, server_count
                ) VALUES (?, ?, ?, ?, ?)
            ''', (global_sa, record_type, period_start, period_end, server_count))
            conn.commit()
    
    def get_active_servers(self) -> List[str]:
        """获取所有活跃服务器名称"""
        with self.get_connection() as conn:
            cursor = conn.execute('SELECT name FROM servers WHERE is_active = 1')
            return [row['name'] for row in cursor.fetchall()]
    
    def get_latest_sa_records(self) -> List[Dict[str, Any]]:
        """获取所有服务器的最新SA记录"""
        with self.get_connection() as conn:
            cursor = conn.execute('''
                SELECT sr.*, s.is_active
                FROM sa_records sr
                INNER JOIN servers s ON sr.server_name = s.name
                WHERE sr.timestamp = (
                    SELECT MAX(timestamp) 
                    FROM sa_records sr2 
                    WHERE sr2.server_name = sr.server_name
                )
                AND s.is_active = 1
                ORDER BY sr.server_name
            ''')
            return [dict(row) for row in cursor.fetchall()]
    
    def get_global_sa_daily(self, days: int = 365) -> List[Dict[str, Any]]:
        """
        获取指定天数的Global SA日记录
        
        Args:
            days: 天数
            
        Returns:
            Global SA日记录列表
        """
        with self.get_connection() as conn:
            cursor = conn.execute('''
                SELECT * FROM global_sa_records 
                WHERE record_type = 'daily' 
                AND timestamp >= date('now', '-{} days')
                ORDER BY timestamp ASC
            '''.format(days))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_global_sa_hourly(self, hours: int = 24) -> List[Dict[str, Any]]:
        """
        获取指定小时数的Global SA小时记录
        
        Args:
            hours: 小时数
            
        Returns:
            Global SA小时记录列表
        """
        with self.get_connection() as conn:
            cursor = conn.execute('''
                SELECT * FROM global_sa_records 
                WHERE record_type = 'hourly' 
                AND timestamp >= datetime('now', '-{} hours')
                ORDER BY timestamp ASC
            '''.format(hours))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_server_sa_history(self, server_name: str, hours: int = 24) -> List[Dict[str, Any]]:
        """
        获取指定服务器的SA历史记录
        
        Args:
            server_name: 服务器名称
            hours: 小时数
            
        Returns:
            SA历史记录列表
        """
        with self.get_connection() as conn:
            cursor = conn.execute('''
                SELECT * FROM sa_records 
                WHERE server_name = ? 
                AND timestamp >= datetime('now', '-{} hours')
                ORDER BY timestamp ASC
            '''.format(hours), (server_name,))
            return [dict(row) for row in cursor.fetchall()]
    
    def cleanup_old_records(self, days: int = 90) -> None:
        """
        清理旧记录
        
        Args:
            days: 保留天数
        """
        with self.get_connection() as conn:
            # 清理旧的SA记录
            cursor = conn.execute('''
                DELETE FROM sa_records 
                WHERE timestamp < date('now', '-{} days')
            '''.format(days))
            sa_deleted = cursor.rowcount
            
            # 清理旧的Global SA记录
            cursor = conn.execute('''
                DELETE FROM global_sa_records 
                WHERE timestamp < date('now', '-{} days')
            '''.format(days))
            global_deleted = cursor.rowcount
            
            conn.commit()
            self.logger.info(f"清理完成: SA记录 {sa_deleted} 条, Global SA记录 {global_deleted} 条")


# 全局数据库实例
def get_db():
    """获取数据库实例"""
    return DatabaseManager()