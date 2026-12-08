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
        # Added for the final's timeout rule; the course socket examples have
        # no timeout. connect() and recv() raise socket.timeout after 4 s:
        # https://docs.python.org/3/library/socket.html#socket.socket.settimeout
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


class RobotGUI:
    """Build the three required areas and poll worker results on Tk's thread."""

    def __init__(self, root):
        # Threading.ipynb, CompositeGUI: keep the GUI in a class that holds the
        # root and its widgets; busy works like CompositeGUI's running flag.
        self.root = root
        self.client = RobotClient()
        self.results = queue.Queue()
        self.busy = False
        self.command_buttons = []

        root.title("Robot Controller - CIS 41B Final")
        # Tkinter.ipynb, TkinterShowcase.__init__: use one readable font throughout.
        root.option_add("*Font", ("Arial", 12))
        root.geometry("820x620")
        root.minsize(800, 600)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        self.host_var = tk.StringVar(value="127.0.0.1")
        self.port_var = tk.StringVar(value="5000")
        self.connection_var = tk.StringVar(value="Disconnected")
        self.last_command_var = tk.StringVar(value="None")
        self.response_var = tk.StringVar(value="No response yet")

        # Sockets.ipynb's Marge/Homer frames use LabelFrame + grid. Replace those
        # two logs with the final's Connection, Commands, and Status areas.
        connection_frame = tk.LabelFrame(root, text="Connection", padx=12, pady=10)
        connection_frame.grid(row=0, column=0, padx=14, pady=(12, 6), sticky="ew")
        connection_frame.columnconfigure(1, weight=1)
        tk.Label(connection_frame, text="Server IP").grid(row=0, column=0, padx=6, pady=5)
        tk.Entry(connection_frame, textvariable=self.host_var, width=20).grid(
            row=0, column=1, padx=6, pady=5, sticky="ew"
        )
        tk.Label(connection_frame, text="Port").grid(row=0, column=2, padx=6, pady=5)
        tk.Entry(connection_frame, textvariable=self.port_var, width=7).grid(
            row=0, column=3, padx=6, pady=5
        )
        self.connect_button = tk.Button(connection_frame, text="Connect", width=16,
                                        command=self.connect_clicked)
        self.connect_button.grid(row=0, column=4, padx=6, pady=5)
        tk.Label(connection_frame, textvariable=self.connection_var, anchor="w",
                 wraplength=680).grid(row=1, column=0, columnspan=5, padx=6, pady=5, sticky="ew")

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
                    command=lambda code=opcode, name=label: self.command_clicked(code, name),
                )
                button.grid(row=row + 1, column=column, padx=6, pady=5, sticky="ew")
                self.command_buttons.append(button)

        status_frame = tk.LabelFrame(root, text="Status", padx=12, pady=10)
        status_frame.grid(row=2, column=0, padx=14, pady=(6, 12), sticky="ew")
        status_frame.columnconfigure(1, weight=1)
        tk.Label(status_frame, text="Last command:").grid(row=0, column=0, padx=6, pady=5, sticky="w")
        tk.Label(status_frame, textvariable=self.last_command_var, anchor="w").grid(
            row=0, column=1, padx=6, pady=5, sticky="ew"
        )
        tk.Label(status_frame, text="Server response:").grid(row=1, column=0, padx=6, pady=5, sticky="w")
        tk.Label(status_frame, textvariable=self.response_var, anchor="w", wraplength=550).grid(
            row=1, column=1, padx=6, pady=5, sticky="ew"
        )

        self.set_controls()
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self.update_gui)

    def set_controls(self):
        # One request at a time keeps two workers from reading the same socket.
        self.connect_button.config(state="disabled" if self.busy else "normal")
        enabled = self.client.connection is not None and not self.busy
        for button in self.command_buttons:
            button.config(state="normal" if enabled else "disabled")

    def start_worker(self, target, *arguments):
        # Sockets.ipynb, "Sending a Message": homer_send() calls sendall() in
        # the button callback. Here connect/send/recv run on a worker thread
        # instead, because the final does not allow blocking Tkinter callbacks.
        self.busy = True
        self.set_controls()
        threading.Thread(target=target, args=arguments, daemon=True).start()

    def connect_clicked(self):
        # The range check is needed: connect() raises OverflowError, not
        # OSError, for a port above 65535, so the worker would not report it.
        try:
            port = int(self.port_var.get())
            if not 1 <= port <= 65535:
                raise ValueError
        except ValueError:
            self.connection_var.set("Enter a port from 1 to 65535.")
            return
        self.connection_var.set("Connecting...")
        self.start_worker(self.connect_worker, self.host_var.get().strip(), port)

    def command_clicked(self, opcode, label):
        self.last_command_var.set(f"{opcode} - {label}")
        self.response_var.set("Waiting for server...")
        self.start_worker(self.send_worker, opcode)

    def connect_worker(self, host, port):
        try:
            self.results.put(("connection", self.client.connect(host, port)))
        except socket.timeout:
            self.results.put(("connection", "Connection timed out."))
        except (OSError, UnicodeError) as error:
            self.results.put(("connection", f"Connection error: {error}"))

    def send_worker(self, opcode):
        try:
            self.results.put(("response", self.client.send_command(opcode)))
        except socket.timeout:
            self.results.put(("response", "No response in time. Reconnect to try again."))
        except (OSError, UnicodeError) as error:
            self.results.put(("response", f"Connection error: {error}"))

    def update_gui(self):
        # Sockets.ipynb, "Two-Way Socket Messages", update_gui(): workers put
        # results in a queue; only this main-thread callback changes the display.
        while not self.results.empty():
            area, message = self.results.get()
            if area == "connection":
                self.connection_var.set(message)
            else:
                self.response_var.set(message)
                if self.client.connection is None:
                    self.connection_var.set("Disconnected")
            self.busy = False
            self.set_controls()
        self.root.after(100, self.update_gui)

    def close(self):
        # close() does not block, so it can run here before the window closes.
        self.client.close()
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    app = RobotGUI(window)
    window.mainloop()
