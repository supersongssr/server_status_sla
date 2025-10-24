# 服务器SA监控系统

一个用于监控服务器可用性(SA)和稳定性的Python系统，支持实时数据收集、历史趋势分析和Web界面展示。

## 功能特性

✅ **动态服务器发现和管理** - 自动从stats.json发现服务器，支持动态增减  
✅ **实时SA计算和监控** - 基于ping值计算SA评分，支持多运营商监控  
✅ **多格式JSON数据导出** - NodeHub API格式和前端专用格式  
✅ **静态HTML页面生成** - 响应式Web界面，支持图表展示  
✅ **历史数据趋势分析** - 年度和单日趋势分析  
✅ **高SA时段自动标注** - 智能识别网络质量时段  

## 技术栈

- **语言**: Python 3
- **数据库**: SQLite
- **配置管理**: YAML + 环境变量
- **前端**: HTML5 + CSS3 + JavaScript
- **监控**: watchdog文件系统监控

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置系统

复制并编辑配置文件：

```bash
cp .env.example .env
cp .config.yaml.example .config.yaml
```

主要配置项：
- `stats.json` 路径
- 数据库存储路径
- 导出文件路径
- 日志配置

### 3. 生成HTML页面

```bash
python scripts/generate_html.py
```

### 4. 启动数据收集

```bash
# 单次运行
python scripts/collect_data.py --mode collect

# 设置定时任务（每分钟运行）
* * * * * /usr/bin/python3 /path/to/server_status_sla/scripts/collect_data.py
```

## 项目结构

```
server_status_sla/
├── .env                          # 环境变量配置
├── .config.yaml                  # 主配置文件
├── requirements.txt              # Python依赖
├── src/                          # 源代码目录
│   ├── __init__.py
│   ├── config_loader.py          # 配置加载器
│   ├── models.py                 # 数据库模型
│   ├── monitor.py                # stats.json监控
│   ├── calculator.py             # SA计算器
│   ├── exporter.py               # JSON导出器
│   ├── collector.py              # 数据收集器
│   └── html_generator.py         # HTML生成器
├── static/                       # 静态Web文件
│   ├── index.html                # 主页面
│   ├── current.html              # 当前SA页面
│   ├── yearly.html               # 年度趋势页面
│   ├── daily.html                # 单日趋势页面
│   ├── css/style.css             # 样式文件
│   └── js/                       # JavaScript文件
├── data/                         # 数据存储
│   └── sa_monitor.db            # SQLite数据库
├── exports/                      # 导出文件
│   ├── nodehub_api.json          # NodeHubAPI格式
│   ├── frontend_current.json     # 前端当前数据
│   ├── frontend_yearly.json      # 前端年度数据
│   └── frontend_daily.json       # 前端单日数据
├── logs/                         # 日志文件
├── scripts/                      # 执行脚本
│   ├── collect_data.py           # 数据收集脚本
│   └── generate_html.py          # HTML生成脚本
└── README.md                     # 项目说明
```

## 核心概念

### SA (Server Availability) 计算

SA值基于ping丢包率计算：
- **0**: 完美连接，无丢包
- **1-99**: 部分丢包，数值越高丢包越严重
- **100**: 完全阻断

### 运营商映射

- `ping_10010`: 联通ping → `sa_cu`
- `ping_189`: 电信ping → `sa_ct`  
- `ping_10086`: 移动ping → `sa_cm`

### Global SA

所有服务器的加权平均SA值，反映整体网络质量。

## API接口

### NodeHub API格式

```json
{
  "timestamp": "2025-01-23T10:30:00Z",
  "servers": {
    "h0": {
      "sa": 37.7,
      "sa_cu": 0.0,    // 联通
      "sa_cm": 100.0,  // 移动
      "sa_ct": 13.0    // 电信
    }
  }
}
```

### 前端数据格式

- `frontend_current.json`: 当前所有节点SA信息
- `frontend_yearly.json`: Global SA年度数据（365天）
- `frontend_daily.json`: Global SA单日数据（24小时）

## Web界面

访问生成的HTML文件：

- **主页**: `static/index.html` - 系统概览和快速导航
- **当前状态**: `static/current.html` - 详细的SA信息
- **年度趋势**: `static/yearly.html` - 年度变化曲线
- **单日趋势**: `static/daily.html` - 24小时变化曲线

## 部署说明

### 数据收集部署

添加到crontab，每分钟运行：

```bash
* * * * * /usr/bin/python3 /path/to/server_status_sla/scripts/collect_data.py
```

### Web服务器配置

使用nginx或apache托管static目录：

```nginx
location /static/ {
    alias /path/to/server_status_sla/static/;
    expires 1m;
}

location /exports/ {
    alias /path/to/server_status_sla/exports/;
    add_header Access-Control-Allow-Origin *;
}
```

## 配置详解

### .env 文件

```bash
# 数据库配置
DATABASE_PATH=data/sa_monitor.db

# 导出路径配置
NODEHUB_API_PATH=exports/nodehub_api.json
FRONTEND_CURRENT_PATH=exports/frontend_current.json
FRONTEND_YEARLY_PATH=exports/frontend_yearly.json
FRONTEND_DAILY_PATH=exports/frontend_daily.json

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=logs/monitor.log

# 数据源配置
STATS_FILE_PATH=stats.json
```

### .config.yaml 文件

```yaml
app:
  name: "Server SA Monitor"
  version: "0.0.1"
  timezone: "Asia/Shanghai"

data_source:
  stats_file_path: "stats.json"
  check_interval_seconds: 60

sa_calculation:
  thresholds:
    excellent: 10    # 优秀阈值(ms)
    good: 30         # 良好阈值(ms)
    poor: 70        # 差评阈值(ms)

export:
  nodehub_api:
    enabled: true
  frontend:
    yearly:
      days: 365
      high_sa_threshold: 30.0
    daily:
      hours: 24
      high_sa_threshold: 35.0
```

## 故障排查

### 常见问题

1. **导入模块失败**
   - 确保在项目根目录运行脚本
   - 检查Python路径设置

2. **数据库连接失败**
   - 检查数据库文件权限
   - 确保目录存在

3. **stats.json文件不存在**
   - 检查配置文件中的路径设置
   - 确保文件可读

4. **HTML页面无法加载数据**
   - 检查exports目录下的JSON文件
   - 确认Web服务器CORS配置

### 日志查看

```bash
tail -f logs/monitor.log
```

## 开发指南

### 添加新的运营商

1. 在`.config.yaml`中添加映射
2. 更新`calculator.py`中的计算逻辑
3. 修改HTML模板显示新字段

### 自定义SA算法

修改`src/calculator.py`中的`calculate_sa_from_ping`方法。

### 扩展Web界面

1. 编辑`src/html_generator.py`添加新页面
2. 在`static/js/`中添加对应的JavaScript
3. 更新CSS样式

## 许可证

本项目采用MIT许可证，详见LICENSE文件。

## 贡献

欢迎提交Issue和Pull Request来改进项目。

## 更新日志

### v0.0.1 (2025-01-23)
- 初始版本发布
- 基础SA监控功能
- Web界面展示
- JSON数据导出