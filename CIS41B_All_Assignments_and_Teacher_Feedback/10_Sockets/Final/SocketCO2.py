# CIS 41B - Exercise Sockets
# Run with CO2.csv beside this file: python3 SocketCO2.py
# Start Server, then Start Client, then Send Queries.
# References and the small changes from each source are noted below.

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
PORT = 65432  # Same local address and port as SockCSgui.py.


class QueryBuilder:
    # Kept QueryBuilder's SQL-building role and count() from ThreadedCO2.py.
    # Pandas.ipynb, "DataFrame -> SQLite": keep to_sql(), replace and index=False.
    # The temporary database lets pandas build the table before its SQL is sent;
    # it is separate from the server's database and is never shared with it.
    def __init__(self, frame):
        self.frame = frame

    def build(self):
        connection = sqlite3.connect(":memory:")
        try:
            self.frame.to_sql("co2", connection, if_exists="replace", index=False)
            # Added standard-library iterdump(), not a notebook example:
            # https://docs.python.org/3/library/sqlite3.html#sqlite3.Connection.iterdump
            # It supplies CREATE/INSERT text without hand-building SQL values.
            # Skip its transaction wrapper: CommandExecutor commits each query.
            queries = [query for query in connection.iterdump()
                       if query not in ("BEGIN TRANSACTION;", "COMMIT;")]
        finally:
            connection.close()
        return queries + [self.count()]

    def count(self):
        return 'SELECT COUNT(*) AS row_count FROM "co2";'


class CommandExecutor:
    # From ThreadedCO2.py: keep execute/fetchall, commit, rollback and close.
    # Each JSON message now contains complete SQL, so execute takes one string.
    def __init__(self, database=":memory:"):
        self.connection = sqlite3.connect(database)

    def execute(self, query):
        try:
            cursor = self.connection.execute(query)
            if cursor.description:
                return cursor.fetchall()
            self.connection.commit()
            return "executed"
        except sqlite3.Error as error:
            self.connection.rollback()
            return f"SQL error: {error}"

    def close(self):
        self.connection.close()


class Client:
    def __init__(self, csv_path, messages):
        self.csv_path = Path(csv_path)
        self.messages = messages
        self.client_socket = None
        self.queries = []

    def start(self):
        threading.Thread(target=self.connect, daemon=True).start()

    def connect(self):
        # Sockets.ipynb, "Simple Client and Server": keep socket/connect on
        # a worker. The client sends SQL instead of waiting for demo messages.
        # Give the server a moment to start, as in SockCSMsgGui.py's Client0().
        threading.Event().wait(0.5)
        try:
            # Pandas.ipynb, "Reading a CSV File": change dogs.csv to CO2.csv.
            # Keep the earlier ThreadedCO2.py handling of -99.99 in average.
            frame = pd.read_csv(self.csv_path, na_values={"average": -99.99})
            self.queries = QueryBuilder(frame).build()
            self.messages.put(f"Loaded {len(frame)} CO2 rows.\n")
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.connect((HOST, PORT))
            self.client_socket = client_socket
            self.messages.put(f"Connected to {HOST}:{PORT}. Click Send Queries.\n")
        except (OSError, ValueError, sqlite3.Error) as error:
            self.messages.put(f"Client error: {error}\n")

    def send_queries(self):
        # From SockCSMsgGui.py's homer_send(): keep client sendall(). Run the
        # whole batch on a worker, since sending many queries can block the GUI.
        try:
            for query in self.queries:
                # Sockets.ipynb, "JSON Messages": one query per JSON line.
                message = json.dumps({"query": query})
                self.client_socket.sendall((message + "\n").encode())
                self.messages.put(f"Sent: {query}\n")
            self.messages.put(f"All {len(self.queries)} queries sent.\n")
        except OSError as error:
            self.messages.put(f"Send error: {error}\n")
        finally:
            # Closing tells the server that no more queries are coming.
            self.client_socket.close()
            self.messages.put("Client connection closed.\n")


class Server:
    def __init__(self, messages):
        self.messages = messages

    def start(self):
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        # SockCSMsgGui.py, Server0(): keep bind/listen/accept and one client.
        # "Closing a Socket Connection" in Sockets.ipynb uses with/finally;
        # both the accepted socket and the listening socket are closed here.
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
                server_socket.bind((HOST, PORT))
                server_socket.listen(1)
                self.messages.put(f"Server listening on {HOST}:{PORT}.\n")
                connection, address = server_socket.accept()
                with connection:
                    self.messages.put(f"Client connected from {address}.\n")
                    # Keep ThreadedCO2.py's connection in its executing thread.
                    executor = CommandExecutor()
                    try:
                        self.receive_queries(connection, executor)
                    finally:
                        executor.close()
        except (OSError, sqlite3.Error, json.JSONDecodeError) as error:
            self.messages.put(f"Server stopped: {error}\n")
        finally:
            self.messages.put("Server sockets closed.\n")

    def receive_queries(self, connection, executor):
        # Sockets.ipynb, "Message Framing": add a buffer to the simple recv
        # example. Split complete JSON lines and keep the unfinished remainder.
        # Buffer bytes first, so a character may also span two recv() calls.
        buffer = b""
        while True:
            data = connection.recv(1024)
            if not data:
                self.messages.put("Client disconnected.\n")
                break
            buffer += data
            while b"\n" in buffer:
                line, buffer = buffer.split(b"\n", 1)
                query = json.loads(line.decode())["query"]
                result = executor.execute(query)
                self.messages.put(f"Received: {query}\n    Result: {result}\n")


class SocketGUI:
    def __init__(self, root):
        self.root = root
        self.server_messages = queue.Queue()
        self.client_messages = queue.Queue()
        self.server = Server(self.server_messages)
        self.client = Client(Path(__file__).with_name("CO2.csv"), self.client_messages)

        # From SockCSgui.py: keep two ScrolledText logs and the resizing grid.
        # Use a loop for the two panels and the assignment's three buttons.
        root.title("CO2 Socket Client and Server")
        root.geometry("1000x600")
        root.columnconfigure(0, weight=1)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(1, weight=1)
        buttons = tk.Frame(root)
        buttons.grid(row=0, column=0, columnspan=2, pady=10)
        self.server_button = tk.Button(buttons, text="Start Server", width=14,
                                       command=self.start_server)
        self.client_button = tk.Button(buttons, text="Start Client", width=14,
                                       command=self.start_client, state="disabled")
        self.send_button = tk.Button(buttons, text="Send Queries", width=14,
                                     command=self.send_queries, state="disabled")
        for button in (self.server_button, self.client_button, self.send_button):
            button.pack(side="left", padx=5)

        self.outputs = []
        for column, (title, color) in enumerate(
                (("Server Log", "#ffdede"), ("Client Log", "#ddffdd"))):
            frame = tk.LabelFrame(root, text=title)
            frame.grid(row=1, column=column, sticky="nsew", padx=8, pady=(0, 10))
            frame.columnconfigure(0, weight=1)
            frame.rowconfigure(0, weight=1)
            output = scrolledtext.ScrolledText(frame, width=50, height=25,
                                               bg=color, wrap=tk.WORD)
            output.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
            self.outputs.append(output)
        self.update_gui()

    # As in SockCSFileGui.py's start(): each button is disabled after it is
    # clicked and turns on the next step.
    def start_server(self):
        self.server_button.config(state="disabled")
        self.client_button.config(state="normal")
        self.server.start()

    def start_client(self):
        self.client_button.config(state="disabled")
        self.send_button.config(state="normal")
        self.client.start()

    def send_queries(self):
        if self.client.client_socket is None:
            self.client_messages.put("Client is not connected yet.\n")
            return
        self.send_button.config(state="disabled")
        threading.Thread(target=self.client.send_queries, daemon=True).start()

    def update_gui(self):
        # Sockets.ipynb, "Why We Use Queues", and SockCSgui.py, update_gui():
        # workers queue only display messages; after() updates widgets here.
        # SQL never uses these queues to travel from Client to Server.
        for messages, output in zip((self.server_messages, self.client_messages),
                                    self.outputs):
            while not messages.empty():
                output.insert(tk.END, messages.get())
                output.see(tk.END)
        self.root.after(100, self.update_gui)


if __name__ == "__main__":
    root = tk.Tk()
    app = SocketGUI(root)
    root.mainloop()
