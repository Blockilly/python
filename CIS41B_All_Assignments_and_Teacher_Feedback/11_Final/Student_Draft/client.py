"""CIS 41B Final - Tkinter robot controller. Dongren Shi."""

import queue
import socket
import threading
import tkinter as tk


class RobotClient:
    """Keep socket operations separate from the Tkinter widgets."""

    def __init__(self):
        self.connection = None
        self.host = ""
        self.port = 0

    def __repr__(self):
        # Dunders.ipynb, Student.__repr__: summarize this object's useful state.
        return (f"RobotClient(host={self.host!r}, port={self.port}, "
                f"connected={self.connection is not None})")

    def connect(self, host, port):
        self.close()
        connection = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # settimeout is added for the final's connection/response timeout rule.
        connection.settimeout(4.0)
        try:
            connection.connect((host, port))
        except OSError:
            connection.close()
            raise
        self.connection = connection
        self.host = host
        self.port = port
        return f"Connected to {host}:{port}"

    def send_command(self, opcode):
        if self.connection is None:
            raise ConnectionError("Connect to the server before sending a command.")
        try:
            # Sockets.ipynb, "Message Framing": the newline ends the message;
            # it is not part of the three-character opcode or displayed response.
            self.connection.sendall((opcode + "\n").encode("utf-8"))
            response = b""
            while b"\n" not in response:
                data = self.connection.recv(1024)
                if not data:
                    raise ConnectionError("The server disconnected.")
                response += data
            return response.split(b"\n", 1)[0].decode("utf-8")
        except (OSError, UnicodeError):
            self.close()
            raise

    def close(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None


def build_gui(root):
    """Build the three required areas and poll worker results on Tk's thread."""
    client = RobotClient()
    results = queue.Queue()
    busy = False
    closing = False
    command_buttons = []

    root.title("Robot Controller - CIS 41B Final")
    # Tkinter.ipynb, TkinterShowcase.__init__: use one readable font throughout.
    root.option_add("*Font", ("Arial", 12))
    root.geometry("820x620")
    root.minsize(800, 600)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)

    host_var = tk.StringVar(value="127.0.0.1")
    port_var = tk.StringVar(value="5000")
    connection_var = tk.StringVar(value="Disconnected")
    last_command_var = tk.StringVar(value="None")
    response_var = tk.StringVar(value="No response yet")

    def set_controls():
        connect_button.config(state="disabled" if busy or closing else "normal")
        entry_state = "disabled" if busy or closing else "normal"
        host_entry.config(state=entry_state)
        port_entry.config(state=entry_state)
        enabled = client.connection is not None and not busy and not closing
        for button in command_buttons:
            button.config(state="normal" if enabled else "disabled")

    def worker(operation, arguments):
        # Unlike the notebook's Send callbacks, all connect/send/recv calls
        # run here because this final requires nonblocking Tkinter callbacks.
        try:
            if operation == "connect":
                message = client.connect(*arguments)
            elif operation == "send":
                message = client.send_command(*arguments)
            else:
                client.close()
                message = "Closed"
            results.put((operation, True, message))
        except socket.timeout:
            results.put((operation, False, "Connection or response timed out. Reconnect to try again."))
        except (OSError, UnicodeError) as error:
            results.put((operation, False, f"Connection error: {error}"))

    def start_worker(operation, *arguments):
        nonlocal busy
        busy = True
        # One request at a time keeps two workers from reading the same socket.
        set_controls()
        threading.Thread(
            target=worker, args=(operation, arguments), daemon=True
        ).start()

    def connect_clicked():
        if busy or closing:
            return
        try:
            port = int(port_var.get())
            if not 1 <= port <= 65535:
                raise ValueError
        except ValueError:
            connection_var.set("Enter a port from 1 to 65535.")
            return
        host = host_var.get().strip()
        if not host:
            connection_var.set("Enter the server IP address.")
            return
        connection_var.set("Connecting...")
        start_worker("connect", host, port)

    def command_clicked(opcode, label):
        if busy or closing or client.connection is None:
            return
        last_command_var.set(f"{opcode} - {label}")
        response_var.set("Waiting for server...")
        start_worker("send", opcode)

    def close_clicked():
        nonlocal closing
        if closing:
            return
        closing = True
        connection_var.set("Closing...")
        set_controls()
        if not busy:
            start_worker("close")

    def update_gui():
        nonlocal busy
        # Sockets.ipynb, "Two-Way Socket Messages", update_gui(): workers put
        # results in a queue; only this main-thread callback changes the display.
        try:
            operation, successful, message = results.get_nowait()
        except queue.Empty:
            pass
        else:
            busy = False
            if operation == "close":
                root.destroy()
                return
            if operation == "connect":
                connection_var.set(message)
            else:
                response_var.set(message)
                if not successful:
                    connection_var.set("Disconnected")
            if closing:
                start_worker("close")
            else:
                set_controls()
        root.after(100, update_gui)

    # Sockets.ipynb's Marge/Homer frames use LabelFrame + grid. Replace those
    # two logs with the final's Connection, Commands, and Status areas.
    connection_frame = tk.LabelFrame(root, text="Connection", padx=12, pady=10)
    connection_frame.grid(row=0, column=0, padx=14, pady=(12, 6), sticky="ew")
    connection_frame.columnconfigure(1, weight=1)
    tk.Label(connection_frame, text="Server IP").grid(row=0, column=0, padx=6, pady=5)
    host_entry = tk.Entry(connection_frame, textvariable=host_var, width=20)
    host_entry.grid(row=0, column=1, padx=6, pady=5, sticky="ew")
    tk.Label(connection_frame, text="Port").grid(row=0, column=2, padx=6, pady=5)
    port_entry = tk.Entry(connection_frame, textvariable=port_var, width=7)
    port_entry.grid(row=0, column=3, padx=6, pady=5)
    connect_button = tk.Button(connection_frame, text="Connect", width=16, command=connect_clicked)
    connect_button.grid(row=0, column=4, padx=6, pady=5)
    tk.Label(connection_frame, textvariable=connection_var, anchor="w", wraplength=680).grid(
        row=1, column=0, columnspan=5, padx=6, pady=5, sticky="ew"
    )

    commands_frame = tk.LabelFrame(root, text="Commands", padx=12, pady=10)
    commands_frame.grid(row=1, column=0, padx=14, pady=6, sticky="nsew")
    for column in range(4):
        commands_frame.columnconfigure(column, weight=1, uniform="commands")
    groups = [
        ("Movement", [("Stop", "000"), ("Power On", "001"),
                      ("Forward", "010"), ("Backward", "011")]),
        ("Direction", [("Turn Left", "100"), ("Turn Right", "101")]),
        ("Arm", [("Raise Arm", "110"), ("Lower Arm", "111")]),
    ]
    for group_number, (group_name, commands) in enumerate(groups):
        row = group_number * 2
        tk.Label(commands_frame, text=group_name, anchor="w").grid(
            row=row, column=0, columnspan=4, padx=6, pady=(5, 2), sticky="ew"
        )
        for column, (label, opcode) in enumerate(commands):
            button = tk.Button(
                commands_frame, text=f"{label} ({opcode})", width=16,
                command=lambda code=opcode, name=label: command_clicked(code, name),
            )
            button.grid(row=row + 1, column=column, padx=6, pady=5, sticky="ew")
            command_buttons.append(button)

    status_frame = tk.LabelFrame(root, text="Status", padx=12, pady=10)
    status_frame.grid(row=2, column=0, padx=14, pady=(6, 12), sticky="ew")
    status_frame.columnconfigure(1, weight=1)
    tk.Label(status_frame, text="Last command:").grid(row=0, column=0, padx=6, pady=5, sticky="w")
    tk.Label(status_frame, textvariable=last_command_var, anchor="w").grid(
        row=0, column=1, padx=6, pady=5, sticky="ew"
    )
    tk.Label(status_frame, text="Server response:").grid(row=1, column=0, padx=6, pady=5, sticky="w")
    tk.Label(status_frame, textvariable=response_var, anchor="w", wraplength=550).grid(
        row=1, column=1, padx=6, pady=5, sticky="ew"
    )

    set_controls()
    root.protocol("WM_DELETE_WINDOW", close_clicked)
    root.after(100, update_gui)


if __name__ == "__main__":
    window = tk.Tk()
    build_gui(window)
    window.mainloop()
