"""
stats.json监控器 - 负责监控stats.json文件变化并解析数据
"""

import json
import logging
import time
from pathlib import Path
from typing import Dict, Any, List, Optional, Set
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# 配置将在运行时加载
config = None


class StatsFileHandler(FileSystemEventHandler):
    """stats.json文件变化处理器"""
    
    def __init__(self, callback):
        """
        初始化文件处理器
        
        Args:
            callback: 文件变化时的回调函数
        """
        self.callback = callback
        self.logger = logging.getLogger(__name__)
        self.last_modified = 0
    
    def on_modified(self, event):
        """文件修改事件处理"""
        if event.is_directory:
            return
        
        file_path = Path(event.src_path)
        if file_path.name == "stats.json":
            # 防止重复触发
            current_time = time.time()
            if current_time - self.last_modified < 1:
                return
            
            self.last_modified = current_time
            self.logger.info(f"检测到stats.json文件变化: {file_path}")
            
            try:
                # 等待文件写入完成
                time.sleep(0.1)
                self.callback(file_path)
            except Exception as e:
                self.logger.error(f"处理文件变化失败: {e}")


class StatsMonitor:
    """stats.json监控器"""
    
    def __init__(self, stats_file_path: Optional[str] = None):
        """
        初始化监控器
        
        Args:
            stats_file_path: stats.json文件路径
        """
        self.stats_file_path = Path(stats_file_path or "stats.json")
        self.logger = logging.getLogger(__name__)
        self.observer = None
        self.current_servers = set()
        self.callback = None
        
        # 初始加载数据
        self._load_initial_data()
    
    def _load_initial_data(self) -> None:
        """加载初始数据"""
        if self.stats_file_path.exists():
            try:
                data = self._parse_stats_file()
                self.current_servers = set(data.get('servers', {}).keys())
                self.logger.info(f"初始加载 {len(self.current_servers)} 个服务器")
            except Exception as e:
                self.logger.error(f"加载初始数据失败: {e}")
                self.current_servers = set()
        else:
            self.logger.warning(f"stats.json文件不存在: {self.stats_file_path}")
            self.current_servers = set()
    
    def _parse_stats_file(self) -> Dict[str, Any]:
        """
        解析stats.json文件
        
        Returns:
            解析后的数据字典
        """
        try:
            with open(self.stats_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 验证数据格式
            if not isinstance(data, dict):
                raise ValueError("stats.json根节点必须是字典")
            
            if 'servers' not in data:
                raise ValueError("stats.json必须包含'servers'字段")
            
            if not isinstance(data['servers'], dict):
                raise ValueError("'servers'字段必须是字典")
            
            return data
            
        except json.JSONDecodeError as e:
            self.logger.error(f"JSON解析失败: {e}")
            return {}
        except Exception as e:
            self.logger.error(f"解析stats.json失败: {e}")
            return {}
    
    def get_servers_data(self) -> Dict[str, Any]:
        """
        获取当前服务器数据
        
        Returns:
            服务器数据字典
        """
        data = self._parse_stats_file()
        return data.get('servers', {})
    
    def get_server_list(self) -> List[str]:
        """
        获取当前服务器列表
        
        Returns:
            服务器名称列表
        """
        return list(self.get_servers_data().keys())
    
    def detect_server_changes(self) -> Dict[str, List[str]]:
        """
        检测服务器变化
        
        Returns:
            包含新增和删除服务器的字典
        """
        current_servers = set(self.get_server_list())
        
        added = current_servers - self.current_servers
        removed = self.current_servers - current_servers
        
        # 更新当前服务器列表
        self.current_servers = current_servers
        
        return {
            'added': list(added),
            'removed': list(removed)
        }
    
    def start_monitoring(self, callback=None) -> None:
        """
        开始监控文件变化
        
        Args:
            callback: 文件变化回调函数
        """
        if self.observer and self.observer.is_alive():
            self.logger.warning("监控已在运行中")
            return
        
        self.callback = callback
        
        if not self.stats_file_path.exists():
            self.logger.error(f"stats.json文件不存在，无法开始监控: {self.stats_file_path}")
            return
        
        # 创建观察者
        self.observer = Observer()
        event_handler = StatsFileHandler(self._on_file_changed)
        
        # 监控文件所在目录
        self.observer.schedule(event_handler, str(self.stats_file_path.parent), recursive=False)
        
        try:
            self.observer.start()
            self.logger.info(f"开始监控stats.json文件: {self.stats_file_path}")
        except Exception as e:
            self.logger.error(f"启动监控失败: {e}")
    
    def stop_monitoring(self) -> None:
        """停止监控"""
        if self.observer and self.observer.is_alive():
            self.observer.stop()
            self.observer.join()
            self.logger.info("已停止监控stats.json文件")
    
    def _on_file_changed(self, file_path: Path) -> None:
        """
        文件变化回调
        
        Args:
            file_path: 变化的文件路径
        """
        try:
            # 检测服务器变化
            changes = self.detect_server_changes()
            
            if changes['added']:
                self.logger.info(f"新增服务器: {changes['added']}")
            
            if changes['removed']:
                self.logger.info(f"删除服务器: {changes['removed']}")
            
            # 调用外部回调
            if self.callback:
                self.callback(changes)
                
        except Exception as e:
            self.logger.error(f"处理文件变化失败: {e}")
    
    def validate_server_data(self, server_data: Dict[str, Any]) -> bool:
        """
        验证服务器数据格式
        
        Args:
            server_data: 服务器数据
            
        Returns:
            是否有效
        """
        required_fields = ['ping_10010', 'ping_189', 'ping_10086']
        
        if not isinstance(server_data, dict):
            return False
        
        # 检查ping字段是否为数字
        for field in required_fields:
            if field in server_data:
                try:
                    float(server_data[field])
                except (ValueError, TypeError):
                    return False
        
        return True
    
    def get_valid_servers_data(self) -> Dict[str, Any]:
        """
        获取有效的服务器数据
        
        Returns:
            有效的服务器数据字典
        """
        all_servers = self.get_servers_data()
        valid_servers = {}
        
        for server_name, server_data in all_servers.items():
            if self.validate_server_data(server_data):
                valid_servers[server_name] = server_data
            else:
                self.logger.warning(f"服务器 {server_name} 数据格式无效，已跳过")
        
        return valid_servers
    
    def __enter__(self):
        """上下文管理器入口"""
        self.start_monitoring()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.stop_monitoring()


# 全局监控器实例
def get_stats_monitor(stats_file_path: Optional[str] = None) -> StatsMonitor:
    """
    获取stats监控器实例
    
    Args:
        stats_file_path: stats.json文件路径
        
    Returns:
        StatsMonitor实例
    """
    return StatsMonitor(stats_file_path)