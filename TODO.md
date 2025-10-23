
- [] 节点 sla ha稳定性记录
    - 读取数据来源 stats.json 该来源每分钟会刷新一次
        - 读取 servers 
    -  ping_10010 ping_189 ping_10086  是 节点对 电信 移动 联通 的网络情况
        - 0 代表 网络畅通
        - 100 代表 完全阻断
    - 持续监控 stats.json , 并记录每个 name 对应的 ping_10010 ping_189 ping_10086的平均值
    - 做成 图表 曲线,index那种图表曲线,代表节点过去的稳定性