"""
配置加载器 - 负责加载和管理配置文件
"""

import os
import yaml
import logging
from pathlib import Path
from dotenv import load_dotenv
from typing import Dict, Any, Optional


class ConfigLoader:
    """配置加载器类"""
    
    def __init__(self, config_file: str = ".config.yaml", env_file: str = ".env"):
        """
        初始化配置加载器
        
        Args:
            config_file: YAML配置文件路径
            env_file: 环境变量文件路径
        """
        self.config_file = Path(config_file)
        self.env_file = Path(env_file)
        self.config = {}
        self.logger = logging.getLogger(__name__)
        
        # 加载配置
        self._load_config()
    
    def _load_config(self) -> None:
        """加载所有配置"""
        # 加载环境变量
        self._load_env()
        
        # 加载YAML配置
        self._load_yaml_config()
        
        # 设置日志
        self._setup_logging()
    
    def _load_env(self) -> None:
        """加载环境变量"""
        if self.env_file.exists():
            load_dotenv(self.env_file)
            self.logger.info(f"已加载环境变量文件: {self.env_file}")
        else:
            self.logger.warning(f"环境变量文件不存在: {self.env_file}")
    
    def _load_yaml_config(self) -> None:
        """加载YAML配置文件"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self.config = yaml.safe_load(f) or {}
                self.logger.info(f"已加载配置文件: {self.config_file}")
            except Exception as e:
                self.logger.error(f"加载配置文件失败: {e}")
                self.config = {}
        else:
            self.logger.warning(f"配置文件不存在: {self.config_file}")
            self.config = {}
    
    def _setup_logging(self) -> None:
        """设置日志配置"""
        log_level = os.getenv('LOG_LEVEL', self.config.get('logging', {}).get('level', 'INFO'))
        log_format = self.config.get('logging', {}).get('format', 
                                                         '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        
        logging.basicConfig(
            level=getattr(logging, log_level.upper()),
            format=log_format,
            handlers=[
                logging.StreamHandler(),
                logging.FileHandler(os.getenv('LOG_FILE', 'logs/monitor.log'), encoding='utf-8')
            ]
        )
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值，支持点号分隔的嵌套键
        
        Args:
            key: 配置键，支持 'app.name' 格式
            default: 默认值
            
        Returns:
            配置值
        """
        keys = key.split('.')
        value = self.config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            # 尝试从环境变量获取
            env_key = key.upper().replace('.', '_')
            return os.getenv(env_key, default)
    
    def get_database_path(self) -> str:
        """获取数据库路径"""
        return os.getenv('DATABASE_PATH', self.get('data_source.database_path', 'data/sa_monitor.db'))
    
    def get_stats_file_path(self) -> str:
        """获取stats.json文件路径"""
        return os.getenv('STATS_FILE_PATH', self.get('data_source.stats_file_path', 'stats.json'))
    
    def get_export_paths(self) -> Dict[str, str]:
        """获取导出文件路径配置"""
        return {
            'nodehub_api': os.getenv('NODEHUB_API_PATH', 'exports/nodehub_api.json'),
            'frontend_current': os.getenv('FRONTEND_CURRENT_PATH', 'exports/frontend_current.json'),
            'frontend_yearly': os.getenv('FRONTEND_YEARLY_PATH', 'exports/frontend_yearly.json'),
            'frontend_daily': os.getenv('FRONTEND_DAILY_PATH', 'exports/frontend_daily.json')
        }
    
    def get_isp_mapping(self) -> Dict[str, str]:
        """获取运营商映射配置"""
        return self.get('sa_calculation.isp_mapping', {
            '联通': 'ping_10010',
            '电信': 'ping_189',
            '移动': 'ping_10086'
        })
    
    def get_nodehub_mapping(self) -> Dict[str, str]:
        """获取NodeHub API字段映射"""
        return {
            'ping_10010': 'sa_cu',  # 联通
            'ping_189': 'sa_ct',    # 电信
            'ping_10086': 'sa_cm'   # 移动
        }
    
    def get_isp_names(self) -> Dict[str, str]:
        """获取运营商名称映射"""
        return {
            'sa_cu': '联通',
            'sa_ct': '电信',
            'sa_cm': '移动'
        }
    
    def get_check_interval(self) -> int:
        """获取检查间隔（秒）"""
        return self.get('data_source.check_interval_seconds', 60)
    
    def get_thresholds(self) -> Dict[str, int]:
        """获取SA计算阈值"""
        return self.get('sa_calculation.thresholds', {
            'excellent': 10,
            'good': 30,
            'poor': 70
        })


# 全局配置实例
config = ConfigLoader()