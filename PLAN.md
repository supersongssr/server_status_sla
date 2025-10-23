# 服务器sa监控系统 - 项目计划

## 基础信息

### 开发环境
- **语言**: Python 3
- **数据源**: stats.json
- **配置管理**: .env + .config.yaml

### 核心概念定义
- **server ping loss**: 节点ping丢包率
- **sa (server_availability_cumulative_average)**: SA累积平均值
  - 通过server ping loss计算得出
- **global_sa**: all server availability cumulative average
  - all server 指的是所有在 stats.json中的server, 不在的不计算
- **动态服务器管理**: 
  - 服务器按name唯一标识
  - 自动增减，不在stats.json中的server暂停记录
- **运营商映射**:
  - ping_10010: 联通ping → sa_cu
  - ping_189: 电信ping → sa_ct  
  - ping_10086: 移动ping → sa_cm

## 项目需求

### 数据处理需求
1. **动态服务器管理**
   - 从stats.json的servers字段自动发现服务器
   - 按name作为唯一标识符
   - 记录所有历史服务器信息
   - 不在stats.json中的服务器暂停记录

2. **sa计算**
   - 计算每个节点的sa值
   - 计算global_sa（所有节点总sa）
    - 在 stats.json中的 server
   - 基于ping值评估网络稳定性

### 输出需求

#### JSON输出（支持自定义路径）
1. **NodeAPI格式**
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

2. **前端HTML格式**
   - 当前所有节点sa信息
   - global_sa年度数据（365天，按天）
   - global_sa单日数据（24小时，按小时）

#### HTML输出
- **一次性生成**，HTML与数据分离
- **页面1**: 每个节点当前sa值（单次JSON请求）
- **页面2**: global_sa年度变化曲线
- **页面3**: global_sa单日变化曲线

## 运行方式

### 数据收集脚本
- **运行频率**: 每分钟（cron定时任务）
- **功能**: 监控stats.json，计算sa，生成JSON文件

### 前端生成脚本
- **运行方式**: 一次性生成
- **功能**: 生成静态HTML页面和基础数据

## 项目结构

```
server_status_sa/
├── .env                          # 环境变量（账号密码等）
├── .config.yaml                  # 主配置文件
├── requirements.txt              # Python依赖
├── src/
│   ├── __init__.py
│   ├── config_loader.py          # 配置加载器
│   ├── models.py                 # 数据库模型
│   ├── monitor.py                # stats.json监控
│   ├── calculator.py             # sa计算器
│   ├── exporter.py               # JSON导出器
│   ├── collector.py              # 数据收集器
│   └── html_generator.py         # HTML生成器
├── static/
│   ├── index.html                # 主页面
│   ├── current.html              # 当前sa页面
│   ├── yearly.html               # 年度趋势页面
│   ├── daily.html                # 单日趋势页面
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── main.js
│       ├── charts.js
│       └── monitor.js
├── data/
│   └── sa_monitor.db            # SQLite数据库
├── exports/
│   ├── nodehub_api.json          # NodeHubAPI格式
│   ├── frontend_current.json     # 前端当前数据
│   ├── frontend_yearly.json      # 前端年度数据
│   └── frontend_daily.json       # 前端单日数据
├── logs/
│   └── monitor.log
├── scripts/
│   ├── collect_data.py           # 数据收集脚本
│   └── generate_html.py          # HTML生成脚本
└── README.md
```

## 配置文件设计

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

# 其他敏感信息
```

### .config.yaml 文件
```yaml
app:
  name: "Server sa Monitor"
  version: "0.0.1"
  timezone: "Asia/Shanghai"

data_source:
  stats_file_path: "stats.json"
  check_interval_seconds: 60
  # backup_sources: 
  #   - "stats.json.backup"
  #   - "backup/stats.json"

sa_calculation:
  # 运营商映射
  isp_mapping:
    联通: "ping_10010"
    电信: "ping_189"
    移动: "ping_10086"
  
  # sa评分算法
  thresholds:
    excellent: 10    # 优秀阈值(ms)
    good: 30         # 良好阈值(ms)
    poor: 70        # 差评阈值(ms)
  
  # global_sa计算权重
  global_weights:
    default: 1.0     # 默认权重

server_management:
  auto_discovery: true
  # inactive_threshold_hours: 1
  # preserve_history: true

export:
  nodehub_api:
    enabled: true
    # format: "simple"  # simple格式：sa, sa_cu, sa_cm, sa_ct
  
  frontend:
    current:
      # update_interval: 60
    yearly:
      days: 365
      high_sa_threshold: 30.0
    daily:
      hours: 24
      high_sa_threshold: 35.0

logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
```

## 实施步骤

### 第一阶段：基础架构搭建
1. **创建项目目录结构**
   - src/, static/, data/, exports/, logs/, scripts/
   - 设置Python虚拟环境
   - 创建requirements.txt

2. **配置系统**
   - 完善.config.yaml配置文件
   - 创建配置加载器(config_loader.py)
   - 设置日志系统

3. **数据库设计**
   - SQLite数据库模型(models.py)
   - 服务器表：记录服务器基本信息
   - SA记录表：存储历史SA数据
   - Global_SA表：存储每日/每小时global_sa

### 第二阶段：核心数据处理
1. **stats.json监控器(monitor.py)**
   - 监控stats.json文件变化
   - 解析服务器列表和数据
   - 处理动态服务器增减

2. **SA计算器(calculator.py)**
   - 实现SA计算算法
   - 计算各运营商SA值
   - 计算global_sa累积平均值

3. **数据收集器(collector.py)**
   - 整合监控和计算功能
   - 数据持久化到SQLite
   - 处理历史数据存储

### 第三阶段：JSON导出系统
1. **NodeHubAPI导出(exporter.py)**
   - 生成符合NodeHubAPI格式的JSON
   - 支持自定义输出路径
   - 包含sa, sa_cu, sa_cm, sa_ct字段

2. **前端数据导出**
   - 当前SA数据JSON
   - 年度global_sa数据(365天)
   - 单日global_sa数据(24小时)

3. **定时任务脚本(scripts/collect_data.py)**
   - 每分钟运行的主脚本
   - 整合所有功能模块
   - 错误处理和日志记录

### 第四阶段：前端HTML生成
1. **HTML页面设计**
   - 页面1：当前节点SA值展示
   - 页面2：global_sa年度趋势图
   - 页面3：global_sa单日趋势图

2. **JavaScript功能**
   - Chart.js图表库集成
   - JSON数据动态加载
   - 响应式设计

3. **HTML生成器(html_generator.py)**
   - 一次性生成所有HTML文件
   - HTML与数据完全分离
   - 静态资源管理

### 第五阶段：部署和优化
1. **测试验证**
   - 单元测试覆盖
   - 集成测试验证
   - 性能基准测试

2. **生产部署**
   - cron定时任务配置
   - 日志轮转设置
   - 监控告警配置

3. **文档完善**
   - API文档
   - 部署手册
   - 故障排查指南

## 核心算法

### SA计算公式
```python
def calculate_sa_from_ping(ping_value):
    """将ping值转换为SA评分 (0-100) - 基于ping loss计算"""
    if ping_value == 0:
        return 0.0  # 完美连接，无丢包
    elif ping_value >= 100:
        return 100.0  # 完全阻断
    else:
        return min(ping_value, 100.0)  # 直接使用ping值作为SA指标

def calculate_server_sa(server_data):
    """计算单个服务器的综合SA值"""
    # 获取各运营商ping值
    ping_cu = server_data.get('ping_10010', 0)  # 联通
    ping_ct = server_data.get('ping_189', 0)    # 电信  
    ping_cm = server_data.get('ping_10086', 0)  # 移动
    
    # 计算各运营商SA
    sa_cu = calculate_sa_from_ping(ping_cu)
    sa_ct = calculate_sa_from_ping(ping_ct)
    sa_cm = calculate_sa_from_ping(ping_cm)
    
    # 计算综合SA (累积平均值)
    valid_sa = [sa for sa in [sa_cu, sa_ct, sa_cm] if sa > 0]
    if valid_sa:
        return sum(valid_sa) / len(valid_sa)
    return 0.0

def calculate_global_sa(servers_data):
    """计算所有节点的global_sa"""
    total_weight = 0
    weighted_sa = 0
    
    for server_name, server_data in servers_data.items():
        weight = server_data.get('weight', 10000) / 10000.0  # 标准化权重
        sa = calculate_server_sa(server_data)
        
        total_weight += weight
        weighted_sa += sa * weight
    
    return weighted_sa / total_weight if total_weight > 0 else 0
```

### 运营商SA映射
```python
# stats.json字段 → NodeHubAPI字段
NODEHUB_MAPPING = {
    'ping_10010': 'sa_cu',  # 联通
    'ping_189': 'sa_ct',    # 电信
    'ping_10086': 'sa_cm'   # 移动
}

# 运营商名称映射
ISP_NAMES = {
    'sa_cu': '联通',
    'sa_ct': '电信', 
    'sa_cm': '移动'
}
```

## 部署说明

### 数据收集部署
```bash
# 添加到crontab，每分钟运行
* * * * * /usr/bin/python3 /path/to/server_status_sa/scripts/collect_data.py
```

### 前端生成部署
```bash
# 一次性生成HTML页面
/usr/bin/python3 /path/to/server_status_sa/scripts/generate_html.py
```

### Web服务器配置
- static 静态文件 支持 导出目录配置
<!-- - 使用nginx或apache托管static目录 -->
- 配置JSON文件的HTTP访问
- 支持跨域请求（CORS）

## 预期效果

### 功能特性
✅ 动态服务器发现和管理
✅ 实时sa计算和监控
✅ 多格式JSON数据导出
✅ 静态HTML页面生成
✅ 历史数据趋势分析
✅ 高sa时段自动标注

### 性能指标
- 数据更新延迟：< 60秒
- 页面加载时间：< 2秒
- 数据库查询：< 100ms
- 系统资源占用：< 50MB

这个项目计划涵盖了从需求分析到部署维护的完整流程，确保系统能够稳定、高效地监控服务器sa状态。