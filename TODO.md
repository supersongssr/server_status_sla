
Server Availability Report SA

# TODO
- [] 制定计划 PLAN.md
    - 定义
        - server ping loss  :  节点 ping 丢包率
        - sa : server_availability_cumulative_average : sa  累积平均值  
            - 通过 server ping loss 计算出来
        - global_sa : all server availability cumulative average 
    - 我有啥
        - stats.json 
            - 支持在 config中 自定义来源路径
            - 该文件由 系统生成,每分钟变化一次,记录所有节点的 信息
            - server在 servers中
                - 通过 ping 测试出来的, 用来计算 sa 
                    - ping_10010  联通 sa
                    - ping_189  电信 sa 
                    - ping_10086  移动 sa 
                - server 特别说明
                    - server 是 动态的, 会 自动增减 
                    - 不在 stats.json 的 server 暂停记录
                    - each server is identified by name 
    - 我需要啥
        - 输出 json:
            - 支持自定义路径
            - 1份是给 nodeapi 需求很简单:
                - name对应sa sa_cu sa_cm sa_ct  这里的 sa 指的是 saca 
                - 不需要理会 NodeAPI是啥, 识别的系统的.
        - 输出 html
            - 要求:
                - 一次性输出
                - html 和 data 分离
                - html 从 json 数据中 加载
            - html 需求
                - 页面1 查看 每个节点的 当前 sa值 
                    - 只请求一次 json
                - 页面2 查看 global_sa   在一年中的变化 每天的变化 365天内
                - 页面3 查看 global_sa 在一天中的变化, 每小时的变化 24小时内
    - 脚本如何运行:
        - 在 cond 中 每分钟运行一次
        - 前端 html 用 专用的 python脚本 一次性生成! 
            - 只需要生成一次! 






# DEBUG