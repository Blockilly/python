# Threading 作业：策略

本文件不属于提交内容。提交的是 `Submission/ThreadedProducerConsumer.py`（加 `CO2.csv`）。

## 依据（都在仓库里）

- 作业 PDF：`Exercise Threading.pdf`
- 直接模板：`Examples/ThreadingDriver.py`（Threading notebook 配套代码）的 `TechniqueBase`、`BasicQueueTechnique`、`CompositeGUI`
- `Documents/Threading.pdf`：结构化消息 `(sequence, item)`、序号规则、哨兵、GUI 队列 + `after()`
- 课上原话（`Lecture - Threading.txt`）："the base class that you'll be designing… holding the information that's common to both the consumer and the producer"；"Adding a lot of additional code… and then documenting the additional code by describing what each line does. And that's not the purpose"
- `QueryBuilder`、`CommandExecutor`：自己的 SQLite 作业

## 上两次评语的教训怎么落实

| 评语 | 这次 |
|---|---|
| CO2 原版：多余的私有属性、property、常量、异常处理（Program structure 3/5） | 没有私有属性、没有 property；只有 3 处 try（CSV 读取、SQL 失败回滚、和 notebook 一样的 GUI 队列读取） |
| CO2 原版：注释在为多余结构辩护（Comments 5/10） | 注释只写改编点 |
| CO2 重交：解释太少，尤其是核心部分和整体类设计 | 文件开头写了类设计为什么这样拆；每个类写 kept / changed / removed 和原因；核心的 Client、Server 两个类写得最清楚 |

## 设计

| 类 | 改编自 | 主要改动和原因 |
|---|---|---|
| `QueueWorker` | `TechniqueBase` | 保留共享队列和往 GUI 队列放消息的方法；去掉 `maxsize=10`，这样 Server 还没启动时 Client 也能发送而不会卡住 |
| `Client` | `BasicQueueTechnique.producer()` | cookie 换成 QueryBuilder 生成的 SQL；固定的 `sequence_order` 换成基于 `next_sequence` 的序号；按钮通过一个命令队列让发送在 Client 线程里做 |
| `Server` | `BasicQueueTechnique.consumer()` | 保留 expected 和接受/拒绝规则、哨兵；接受时用 CommandExecutor 执行，拒绝的不执行；sqlite 连接在 Server 线程里创建 |
| `QueryBuilder` / `CommandExecutor` | SQLite 作业 | 只保留 CREATE/INSERT 和回滚 |
| `ThreadingGUI` | `CompositeGUI` | 保留 `log_queue` + `after(100)`、浅红/浅绿文本框；按钮换成题目要求的 4 个，加两个状态标签 |

## 测试（真实 Tk 窗口，xvfb）

- 先启动 Client 再启动 Server：查询在队列里等着，Server 启动后照常处理。
- "Send Out of Order"：#7 早到被拒绝且没有执行，之后 #6、#7 正常接受；数据库 11 行，没有重复。
- 小文件：-99.99 的行被排除；发完后哨兵送到 Server，两边状态都是 finished；只剩最后一条时点 Out of Order 也正常。
- CSV 不存在：Client 日志里一句提示，状态 stopped，界面不卡。
- 只有主线程更新过控件。
- 注释里 10 条出处全部对照原文核实；注释/代码比 0.30。

## 最终成绩：35/40（87.5%），评语没有提 AI

提交的版本是 `ThreadedCO2.py`（学生自己改写、经过评审修改的版本，commit 93f1425）。依据：这一版最后一次修改是 11/24 上午 11:00（太平洋时间），Canvas 提交时间是 11:06。老师评语原文见 `Teacher_Feedback.txt`。

- **肯定**："The required producer/consumer concepts are implemented correctly, and the notebook usage and documentation are strong."
- **扣分**：额外的类、队列、验证、状态处理和 GUI 支持，"not needed to meet the assignment requirements"。
- **老师的担心**：这些额外结构让人看不出是理解了 notebook 的简单写法，还是"used to compensate for uncertainty about the intended design"。

### 教训

1. 注释和 notebook 引用这次终于被评为 "strong"：写在改编点上、说明为什么改的做法是对的，继续保持。
2. 扣分仍然来自"多出来的结构"：命令队列（`requests`）、状态标签之外的状态处理、按钮逐个解锁、COUNT 查询等。下次只做题目列出的东西，题目给的 GUI 控件就照做，不额外设计流程。
3. 成绩走势：Midterm 92% → Pandas SQL 80% → CO2 原版 65%（重交后 83%）→ Threading 87.5%。
