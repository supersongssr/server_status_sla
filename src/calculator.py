"""
SA计算器 - 负责计算服务器可用性指标
"""

import logging
from typing import Dict, Any, List, Optional

# 配置将在运行时加载
config = None


class SACalculator:
    """SA计算器类"""
    
    def __init__(self):
        """初始化SA计算器"""
        self.logger = logging.getLogger(__name__)
        self.thresholds = {
            'excellent': 10,
            'good': 30,
            'poor': 70
        }
        self.nodehub_mapping = {
            'ping_10010': 'sa_cu',  # 联通
            'ping_189': 'sa_ct',    # 电信
            'ping_10086': 'sa_cm'   # 移动
        }
    
    def calculate_sa_from_ping(self, ping_value: int) -> float:
        """
        将ping值转换为SA评分 (0-100) - 基于ping loss计算
        
        Args:
            ping_value: ping值
            
        Returns:
            SA评分 (0-100)
        """
        if ping_value == 0:
            return 0.0  # 完美连接，无丢包
        elif ping_value >= 100:
            return 100.0  # 完全阻断
        else:
            return min(float(ping_value), 100.0)  # 直接使用ping值作为SA指标
    
    def calculate_server_sa(self, server_data: Dict[str, Any]) -> Dict[str, float]:
        """
        计算单个服务器的综合SA值
        
        Args:
            server_data: 服务器数据，包含ping值等信息
            
        Returns:
            包含各运营商SA和综合SA的字典
        """
        # 获取各运营商ping值
        ping_cu = server_data.get('ping_10010', 0)  # 联通
        ping_ct = server_data.get('ping_189', 0)    # 电信  
        ping_cm = server_data.get('ping_10086', 0)  # 移动
        
        # 计算各运营商SA
        sa_cu = self.calculate_sa_from_ping(ping_cu)
        sa_ct = self.calculate_sa_from_ping(ping_ct)
        sa_cm = self.calculate_sa_from_ping(ping_cm)
        
        # 计算综合SA (累积平均值)
        valid_sa = [sa for sa in [sa_cu, sa_ct, sa_cm] if sa > 0]
        if valid_sa:
            sa = sum(valid_sa) / len(valid_sa)
        else:
            sa = 0.0
        
        return {
            'sa': round(sa, 1),
            'sa_cu': round(sa_cu, 1),
            'sa_ct': round(sa_ct, 1),
            'sa_cm': round(sa_cm, 1),
            'ping_10010': ping_cu,
            'ping_189': ping_ct,
            'ping_10086': ping_cm
        }
    
    def calculate_global_sa(self, servers_data: Dict[str, Dict[str, Any]]) -> float:
        """
        计算所有节点的global_sa
        
        Args:
            servers_data: 所有服务器数据
            
        Returns:
            Global SA值
        """
        total_weight = 0.0
        weighted_sa = 0.0
        
        for server_name, server_data in servers_data.items():
            weight = server_data.get('weight', 10000) / 10000.0  # 标准化权重
            sa = self.calculate_server_sa(server_data)['sa']
            
            total_weight += weight
            weighted_sa += sa * weight
        
        return round(weighted_sa / total_weight if total_weight > 0 else 0.0, 1)
    
    def get_sa_quality_level(self, sa: float) -> str:
        """
        根据SA值获取质量等级
        
        Args:
            sa: SA值
            
        Returns:
            质量等级字符串
        """
        if sa <= self.thresholds['excellent']:
            return "优秀"
        elif sa <= self.thresholds['good']:
            return "良好"
        elif sa <= self.thresholds['poor']:
            return "一般"
        else:
            return "差"
    
    def calculate_server_stats(self, server_name: str, history_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        计算服务器统计信息
        
        Args:
            server_name: 服务器名称
            history_data: 历史数据列表
            
        Returns:
            统计信息字典
        """
        if not history_data:
            return {
                'server_name': server_name,
                'current_sa': 0.0,
                'avg_sa': 0.0,
                'max_sa': 0.0,
                'min_sa': 0.0,
                'quality_level': "无数据",
                'uptime_percentage': 0.0
            }
        
        sa_values = [record['sa'] for record in history_data if record.get('sa', 0) > 0]
        
        if not sa_values:
            return {
                'server_name': server_name,
                'current_sa': 0.0,
                'avg_sa': 0.0,
                'max_sa': 0.0,
                'min_sa': 0.0,
                'quality_level': "无数据",
                'uptime_percentage': 0.0
            }
        
        current_sa = history_data[-1]['sa']
        avg_sa = sum(sa_values) / len(sa_values)
        max_sa = max(sa_values)
        min_sa = min(sa_values)
        
        # 计算可用性百分比 (SA < 50 认为可用)
        uptime_count = len([sa for sa in sa_values if sa < 50])
        uptime_percentage = (uptime_count / len(sa_values)) * 100 if sa_values else 0
        
        return {
            'server_name': server_name,
            'current_sa': round(current_sa, 1),
            'avg_sa': round(avg_sa, 1),
            'max_sa': round(max_sa, 1),
            'min_sa': round(min_sa, 1),
            'quality_level': self.get_sa_quality_level(current_sa),
            'uptime_percentage': round(uptime_percentage, 1)
        }
    
    def detect_high_sa_periods(self, sa_data: List[Dict[str, Any]], 
                             threshold: float = 30.0) -> List[Dict[str, Any]]:
        """
        检测高SA时段
        
        Args:
            sa_data: SA数据列表，包含timestamp和global_sa
            threshold: 高SA阈值
            
        Returns:
            高SA时段列表
        """
        high_sa_periods = []
        
        for record in sa_data:
            if record.get('global_sa', 0) >= threshold:
                high_sa_periods.append({
                    'timestamp': record.get('timestamp'),
                    'global_sa': record.get('global_sa'),
                    'level': self.get_sa_quality_level(record.get('global_sa', 0))
                })
        
        return high_sa_periods
    
    def format_for_nodehub_api(self, servers_data: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """
        格式化数据为NodeHub API格式
        
        Args:
            servers_data: 服务器数据
            
        Returns:
            NodeHub API格式的数据
        """
        from datetime import datetime
        
        formatted_servers = {}
        
        for server_name, server_data in servers_data.items():
            sa_info = self.calculate_server_sa(server_data)
            
            formatted_server = {
                'sa': sa_info['sa'],
                'sa_cu': sa_info['sa_cu'],
                'sa_cm': sa_info['sa_cm'],
                'sa_ct': sa_info['sa_ct']
            }
            
            formatted_servers[server_name] = formatted_server
        
        return {
            'timestamp': datetime.now().isoformat() + 'Z',
            'servers': formatted_servers
        }


# 全局SA计算器实例
sa_calculator = SACalculator()