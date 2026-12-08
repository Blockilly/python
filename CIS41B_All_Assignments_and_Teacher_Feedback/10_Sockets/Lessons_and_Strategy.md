# Sockets 作业：策略和结果

本文件不属于提交内容。提交的是 `SocketCO2.py`（加 `CO2.csv`）。

## 提交的版本

`SocketCO2.py` 是学生自己写的版本，按评审意见简化过（`sockets-submission` 分支 `Final/`，commit 9f280c6）。评语提到了 `iterdump()`，助手版本（同一分支的 `Submission/`）没有用它，所以提交的不是助手版本。

和学生原稿相比，简化的地方：
- 去掉了按钮状态机，以及 `sending`、`connected`、`listening`、`thread` 这几个标志。
- 去掉了两个 `close()` 方法和关窗口时的处理。
- 按钮改成 `SockCSFileGui.py` 里 `start()` 的做法：点一个按钮就禁用它，并打开下一个。
- 客户端连接前先等 0.5 秒，和 `Client0()` 一样。

## 依据（都在仓库里）

- 作业 PDF：`Exercise Sockets.pdf`
- `NoteBooks/Sockets.ipynb` 的五节："Simple Client and Server"、"Why We Use Queues"、"Message Framing"、"JSON Messages"、"Closing a Socket Connection"
- `NoteBooks/Pandas.ipynb` 的两节："Reading a CSV File"、"DataFrame -> SQLite"
- `Examples/SockCSMsgGui.py`：`Server0()`、`Client0()`、`homer_send()`
- `Examples/SockCSgui.py`：GUI 布局、`update_gui()`、端口 65432
- `Examples/SockCSFileGui.py`：`start()` 里按钮依次打开的写法
- Threading 作业交的 `ThreadedCO2.py`：`QueryBuilder`、`CommandExecutor`，以及把 -99.99 读成缺失值（`na_values`）

## 关键设计

**to_sql() 和"所有 SQL 都走 socket"的冲突**

客户端先用 `to_sql()` 把 DataFrame 写进一个临时内存数据库，再用 `iterdump()` 把它导出成 CREATE / INSERT 语句，逐条通过 socket 发出去。导出时跳过 `BEGIN TRANSACTION;` 和 `COMMIT;`。代码注释里写了文档链接、为什么这样做、和 notebook 有什么不同。

**消息分帧**

每个 JSON 消息占一行。服务器先把收到的字节放进缓冲区，再按 `\n` 切开，这样一个字符被拆到两次 `recv()` 里也能正确拼回来。

## 测试（真实 Tk 窗口，xvfb）

- 发出 733 条、收到 733 条，没有 SQL 错误。数据库 731 行，其中 5 个 NULL。
- 客户端中途断开、CSV 文件缺失、连上之前就点 Send、运行中关窗口：都没有报错堆栈。
- 只有主线程更新过控件。

## 最终成绩：38/40（95%），评语没有提 AI

老师评语原文见 `Teacher_Feedback.txt`。

- **肯定的地方**
  - 客户端/服务器设计符合题目，notebook 用得好，出处写得清楚，改动解释到位。
  - 超出 notebook 的代码（`iterdump()`、缓冲区分帧）"clearly identified and their purpose is adequately justified"。
  - 这些额外复杂度 "supports the implementation rather than unnecessarily complicating it"。
  - 评语特意对比说："unlike several of the other submissions, the code beyond the notebooks is specifically identified and reasonably justified"。
- **扣的 2 分**："the server displays query results locally rather than returning them to the client"。
  - 注意：作业 PDF 原文写的是 "Display received queries and results in the Server Log"，题目字面上并没有要求回传结果。老师还是希望服务器用 `sendall()` 把执行结果发回客户端，客户端把结果显示在 Client Log 里。

### 教训

1. **超出 notebook 的代码可以用，但只限于三种情况**：
   - 它解决了题目里真实存在的问题，比如 to_sql 和 socket 的冲突，或者 TCP 的消息边界；
   - 注释写清楚它来自哪里、为什么需要；
   - 其余部分保持 notebook 的写法。

   这次和 Threading 作业（因额外结构被扣分）的区别就在这里。
2. **继续删"管理型"代码**：状态机、标志位、自定义 close() 都删掉了，这次没有因为结构多余被扣分。
3. **客户端/服务器题要做双向通信**：服务器把结果送回客户端，客户端显示出来，即使题目只写了在服务器端显示。下次遇到 C/S 题，默认做成"请求 → 响应"。
4. **成绩走势**：Midterm 92% → Pandas SQL 80% → CO2 原版 65%（重交后 83%）→ Threading 87.5% → Sockets 95%。
