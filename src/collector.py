"""
数据收集器 - 整合监控和计算功能，负责数据收集和持久化
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

# 延迟导入，避免循环依赖
def get_db_instance():
    try:
        from .models import get_db as _get_db
    except ImportError:
        from models import get_db as _get_db
    return _get_db()

def get_calculator_instance():
    try:
        from .calculator import SACalculator
    except ImportError:
        from calculator import SACalculator
    return SACalculator()

def get_stats_monitor_instance(stats_file_path=None):
    try:
        from .monitor import get_stats_monitor as _get_stats_monitor
    except ImportError:
        from monitor import get_stats_monitor as _get_stats_monitor
    return _get_stats_monitor(stats_file_path)


class DataCollector:
    """数据收集器类"""
    
    def __init__(self, stats_file_path: Optional[str] = None):
        """
        初始化数据收集器
        
        Args:
            stats_file_path: stats.json文件路径
        """
        self.logger = logging.getLogger(__name__)
        self.db = get_db_instance()
        self.calculator = get_calculator_instance()
        self.monitor = get_stats_monitor_instance(stats_file_path)
        
        self.logger.info("数据收集器初始化完成")
    
    def collect_current_data(self) -> Dict[str, Any]:
        """
        收集当前数据
        
        Returns:
            当前数据字典
        """
        try:
            # 获取有效的服务器数据
            servers_data = self.monitor.get_valid_servers_data()
            
            if not servers_data:
                self.logger.warning("没有有效的服务器数据")
                return {}
            
            # 计算每个服务器的SA
            server_sa_data = {}
            for server_name, server_data in servers_data.items():
                sa_info = self.calculator.calculate_server_sa(server_data)
                server_sa_data[server_name] = sa_info
                
                # 保存到数据库
                self.db.insert_sa_record(server_name, sa_info)
                
                # 更新服务器记录
                self.db.add_or_update_server(server_name)
            
            # 计算Global SA
            global_sa = self.calculator.calculate_global_sa(servers_data)
            
            # 保存Global SA记录（小时级别）
            now = datetime.now()
            period_start = now.replace(minute=0, second=0, microsecond=0)
            period_end = period_start + timedelta(hours=1)
            
            self.db.insert_global_sa_record(
                global_sa=global_sa,
                record_type='hourly',
                period_start=period_start,
                period_end=period_end,
                server_count=len(servers_data)
            )
            
            result = {
                'timestamp': now.isoformat(),
                'servers': server_sa_data,
                'global_sa': global_sa,
                'server_count': len(servers_data)
            }
            
            self.logger.info(f"收集完成: {len(servers_data)} 个服务器, Global SA: {global_sa}")
            return result
            
        except Exception as e:
            self.logger.error(f"收集数据失败: {e}")
            return {}
    
    def handle_server_changes(self, changes: Dict[str, list]) -> None:
        """
        处理服务器变化
        
        Args:
            changes: 服务器变化字典
        """
        try:
            # 处理新增的服务器
            for server_name in changes.get('added', []):
                self.db.add_or_update_server(server_name)
                self.logger.info(f"新增服务器: {server_name}")
            
            # 处理删除的服务器
            for server_name in changes.get('removed', []):
                self.db.deactivate_server(server_name)
                self.logger.info(f"停用服务器: {server_name}")
                
        except Exception as e:
            self.logger.error(f"处理服务器变化失败: {e}")
    
    def generate_daily_summary(self, target_date: Optional[datetime] = None) -> None:
        """
        生成日汇总数据
        
        Args:
            target_date: 目标日期，默认为昨天
        """
        if target_date is None:
            target_date = datetime.now() - timedelta(days=1)
        
        try:
            # 获取当天的所有小时记录
            start_time = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_time = start_time + timedelta(days=1)
            
            with self.db.get_connection() as conn:
                cursor = conn.execute('''
                    SELECT AVG(global_sa) as avg_global_sa, 
                           COUNT(*) as record_count,
                           MIN(server_count) as min_servers,
                           MAX(server_count) as max_servers
                    FROM global_sa_records 
                    WHERE record_type = 'hourly' 
                    AND timestamp >= ? 
                    AND timestamp < ?
                ''', (start_time, end_time))
                
                summary = cursor.fetchone()
            
            if summary and summary['record_count'] > 0:
                avg_global_sa = round(summary['avg_global_sa'], 1)
                
                # 插入日汇总记录
                self.db.insert_global_sa_record(
                    global_sa=avg_global_sa,
                    record_type='daily',
                    period_start=start_time,
                    period_end=end_time,
                    server_count=summary['max_servers']
                )
                
                self.logger.info(f"生成日汇总: {target_date.date()}, 平均Global SA: {avg_global_sa}")
            else:
                self.logger.warning(f"没有找到 {target_date.date()} 的数据")
                
        except Exception as e:
            self.logger.error(f"生成日汇总失败: {e}")
    
    def cleanup_old_data(self, days: int = 90) -> None:
        """
        清理旧数据
        
        Args:
            days: 保留天数
        """
        try:
            self.db.cleanup_old_records(days)
            self.logger.info(f"清理 {days} 天前的旧数据完成")
        except Exception as e:
            self.logger.error(f"清理旧数据失败: {e}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """
        获取系统状态
        
        Returns:
            系统状态字典
        """
        try:
            # 获取活跃服务器数量
            active_servers = self.db.get_active_servers()
            
            # 获取最新SA记录
            latest_records = self.db.get_latest_sa_records()
            
            # 计算整体状态
            if latest_records:
                avg_sa = sum(record['sa'] for record in latest_records) / len(latest_records)
                high_sa_count = len([r for r in latest_records if r['sa'] >= 50])
                uptime_percentage = (high_sa_count / len(latest_records)) * 100
            else:
                avg_sa = 0
                uptime_percentage = 0
            
            return {
                'timestamp': datetime.now().isoformat(),
                'active_servers': len(active_servers),
                'server_names': active_servers,
                'avg_sa': round(avg_sa, 1),
                'uptime_percentage': round(uptime_percentage, 1),
                'latest_records_count': len(latest_records),
                'status': 'healthy' if uptime_percentage >= 80 else 'warning'
            }
            
        except Exception as e:
            self.logger.error(f"获取系统状态失败: {e}")
            return {
                'timestamp': datetime.now().isoformat(),
                'status': 'error',
                'error': str(e)
            }
    
    def start_continuous_collection(self, interval: int = 60) -> None:
        """
        开始持续收集数据
        
        Args:
            interval: 收集间隔（秒）
        """
        self.logger.info(f"开始持续收集数据，间隔: {interval} 秒")
        
        # 设置文件变化回调
        self.monitor.callback = self.handle_server_changes
        
        # 开始监控文件
        self.monitor.start_monitoring()
        
        try:
            while True:
                # 收集当前数据
                self.collect_current_data()
                
                # 等待下次收集
                time.sleep(interval)
                
        except KeyboardInterrupt:
            self.logger.info("收到停止信号，正在停止收集...")
        except Exception as e:
            self.logger.error(f"持续收集过程中出错: {e}")
        finally:
            self.monitor.stop_monitoring()
    
    def run_once(self) -> Dict[str, Any]:
        """
        运行一次数据收集
        
        Returns:
            收集的数据
        """
        self.logger.info("执行单次数据收集")
        return self.collect_current_data()
    
    def __enter__(self):
        """上下文管理器入口"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.monitor.stop_monitoring()


# 全局数据收集器实例
def get_data_collector(stats_file_path: Optional[str] = None) -> DataCollector:
    """
    获取数据收集器实例
    
    Args:
        stats_file_path: stats.json文件路径
        
    Returns:
        DataCollector实例
    """
    return DataCollector(stats_file_path)