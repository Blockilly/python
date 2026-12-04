# Run with CO2.csv beside this file: python SocketCO2.py
# Socket version of my Threading exercise (ThreadedCO2.py). The Client and the
# Server now send the queries through a TCP socket instead of a shared queue.
# Course sources: Sockets.ipynb, SockCSMsgGui.py, SockCSgui.py, Pandas.ipynb,
# and QueryBuilder/CommandExecutor from my Threading exercise.

import json
from pathlib import Path
import queue
import socket
import sqlite3
import threading
import tkinter as tk
from tkinter import scrolledtext

import pandas as pd

HOST = "127.0.0.1"
# 65432 like SockCSgui.py. Port 5000 from the other examples is used by AirPlay
# on macOS, so bind() can fail there.
PORT = 65432


# From ThreadedCO2.py: kept CREATE TABLE from the DataFrame's columns and dtypes,
# and the quoted names that keep '#days' unchanged. Changed insert() to put the
# values into the SQL text, because the JSON message only has a "query" field,
# so there is no separate parameter list anymore. Missing values become NULL.
class QueryBuilder:
    def __init__(self, df):
        self.columns = ['"' + name + '"' for name in df.columns]
        self.types = [{"i": "INTEGER", "f": "REAL"}.get(dtype.kind, "TEXT") for dtype in df.dtypes]

    def create(self):
        fields = ", ".join(f"{name} {kind}" for name, kind in zip(self.columns, self.types))
        return f'CREATE TABLE "co2" ({fields})'

    def insert(self, row):
        values = ", ".join("NULL" if pd.isna(value) else str(value) for value in row)
        return f'INSERT INTO "co2" ({", ".join(self.columns)}) VALUES ({values})'

    def count(self):
        return 'SELECT COUNT(*) FROM "co2"'


# From ThreadedCO2.py: kept the connection, commit, rollback and returning the
# rows of a SELECT. Changed execute() to take only the SQL text.
class CommandExecutor:
    def __init__(self, database=":memory:"):
        self.connection = sqlite3.connect(database)

    def execute(self, sql):
        try:
            cursor = self.connection.execute(sql)
            if cursor.description:
                return cursor.fetchall()
            self.connection.commit()
            return "executed"
        except sqlite3.Error as error:
            self.connection.rollback()
            return f"SQL error, rolled back: {error}"

    def close(self):
        self.connection.close()


class Client:
    def __init__(self, csv_path, messages):
        self.csv_path = csv_path
        self.messages = messages
        self.client_socket = None
        self.queries = []

    def start(self):
        threading.Thread(target=self.connect, daemon=True).start()

    # Adapted from client() in Sockets.ipynb and Client0() in SockCSMsgGui.py:
    # kept socket() and connect((HOST, PORT)) on a background thread. Removed the
    # recv() loop, because the Server doesn't send anything back to the Client.
    def connect(self):
        try:
            # Pandas.ipynb, "Reading a CSV File". Not in the notebook: na_values.
            # -99.99 means the month wasn't measured, so it is read as NaN and
            # sent as NULL instead of being stored as a CO2 value.
            df = pd.read_csv(self.csv_path, na_values={"average": -99.99})
        except (OSError, ValueError) as error:
            self.messages.put(f"Could not load {self.csv_path.name}: {error}\n")
            return

        # to_sql() isn't called here: it writes straight into a database
        # connection, but every query has to go through the socket. QueryBuilder
        # makes the CREATE TABLE and INSERT statements that to_sql() would run
        # from the same DataFrame (Pandas.ipynb, "What Did to_sql() Do?").
        builder = QueryBuilder(df)
        self.queries = [builder.create()]
        for row in df.itertuples(index=False, name=None):
            self.queries.append(builder.insert(row))
        self.queries.append(builder.count())
        self.messages.put(f"Loaded {len(df)} rows, {len(self.queries)} queries ready\n")

        try:
            self.client_socket = socket.socket()
            self.client_socket.connect((HOST, PORT))
            self.messages.put(f"Connected to the server at {HOST}:{PORT}\n")
        except OSError as error:
            self.client_socket = None
            self.messages.put(f"Could not connect, start the server first: {error}\n")

    # Adapted from homer_send() in SockCSMsgGui.py: kept sendall() on the client
    # socket from the button. Each query becomes the JSON message {"query": ...}
    # with "\n" on the end (Sockets.ipynb, "JSON Messages" and "Message
    # Framing"), so the Server can tell where one query ends and the next starts.
    def send_queries(self):
        if self.client_socket is None:
            self.messages.put("Not connected to the server\n")
            return

        for query in self.queries:
            json_message = json.dumps({"query": query})
            self.client_socket.sendall((json_message + "\n").encode())
            self.messages.put(f"Sent: {json_message}\n")

        # closing tells the Server that no more queries are coming
        # (Sockets.ipynb, "Closing a Socket Connection")
        self.client_socket.close()
        self.client_socket = None
        self.messages.put("All queries sent, connection closed\n")


# Adapted from Server0() in SockCSMsgGui.py and server() in "Closing a Socket
# Connection": kept bind(), listen(1), accept(), the recv(1024) loop that stops
# when recv() returns nothing, except OSError for a client that drops, and
# closing both sockets in finally. Changed what happens to each message: it is
# turned back into a query and run with CommandExecutor.
class Server:
    def __init__(self, messages):
        self.messages = messages

    def start(self):
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        server_socket = socket.socket()
        try:
            server_socket.bind((HOST, PORT))
            server_socket.listen(1)
            self.messages.put(f"Server listening on {HOST}:{PORT}\n")

            connection, address = server_socket.accept()
            self.messages.put(f"Client connected from {address}\n")
            # made here because sqlite3 only lets the thread that created a
            # connection use it
            executor = CommandExecutor()
            try:
                self.receive_queries(connection, executor)
            except OSError:
                self.messages.put("Client disconnected unexpectedly\n")
            finally:
                connection.close()
                executor.close()
        except OSError as error:
            self.messages.put(f"Server error: {error}\n")
        finally:
            server_socket.close()
            self.messages.put("Server socket closed\n")

    def receive_queries(self, connection, executor):
        buffer = ""
        while True:
            data = connection.recv(1024)
            if not data:
                self.messages.put("Client closed the connection\n")
                break

            # Message Framing: one recv() can hold part of a message or several
            # messages, so the data is collected in buffer and split at "\n".
            # Each complete line is one JSON message.
            buffer += data.decode()
            while "\n" in buffer:
                json_message, buffer = buffer.split("\n", 1)
                query = json.loads(json_message)["query"]
                result = executor.execute(query)
                self.messages.put(f"Received: {query}\n    Result: {result}\n")


# Adapted from SockCSgui.py: kept the two LabelFrames with the light red and light
# green ScrolledText logs, and update_gui() checking the message queues every
# 100 ms, so only the main thread changes widgets (Sockets.ipynb, "Why We Use
# Queues"). Changed the single Start button into Start Server, Start Client and
# Send Queries.
class SocketGUI:
    def __init__(self, root, server, client, server_messages, client_messages):
        self.root = root
        self.server = server
        self.client = client
        self.server_messages = server_messages
        self.client_messages = client_messages

        root.title("CO2 Socket Client and Server")
        root.geometry("1000x550")
        root.columnconfigure(0, weight=1)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(1, weight=1)

        buttons = tk.Frame(root)
        buttons.grid(row=0, column=0, columnspan=2, pady=10)
        self.server_button = tk.Button(buttons, text="Start Server", width=12,
                                       command=self.start_server)
        self.server_button.pack(side="left", padx=5)
        self.client_button = tk.Button(buttons, text="Start Client", width=12,
                                       command=self.start_client)
        self.client_button.pack(side="left", padx=5)
        tk.Button(buttons, text="Send Queries", width=12,
                  command=self.client.send_queries).pack(side="left", padx=5)

        server_frame = tk.LabelFrame(root, text="Server Log")
        server_frame.grid(row=1, column=0, sticky="nsew", padx=(10, 5), pady=(0, 10))
        server_frame.rowconfigure(0, weight=1)
        server_frame.columnconfigure(0, weight=1)
        self.server_output = scrolledtext.ScrolledText(server_frame, width=50, height=25,
                                                       bg="#ffdede", wrap=tk.WORD)
        self.server_output.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)

        client_frame = tk.LabelFrame(root, text="Client Log")
        client_frame.grid(row=1, column=1, sticky="nsew", padx=(5, 10), pady=(0, 10))
        client_frame.rowconfigure(0, weight=1)
        client_frame.columnconfigure(0, weight=1)
        self.client_output = scrolledtext.ScrolledText(client_frame, width=50, height=25,
                                                       bg="#ddffdd", wrap=tk.WORD)
        self.client_output.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)

        self.update_gui()

    def start_server(self):
        self.server_button.config(state="disabled")
        self.server.start()

    def start_client(self):
        self.client_button.config(state="disabled")
        self.client.start()

    def update_gui(self):
        while not self.server_messages.empty():
            self.server_output.insert(tk.END, self.server_messages.get())
            self.server_output.see(tk.END)

        while not self.client_messages.empty():
            self.client_output.insert(tk.END, self.client_messages.get())
            self.client_output.see(tk.END)

        self.root.after(100, self.update_gui)


if __name__ == "__main__":
    root = tk.Tk()
    server_messages = queue.Queue()
    client_messages = queue.Queue()
    server = Server(server_messages)
    client = Client(Path(__file__).with_name("CO2.csv"), client_messages)
    SocketGUI(root, server, client, server_messages, client_messages)
    root.mainloop()
