#!/usr/bin/env python3
"""
数据收集脚本 - 每分钟运行的主脚本
"""

import sys
import logging
import argparse
from pathlib import Path
from datetime import datetime

# 添加src目录到Python路径
script_dir = Path(__file__).parent
project_dir = script_dir.parent
src_dir = project_dir / 'src'
sys.path.insert(0, str(src_dir))

try:
    from config_loader import config
    from collector import get_data_collector
    from exporter import get_json_exporter
except ImportError as e:
    print(f"导入模块失败: {e}")
    print("请确保在项目根目录运行此脚本")
    sys.exit(1)


def setup_logging():
    """设置日志"""
    log_level = getattr(logging, config.get('logging.level', 'INFO').upper())
    log_format = config.get('logging.format', 
                           '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    logging.basicConfig(
        level=log_level,
        format=log_format,
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(config.get('LOG_FILE', 'logs/monitor.log'), encoding='utf-8')
        ]
    )


def collect_once():
    """执行一次数据收集"""
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("开始执行数据收集")
        
        # 获取数据收集器
        stats_file = config.get_stats_file_path()
        collector = get_data_collector(stats_file)
        
        # 收集数据
        data = collector.run_once()
        
        if not data:
            logger.warning("没有收集到数据")
            return False
        
        # 导出JSON文件
        exporter = get_json_exporter()
        exported_files = exporter.export_all(data.get('servers', {}))
        
        logger.info(f"数据收集完成，导出文件: {list(exported_files.values())}")
        return True
        
    except Exception as e:
        logger.error(f"数据收集失败: {e}")
        return False


def generate_daily_summary():
    """生成日汇总"""
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("开始生成日汇总")
        
        # 获取数据收集器
        stats_file = config.get_stats_file_path()
        collector = get_data_collector(stats_file)
        
        # 生成昨天的汇总
        from datetime import timedelta
        yesterday = datetime.now() - timedelta(days=1)
        collector.generate_daily_summary(yesterday)
        
        logger.info("日汇总生成完成")
        return True
        
    except Exception as e:
        logger.error(f"生成日汇总失败: {e}")
        return False


def cleanup_old_data():
    """清理旧数据"""
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("开始清理旧数据")
        
        # 获取数据收集器
        stats_file = config.get_stats_file_path()
        collector = get_data_collector(stats_file)
        
        # 清理90天前的数据
        collector.cleanup_old_data(90)
        
        logger.info("旧数据清理完成")
        return True
        
    except Exception as e:
        logger.error(f"清理旧数据失败: {e}")
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='服务器SA监控数据收集脚本')
    parser.add_argument('--mode', choices=['collect', 'summary', 'cleanup', 'all'], 
                       default='collect', help='运行模式')
    parser.add_argument('--config', default='.config.yaml', help='配置文件路径')
    
    args = parser.parse_args()
    
    # 设置日志
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info(f"开始执行，模式: {args.mode}")
    
    success = True
    
    if args.mode in ['collect', 'all']:
        success &= collect_once()
    
    if args.mode in ['summary', 'all']:
        success &= generate_daily_summary()
    
    if args.mode in ['cleanup', 'all']:
        success &= cleanup_old_data()
    
    if success:
        logger.info("所有任务执行成功")
        sys.exit(0)
    else:
        logger.error("部分任务执行失败")
        sys.exit(1)


if __name__ == '__main__':
    main()