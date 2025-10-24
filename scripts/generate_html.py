#!/usr/bin/env python3
"""
HTML生成脚本 - 一次性生成HTML页面和基础数据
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
    from html_generator import get_html_generator
    from exporter import get_json_exporter
    from collector import get_data_collector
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


def generate_html_files():
    """生成HTML文件"""
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("开始生成HTML文件")
        
        # 获取HTML生成器
        static_dir = config.get('export.static_dir', 'static')
        export_dir = config.get('export.export_dir', 'exports')
        generator = get_html_generator(static_dir, export_dir)
        
        # 生成所有HTML文件和静态资源
        generated_files = generator.generate_all()
        
        logger.info(f"HTML文件生成完成，共 {len(generated_files)} 个文件")
        for file_type, file_path in generated_files.items():
            logger.info(f"  {file_type}: {file_path}")
        
        return True
        
    except Exception as e:
        logger.error(f"生成HTML文件失败: {e}")
        return False


def generate_base_data():
    """生成基础数据"""
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("开始生成基础数据")
        
        # 获取数据收集器
        stats_file = config.get_stats_file_path()
        collector = get_data_collector(stats_file)
        
        # 收集当前数据
        data = collector.run_once()
        
        if not data:
            logger.warning("没有收集到数据，使用空数据生成导出文件")
            data = {'servers': {}}
        
        # 导出JSON文件
        exporter = get_json_exporter()
        exported_files = exporter.export_all(data.get('servers', {}))
        
        logger.info(f"基础数据生成完成，导出文件: {list(exported_files.values())}")
        return True
        
    except Exception as e:
        logger.error(f"生成基础数据失败: {e}")
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='服务器SA监控HTML生成脚本')
    parser.add_argument('--mode', choices=['html', 'data', 'all'], 
                       default='all', help='生成模式')
    parser.add_argument('--config', default='.config.yaml', help='配置文件路径')
    
    args = parser.parse_args()
    
    # 设置日志
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info(f"开始执行，模式: {args.mode}")
    
    success = True
    
    if args.mode in ['html', 'all']:
        success &= generate_html_files()
    
    if args.mode in ['data', 'all']:
        success &= generate_base_data()
    
    if success:
        logger.info("所有任务执行成功")
        print("\n✅ HTML页面和基础数据生成完成！")
        print(f"📁 静态文件目录: {Path('static').absolute()}")
        print(f"📁 导出文件目录: {Path('exports').absolute()}")
        print("\n🌐 访问方式:")
        print("   主页: static/index.html")
        print("   当前状态: static/current.html")
        print("   年度趋势: static/yearly.html")
        print("   单日趋势: static/daily.html")
        sys.exit(0)
    else:
        logger.error("部分任务执行失败")
        sys.exit(1)


if __name__ == '__main__':
    main()