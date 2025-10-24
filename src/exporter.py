"""
JSON导出器 - 负责生成各种格式的JSON数据文件
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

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


class JSONExporter:
    """JSON导出器类"""
    
    def __init__(self, export_dir: str = "exports"):
        """
        初始化JSON导出器
        
        Args:
            export_dir: 导出目录
        """
        self.export_dir = Path(export_dir)
        self.logger = logging.getLogger(__name__)
        self.db = get_db_instance()
        self.calculator = get_calculator_instance()
        
        # 确保导出目录存在
        self.export_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"JSON导出器初始化完成，导出目录: {self.export_dir}")
    
    def export_nodehub_api(self, servers_data: Dict[str, Any], 
                          filename: str = "nodehub_api.json") -> str:
        """
        导出NodeHub API格式的JSON
        
        Args:
            servers_data: 服务器数据
            filename: 输出文件名
            
        Returns:
            输出文件路径
        """
        try:
            # 格式化为NodeHub API格式
            nodehub_data = self.calculator.format_for_nodehub_api(servers_data)
            
            # 写入文件
            output_path = self.export_dir / filename
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(nodehub_data, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"NodeHub API数据已导出: {output_path}")
            return str(output_path)
            
        except Exception as e:
            self.logger.error(f"导出NodeHub API数据失败: {e}")
            raise
    
    def export_frontend_current(self, filename: str = "frontend_current.json") -> str:
        """
        导出前端当前数据
        
        Args:
            filename: 输出文件名
            
        Returns:
            输出文件路径
        """
        try:
            # 获取最新SA记录
            latest_records = self.db.get_latest_sa_records()
            
            # 格式化数据
            current_data = {
                'timestamp': datetime.now().isoformat(),
                'servers': []
            }
            
            for record in latest_records:
                server_info = {
                    'name': record['server_name'],
                    'sa': record['sa'],
                    'sa_cu': record['sa_cu'],
                    'sa_cm': record['sa_cm'],
                    'sa_ct': record['sa_ct'],
                    'quality_level': self.calculator.get_sa_quality_level(record['sa']),
                    'last_update': record['timestamp']
                }
                current_data['servers'].append(server_info)
            
            # 计算整体统计
            if current_data['servers']:
                avg_sa = sum(s['sa'] for s in current_data['servers']) / len(current_data['servers'])
                high_sa_count = len([s for s in current_data['servers'] if s['sa'] < 50])
                uptime_percentage = (high_sa_count / len(current_data['servers'])) * 100
                
                current_data['summary'] = {
                    'total_servers': len(current_data['servers']),
                    'avg_sa': round(avg_sa, 1),
                    'uptime_percentage': round(uptime_percentage, 1),
                    'healthy_servers': high_sa_count
                }
            else:
                current_data['summary'] = {
                    'total_servers': 0,
                    'avg_sa': 0,
                    'uptime_percentage': 0,
                    'healthy_servers': 0
                }
            
            # 写入文件
            output_path = self.export_dir / filename
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(current_data, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"前端当前数据已导出: {output_path}")
            return str(output_path)
            
        except Exception as e:
            self.logger.error(f"导出前端当前数据失败: {e}")
            raise
    
    def export_frontend_yearly(self, days: int = 365, 
                             filename: str = "frontend_yearly.json") -> str:
        """
        导出前端年度数据
        
        Args:
            days: 天数
            filename: 输出文件名
            
        Returns:
            输出文件路径
        """
        try:
            # 获取年度Global SA数据
            yearly_data = self.db.get_global_sa_daily(days)
            
            # 格式化数据
            formatted_data = {
                'timestamp': datetime.now().isoformat(),
                'period_days': days,
                'data': []
            }
            
            for record in yearly_data:
                day_data = {
                    'date': record['period_start'][:10],  # 只取日期部分
                    'global_sa': record['global_sa'],
                    'server_count': record['server_count'],
                    'quality_level': self.calculator.get_sa_quality_level(record['global_sa'])
                }
                formatted_data['data'].append(day_data)
            
            # 计算统计信息
            if formatted_data['data']:
                sa_values = [d['global_sa'] for d in formatted_data['data']]
                avg_sa = sum(sa_values) / len(sa_values)
                max_sa = max(sa_values)
                min_sa = min(sa_values)
                
                # 检测高SA时段
                high_sa_threshold = 30.0
                high_sa_periods = self.calculator.detect_high_sa_periods(
                    [{'global_sa': sa, 'timestamp': d['date']} 
                     for d, sa in zip(formatted_data['data'], sa_values)],
                    high_sa_threshold
                )
                
                formatted_data['statistics'] = {
                    'avg_sa': round(avg_sa, 1),
                    'max_sa': round(max_sa, 1),
                    'min_sa': round(min_sa, 1),
                    'high_sa_threshold': high_sa_threshold,
                    'high_sa_days': len(high_sa_periods),
                    'total_days': len(formatted_data['data'])
                }
            else:
                formatted_data['statistics'] = {
                    'avg_sa': 0,
                    'max_sa': 0,
                    'min_sa': 0,
                    'high_sa_threshold': 30.0,
                    'high_sa_days': 0,
                    'total_days': 0
                }
            
            # 写入文件
            output_path = self.export_dir / filename
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(formatted_data, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"前端年度数据已导出: {output_path}")
            return str(output_path)
            
        except Exception as e:
            self.logger.error(f"导出前端年度数据失败: {e}")
            raise
    
    def export_frontend_daily(self, hours: int = 24, 
                            filename: str = "frontend_daily.json") -> str:
        """
        导出前端单日数据
        
        Args:
            hours: 小时数
            filename: 输出文件名
            
        Returns:
            输出文件路径
        """
        try:
            # 获取单日Global SA数据
            daily_data = self.db.get_global_sa_hourly(hours)
            
            # 格式化数据
            formatted_data = {
                'timestamp': datetime.now().isoformat(),
                'period_hours': hours,
                'data': []
            }
            
            for record in daily_data:
                hour_data = {
                    'time': record['timestamp'][-8:-3],  # 只取时间部分 HH:MM
                    'global_sa': record['global_sa'],
                    'server_count': record['server_count'],
                    'quality_level': self.calculator.get_sa_quality_level(record['global_sa'])
                }
                formatted_data['data'].append(hour_data)
            
            # 计算统计信息
            if formatted_data['data']:
                sa_values = [d['global_sa'] for d in formatted_data['data']]
                avg_sa = sum(sa_values) / len(sa_values)
                max_sa = max(sa_values)
                min_sa = min(sa_values)
                
                # 检测高SA时段
                high_sa_threshold = 35.0
                high_sa_periods = self.calculator.detect_high_sa_periods(
                    [{'global_sa': sa, 'timestamp': d['time']} 
                     for d, sa in zip(formatted_data['data'], sa_values)],
                    high_sa_threshold
                )
                
                formatted_data['statistics'] = {
                    'avg_sa': round(avg_sa, 1),
                    'max_sa': round(max_sa, 1),
                    'min_sa': round(min_sa, 1),
                    'high_sa_threshold': high_sa_threshold,
                    'high_sa_hours': len(high_sa_periods),
                    'total_hours': len(formatted_data['data'])
                }
            else:
                formatted_data['statistics'] = {
                    'avg_sa': 0,
                    'max_sa': 0,
                    'min_sa': 0,
                    'high_sa_threshold': 35.0,
                    'high_sa_hours': 0,
                    'total_hours': 0
                }
            
            # 写入文件
            output_path = self.export_dir / filename
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(formatted_data, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"前端单日数据已导出: {output_path}")
            return str(output_path)
            
        except Exception as e:
            self.logger.error(f"导出前端单日数据失败: {e}")
            raise
    
    def export_all(self, servers_data: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
        """
        导出所有格式的数据
        
        Args:
            servers_data: 服务器数据，如果为None则从数据库获取
            
        Returns:
            导出文件路径字典
        """
        try:
            exported_files = {}
            
            # 如果没有提供服务器数据，从数据库获取最新记录
            if servers_data is None:
                latest_records = self.db.get_latest_sa_records()
                servers_data = {
                    record['server_name']: {
                        'ping_10010': record['ping_10010'],
                        'ping_189': record['ping_189'],
                        'ping_10086': record['ping_10086'],
                        'weight': record.get('weight', 10000)
                    }
                    for record in latest_records
                }
            
            # 导出各种格式
            exported_files['nodehub_api'] = self.export_nodehub_api(servers_data)
            exported_files['frontend_current'] = self.export_frontend_current()
            exported_files['frontend_yearly'] = self.export_frontend_yearly()
            exported_files['frontend_daily'] = self.export_frontend_daily()
            
            self.logger.info(f"所有数据导出完成，共 {len(exported_files)} 个文件")
            return exported_files
            
        except Exception as e:
            self.logger.error(f"导出所有数据失败: {e}")
            raise
    
    def get_export_status(self) -> Dict[str, Any]:
        """
        获取导出状态
        
        Returns:
            导出状态信息
        """
        try:
            export_files = {
                'nodehub_api': self.export_dir / 'nodehub_api.json',
                'frontend_current': self.export_dir / 'frontend_current.json',
                'frontend_yearly': self.export_dir / 'frontend_yearly.json',
                'frontend_daily': self.export_dir / 'frontend_daily.json'
            }
            
            status = {
                'timestamp': datetime.now().isoformat(),
                'export_dir': str(self.export_dir),
                'files': {}
            }
            
            for name, file_path in export_files.items():
                if file_path.exists():
                    stat = file_path.stat()
                    status['files'][name] = {
                        'exists': True,
                        'size': stat.st_size,
                        'modified': datetime.fromtimestamp(stat.st_mtime).isoformat()
                    }
                else:
                    status['files'][name] = {
                        'exists': False,
                        'size': 0,
                        'modified': None
                    }
            
            return status
            
        except Exception as e:
            self.logger.error(f"获取导出状态失败: {e}")
            return {
                'timestamp': datetime.now().isoformat(),
                'error': str(e)
            }


# 全局JSON导出器实例
def get_json_exporter(export_dir: str = "exports") -> JSONExporter:
    """
    获取JSON导出器实例
    
    Args:
        export_dir: 导出目录
        
    Returns:
        JSONExporter实例
    """
    return JSONExporter(export_dir)