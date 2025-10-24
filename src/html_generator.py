"""
HTML生成器 - 生成静态HTML页面和基础数据
"""

import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

# 延迟导入，避免循环依赖
def get_json_exporter():
    try:
        from .exporter import get_json_exporter as _get_json_exporter
    except ImportError:
        from exporter import get_json_exporter as _get_json_exporter
    return _get_json_exporter()


class HTMLGenerator:
    """HTML生成器类"""
    
    def __init__(self, static_dir: str = "static", export_dir: str = "exports"):
        """
        初始化HTML生成器
        
        Args:
            static_dir: 静态文件目录
            export_dir: 导出目录
        """
        self.static_dir = Path(static_dir)
        self.export_dir = Path(export_dir)
        self.logger = logging.getLogger(__name__)
        
        # 确保目录存在
        self.static_dir.mkdir(parents=True, exist_ok=True)
        self.export_dir.mkdir(parents=True, exist_ok=True)
        (self.static_dir / 'css').mkdir(exist_ok=True)
        (self.static_dir / 'js').mkdir(exist_ok=True)
        
        self.logger.info(f"HTML生成器初始化完成，静态目录: {self.static_dir}")
    
    def generate_css(self) -> str:
        """生成CSS样式文件"""
        css_content = """
/* 服务器SA监控系统样式 */
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    line-height: 1.6;
    color: #333;
    background-color: #f5f5f5;
}

.container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 20px;
}

.header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 2rem 0;
    text-align: center;
    margin-bottom: 2rem;
    border-radius: 10px;
}

.header h1 {
    font-size: 2.5rem;
    margin-bottom: 0.5rem;
}

.header p {
    font-size: 1.1rem;
    opacity: 0.9;
}

.card {
    background: white;
    border-radius: 10px;
    padding: 2rem;
    margin-bottom: 2rem;
    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    transition: transform 0.2s ease;
}

.card:hover {
    transform: translateY(-2px);
}

.card h2 {
    color: #333;
    margin-bottom: 1rem;
    font-size: 1.5rem;
}

.status-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
    gap: 1.5rem;
    margin-bottom: 2rem;
}

.status-item {
    background: white;
    padding: 1.5rem;
    border-radius: 8px;
    text-align: center;
    box-shadow: 0 2px 5px rgba(0,0,0,0.1);
}

.status-value {
    font-size: 2rem;
    font-weight: bold;
    color: #667eea;
    margin-bottom: 0.5rem;
}

.status-label {
    color: #666;
    font-size: 0.9rem;
}

.server-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 1.5rem;
}

.server-card {
    background: white;
    border-radius: 8px;
    padding: 1.5rem;
    box-shadow: 0 2px 5px rgba(0,0,0,0.1);
    border-left: 4px solid #667eea;
}

.server-name {
    font-size: 1.2rem;
    font-weight: bold;
    margin-bottom: 1rem;
    color: #333;
}

.sa-metrics {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 1rem;
    margin-bottom: 1rem;
}

.sa-metric {
    text-align: center;
}

.sa-value {
    font-size: 1.5rem;
    font-weight: bold;
    margin-bottom: 0.25rem;
}

.sa-label {
    font-size: 0.8rem;
    color: #666;
}

.quality-excellent { color: #28a745; }
.quality-good { color: #ffc107; }
.quality-poor { color: #fd7e14; }
.quality-bad { color: #dc3545; }

.chart-container {
    position: relative;
    height: 400px;
    margin: 2rem 0;
}

.loading {
    text-align: center;
    padding: 2rem;
    color: #666;
}

.error {
    background: #f8d7da;
    color: #721c24;
    padding: 1rem;
    border-radius: 5px;
    margin: 1rem 0;
}

.footer {
    text-align: center;
    padding: 2rem;
    color: #666;
    border-top: 1px solid #eee;
    margin-top: 3rem;
}

@media (max-width: 768px) {
    .container {
        padding: 10px;
    }
    
    .header h1 {
        font-size: 2rem;
    }
    
    .status-grid,
    .server-grid {
        grid-template-columns: 1fr;
    }
    
    .sa-metrics {
        grid-template-columns: 1fr;
    }
}
"""
        
        css_path = self.static_dir / 'css' / 'style.css'
        with open(css_path, 'w', encoding='utf-8') as f:
            f.write(css_content)
        
        self.logger.info(f"CSS文件已生成: {css_path}")
        return str(css_path)
    
    def generate_js(self) -> Dict[str, str]:
        """生成JavaScript文件"""
        js_files = {}
        
        # 主JavaScript文件
        main_js = """
// 服务器SA监控系统主脚本
class SAMonitor {
    constructor() {
        this.apiBase = '../exports';
        this.refreshInterval = 60000; // 1分钟
        this.init();
    }
    
    async init() {
        try {
            await this.loadCurrentData();
            this.startAutoRefresh();
        } catch (error) {
            this.showError('初始化失败: ' + error.message);
        }
    }
    
    async loadCurrentData() {
        try {
            const response = await fetch(`${this.apiBase}/frontend_current.json`);
            if (!response.ok) throw new Error('网络请求失败');
            
            const data = await response.json();
            this.updateCurrentDisplay(data);
        } catch (error) {
            this.showError('加载数据失败: ' + error.message);
        }
    }
    
    updateCurrentDisplay(data) {
        // 更新汇总信息
        if (data.summary) {
            this.updateElement('total-servers', data.summary.total_servers);
            this.updateElement('avg-sa', data.summary.avg_sa);
            this.updateElement('uptime-percentage', data.summary.uptime_percentage + '%');
            this.updateElement('healthy-servers', data.summary.healthy_servers);
        }
        
        // 更新服务器列表
        const serversContainer = document.getElementById('servers-container');
        if (serversContainer && data.servers) {
            serversContainer.innerHTML = '';
            data.servers.forEach(server => {
                serversContainer.appendChild(this.createServerCard(server));
            });
        }
    }
    
    createServerCard(server) {
        const card = document.createElement('div');
        card.className = 'server-card';
        
        const qualityClass = this.getQualityClass(server.quality_level);
        
        card.innerHTML = `
            <div class="server-name">${server.name}</div>
            <div class="sa-metrics">
                <div class="sa-metric">
                    <div class="sa-value ${qualityClass}">${server.sa}</div>
                    <div class="sa-label">综合SA</div>
                </div>
                <div class="sa-metric">
                    <div class="sa-value">${server.sa_cu}</div>
                    <div class="sa-label">联通SA</div>
                </div>
                <div class="sa-metric">
                    <div class="sa-value">${server.sa_cm}</div>
                    <div class="sa-label">移动SA</div>
                </div>
                <div class="sa-metric">
                    <div class="sa-value">${server.sa_ct}</div>
                    <div class="sa-label">电信SA</div>
                </div>
            </div>
            <div class="quality-level ${qualityClass}">
                状态: ${server.quality_level}
            </div>
        `;
        
        return card;
    }
    
    getQualityClass(level) {
        const mapping = {
            '优秀': 'quality-excellent',
            '良好': 'quality-good',
            '一般': 'quality-poor',
            '差': 'quality-bad'
        };
        return mapping[level] || '';
    }
    
    updateElement(id, value) {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    }
    
    showError(message) {
        const errorContainer = document.getElementById('error-container');
        if (errorContainer) {
            errorContainer.innerHTML = `<div class="error">${message}</div>`;
        }
    }
    
    startAutoRefresh() {
        setInterval(() => {
            this.loadCurrentData();
        }, this.refreshInterval);
    }
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', () => {
    new SAMonitor();
});
"""
        
        main_js_path = self.static_dir / 'js' / 'main.js'
        with open(main_js_path, 'w', encoding='utf-8') as f:
            f.write(main_js)
        js_files['main'] = str(main_js_path)
        
        # 图表JavaScript文件
        charts_js = """
// 图表相关脚本
class ChartManager {
    constructor() {
        this.charts = {};
        this.apiBase = '../exports';
    }
    
    async loadYearlyData() {
        try {
            const response = await fetch(`${this.apiBase}/frontend_yearly.json`);
            const data = await response.json();
            this.renderYearlyChart(data);
        } catch (error) {
            console.error('加载年度数据失败:', error);
        }
    }
    
    async loadDailyData() {
        try {
            const response = await fetch(`${this.apiBase}/frontend_daily.json`);
            const data = await response.json();
            this.renderDailyChart(data);
        } catch (error) {
            console.error('加载单日数据失败:', error);
        }
    }
    
    renderYearlyChart(data) {
        const ctx = document.getElementById('yearly-chart');
        if (!ctx || !data.data) return;
        
        const chartData = {
            labels: data.data.map(d => d.date),
            datasets: [{
                label: 'Global SA',
                data: data.data.map(d => d.global_sa),
                borderColor: '#667eea',
                backgroundColor: 'rgba(102, 126, 234, 0.1)',
                tension: 0.1
            }]
        };
        
        // 这里应该集成Chart.js或其他图表库
        // 为了简化，这里只显示基本统计
        this.showChartStats('yearly-stats', data.statistics);
    }
    
    renderDailyChart(data) {
        const ctx = document.getElementById('daily-chart');
        if (!ctx || !data.data) return;
        
        const chartData = {
            labels: data.data.map(d => d.time),
            datasets: [{
                label: 'Global SA',
                data: data.data.map(d => d.global_sa),
                borderColor: '#764ba2',
                backgroundColor: 'rgba(118, 75, 162, 0.1)',
                tension: 0.1
            }]
        };
        
        // 这里应该集成Chart.js或其他图表库
        this.showChartStats('daily-stats', data.statistics);
    }
    
    showChartStats(elementId, stats) {
        const element = document.getElementById(elementId);
        if (!element || !stats) return;
        
        element.innerHTML = `
            <div class="stats-grid">
                <div class="stat-item">
                    <div class="stat-value">${stats.avg_sa}</div>
                    <div class="stat-label">平均值</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">${stats.max_sa}</div>
                    <div class="stat-label">最大值</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">${stats.min_sa}</div>
                    <div class="stat-label">最小值</div>
                </div>
            </div>
        `;
    }
}

// 全局图表管理器
window.chartManager = new ChartManager();
"""
        
        charts_js_path = self.static_dir / 'js' / 'charts.js'
        with open(charts_js_path, 'w', encoding='utf-8') as f:
            f.write(charts_js)
        js_files['charts'] = str(charts_js_path)
        
        self.logger.info(f"JavaScript文件已生成: {list(js_files.values())}")
        return js_files
    
    def generate_index_html(self) -> str:
        """生成主页面"""
        html_content = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>服务器SA监控系统</title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <div class="container">
        <header class="header">
            <h1>服务器SA监控系统</h1>
            <p>实时监控服务器可用性和稳定性</p>
        </header>
        
        <div id="error-container"></div>
        
        <div class="status-grid">
            <div class="status-item">
                <div class="status-value" id="total-servers">-</div>
                <div class="status-label">服务器总数</div>
            </div>
            <div class="status-item">
                <div class="status-value" id="avg-sa">-</div>
                <div class="status-label">平均SA值</div>
            </div>
            <div class="status-item">
                <div class="status-value" id="uptime-percentage">-</div>
                <div class="status-label">可用性</div>
            </div>
            <div class="status-item">
                <div class="status-value" id="healthy-servers">-</div>
                <div class="status-label">健康服务器</div>
            </div>
        </div>
        
        <div class="card">
            <h2>服务器状态</h2>
            <div class="server-grid" id="servers-container">
                <div class="loading">正在加载数据...</div>
            </div>
        </div>
        
        <div class="card">
            <h2>快速导航</h2>
            <div class="nav-links">
                <a href="current.html" class="nav-link">当前状态详情</a>
                <a href="yearly.html" class="nav-link">年度趋势</a>
                <a href="daily.html" class="nav-link">单日趋势</a>
            </div>
        </div>
        
        <footer class="footer">
            <p>服务器SA监控系统 &copy; 2025 | 数据每分钟自动更新</p>
        </footer>
    </div>
    
    <script src="js/main.js"></script>
</body>
</html>"""
        
        html_path = self.static_dir / 'index.html'
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        self.logger.info(f"主页面已生成: {html_path}")
        return str(html_path)
    
    def generate_current_html(self) -> str:
        """生成当前状态页面"""
        html_content = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>当前状态 - 服务器SA监控系统</title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <div class="container">
        <header class="header">
            <h1>当前状态</h1>
            <p>所有服务器的详细SA信息</p>
        </header>
        
        <div id="error-container"></div>
        
        <div class="card">
            <h2>系统概览</h2>
            <div class="status-grid">
                <div class="status-item">
                    <div class="status-value" id="total-servers">-</div>
                    <div class="status-label">服务器总数</div>
                </div>
                <div class="status-item">
                    <div class="status-value" id="avg-sa">-</div>
                    <div class="status-label">平均SA值</div>
                </div>
                <div class="status-item">
                    <div class="status-value" id="uptime-percentage">-</div>
                    <div class="status-label">可用性</div>
                </div>
                <div class="status-item">
                    <div class="status-value" id="healthy-servers">-</div>
                    <div class="status-label">健康服务器</div>
                </div>
            </div>
        </div>
        
        <div class="card">
            <h2>服务器详情</h2>
            <div class="server-grid" id="servers-container">
                <div class="loading">正在加载数据...</div>
            </div>
        </div>
        
        <div class="card">
            <p><a href="index.html">← 返回主页</a></p>
        </div>
        
        <footer class="footer">
            <p>服务器SA监控系统 &copy; 2025 | 数据每分钟自动更新</p>
        </footer>
    </div>
    
    <script src="js/main.js"></script>
</body>
</html>"""
        
        html_path = self.static_dir / 'current.html'
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        self.logger.info(f"当前状态页面已生成: {html_path}")
        return str(html_path)
    
    def generate_yearly_html(self) -> str:
        """生成年度趋势页面"""
        html_content = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>年度趋势 - 服务器SA监控系统</title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <div class="container">
        <header class="header">
            <h1>年度趋势</h1>
            <p>Global SA年度变化趋势</p>
        </header>
        
        <div class="card">
            <h2>趋势图表</h2>
            <div class="chart-container">
                <canvas id="yearly-chart"></canvas>
            </div>
            <div id="yearly-stats"></div>
        </div>
        
        <div class="card">
            <p><a href="index.html">← 返回主页</a></p>
        </div>
        
        <footer class="footer">
            <p>服务器SA监控系统 &copy; 2025</p>
        </footer>
    </div>
    
    <script src="js/charts.js"></script>
    <script>
        document.addEventListener('DOMContentLoaded', () => {
            window.chartManager.loadYearlyData();
        });
    </script>
</body>
</html>"""
        
        html_path = self.static_dir / 'yearly.html'
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        self.logger.info(f"年度趋势页面已生成: {html_path}")
        return str(html_path)
    
    def generate_daily_html(self) -> str:
        """生成单日趋势页面"""
        html_content = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>单日趋势 - 服务器SA监控系统</title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <div class="container">
        <header class="header">
            <h1>单日趋势</h1>
            <p>Global SA 24小时变化趋势</p>
        </header>
        
        <div class="card">
            <h2>趋势图表</h2>
            <div class="chart-container">
                <canvas id="daily-chart"></canvas>
            </div>
            <div id="daily-stats"></div>
        </div>
        
        <div class="card">
            <p><a href="index.html">← 返回主页</a></p>
        </div>
        
        <footer class="footer">
            <p>服务器SA监控系统 &copy; 2025</p>
        </footer>
    </div>
    
    <script src="js/charts.js"></script>
    <script>
        document.addEventListener('DOMContentLoaded', () => {
            window.chartManager.loadDailyData();
        });
    </script>
</body>
</html>"""
        
        html_path = self.static_dir / 'daily.html'
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        self.logger.info(f"单日趋势页面已生成: {html_path}")
        return str(html_path)
    
    def generate_all(self) -> Dict[str, str]:
        """生成所有HTML文件和静态资源"""
        generated_files = {}
        
        try:
            # 生成CSS
            generated_files['css'] = self.generate_css()
            
            # 生成JavaScript
            js_files = self.generate_js()
            generated_files.update(js_files)
            
            # 生成HTML文件
            generated_files['index'] = self.generate_index_html()
            generated_files['current'] = self.generate_current_html()
            generated_files['yearly'] = self.generate_yearly_html()
            generated_files['daily'] = self.generate_daily_html()
            
            self.logger.info(f"所有HTML文件和静态资源生成完成，共 {len(generated_files)} 个文件")
            return generated_files
            
        except Exception as e:
            self.logger.error(f"生成HTML文件失败: {e}")
            raise


# 全局HTML生成器实例
def get_html_generator(static_dir: str = "static", export_dir: str = "exports") -> HTMLGenerator:
    """
    获取HTML生成器实例
    
    Args:
        static_dir: 静态文件目录
        export_dir: 导出目录
        
    Returns:
        HTMLGenerator实例
    """
    return HTMLGenerator(static_dir, export_dir)