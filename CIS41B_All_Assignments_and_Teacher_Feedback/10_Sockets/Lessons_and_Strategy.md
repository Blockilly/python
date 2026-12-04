# Sockets 作业：策略

本文件不属于提交内容。提交的是 `Submission/SocketCO2.py`（加 `CO2.csv`）。

## 依据（都在仓库里）

- 作业 PDF：`Exercise Sockets.pdf`
- `NoteBooks/Sockets.ipynb`："Message Framing"、"JSON Messages"、"Why We Use Queues"、"Closing a Socket Connection" 四节，以及 `client()` / `server()` 示例
- `Examples/SockCSMsgGui.py`：`Server0()`、`Client0()`、`homer_send()`
- `Examples/SockCSgui.py`：GUI 布局、`update_gui()`、端口 65432
- 自己 Threading 作业交的 `ThreadedCO2.py`：`QueryBuilder`、`CommandExecutor`、`na_values` 处理 -99.99

## Threading 评语（35/40）的教训怎么落实

| 评语 | 这次 |
|---|---|
| "notebook usage and documentation are strong" | 保持：每个类一段改编说明，写在改编点上 |
| 额外的类 | 没有基类；只有题目点名的 Client、Server、GUI，加上题目要求复用的 QueryBuilder、CommandExecutor |
| 额外的队列 | 没有命令队列。Send Queries 照 `homer_send()` 的写法，直接在按钮里用客户端 socket `sendall()`；队列只用于显示日志 |
| 额外的验证、状态处理 | 没有状态标签、没有按钮逐个解锁、没有计数器；只有题目要求的错误处理（断线不崩溃、关闭 socket） |
| 额外的 GUI 支持 | GUI 就是题目列的 5 样：两个日志、三个按钮 |

## 一个需要说明的地方：to_sql()

题目要求 "use the same pandas and to_sql() approach"，同时又要求 "All SQL queries must be transmitted through the TCP socket"。`to_sql()` 会直接写进一个数据库连接，绕过 socket，两条要求冲突。处理方式：不调用 `to_sql()`，由 QueryBuilder 从同一个 DataFrame 生成 `to_sql()` 会执行的 CREATE TABLE 和 INSERT，并在代码注释里写明原因（引用 Pandas.ipynb 的 "What Did to_sql() Do?"）。

## 测试（真实 Tk 窗口，xvfb）

- 733 条查询全部发送并收到，recv(1024) 会切开或合并消息，按 "\n" 分帧后全部正确；没有 SQL 错误。
- 数据库 731 行，5 个 -99.99 存成 NULL；COUNT 返回 731。
- 客户端正常关闭 → 服务器写 "Client closed the connection" 并关闭 socket；连接被重置 → "Client disconnected unexpectedly"，不崩溃。
- 服务器没启动就连接、CSV 不存在、端口被占用：都只给一句提示。
- 只有主线程更新界面；注释里 9 条出处全部对照原文核实；注释/代码比 0.25。
