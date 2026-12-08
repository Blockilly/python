# Final：修改记录

本文件不属于提交内容。要提交的是 `Submission/` 里的 `database.py`、`server.py`、`client.py`、`test_cases.py`。`Student_Draft/` 是学生的原稿。

## 改了什么，为什么改

| 文件 | 修改 | 对应的老师标准 |
|---|---|---|
| client.py | GUI 从函数加闭包、`nonlocal` 的写法，改成 `RobotGUI` 类（出处：Threading.ipynb `CompositeGUI`）；`busy` 对应 CompositeGUI 的 `running` | 贴近 notebook 的写法 |
| client.py | 删掉 `closing` 状态、关闭用的后台线程，以及 `worker()` 里按字符串分派操作的写法；拆成 `connect_worker()` 和 `send_worker()` 两个函数 | Threading 作业因 "status handling" 被扣分 |
| client.py | 删掉空 IP 检查；端口范围检查保留，并说明原因（端口超范围时抛 `OverflowError`，不是 `OSError`） | 题目说 "validation systems… not required" |
| client.py | `settimeout(4.0)` 加上 Python 文档出处 | 新增技术要说明出处 |
| database.py | `get_action_for_opcode()` 自己处理 `sqlite3.Error`，和 `search_planet()` 一样 | Part A 要求 "Handle database errors cleanly" |
| database.py | `INSERT OR REPLACE` 的出处，从不存在的 README.txt 改成 SQLite 文档链接 | 出处必须真实存在 |
| server.py | `SO_REUSEADDR` 和两处 `settimeout` 写明原因和文档出处，并改正不准确的说法；删掉永远成立的判断条件和数据库错误分支 | 新增代码要说明出处，结构保持简单 |
| test_cases.py | 加了数据库出错的测试，以及 6 步手动 GUI 测试 | 题目要求 "Confirm that the GUI displays the server responses" |

## 测试（真实 Tk 窗口，xvfb）

- **test_cases.py 全部通过**：8 个合法操作码都对；`999`、`01`、`0100`、`0a0`、`"010 "` 都返回 Invalid；数据库出错时返回 `None`；两个客户端可以同时连接。
- **服务器端**：命令被拆成两次 `recv` 也能正确拼起来；非 UTF-8 的字节返回 Invalid；有客户端连着时按 Ctrl+C，约 0.2 秒退出。
- **GUI**：端口填 `abc` 或 `70000`、80 个字符的主机名、服务器没开、服务器中途关掉、服务器不回复（约 4 秒后显示超时）、等待回复时关窗口，以上都只显示一句提示，或者正常关闭，没有报错堆栈。只有主线程更新界面。
