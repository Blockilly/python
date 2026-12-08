"""CIS 41B Final - threaded robot server. Dongren Shi."""

import socket
import threading

from database import get_action_for_opcode, setup_database


# The final's "Example Response" column. The database stores the action
# (Part A's table); this turns that action into the status sent back.
RESPONSES = {
    "Stop": "Robot stopping",
    "Power On": "Robot powering on",
    "Move Forward": "Robot moving forward",
    "Move Backward": "Robot moving backward",
    "Turn Left": "Robot turning left",
    "Turn Right": "Robot turning right",
    "Raise Arm": "Robot raising arm",
    "Lower Arm": "Robot lowering arm",
}


class RobotServer:
    """Accept clients and look up their commands in SQLite."""

    def __init__(self, host="127.0.0.1", port=5000):
        self.host = host
        self.port = port
        self.server_socket = None
        self.running = False
        self.threads = []

    def __str__(self):
        state = "running" if self.running else "stopped"
        return f"RobotServer({self.host}:{self.port}, {state})"

    def start(self):
        # Sockets.ipynb, "Two-Way Socket Messages", server(): keep bind/listen/
        # accept, but place the socket state in the class required by this final.
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            # Added so the server can be restarted right after stopping it;
            # otherwise bind() fails while the old port is still in TIME_WAIT.
            # From the SO_REUSEADDR example in the Python socket documentation:
            # https://docs.python.org/3/library/socket.html#example
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            # No backlog of 1 as in the notebook: several clients may connect.
            self.server_socket.listen()
            # Added: accept() waits at most 0.5 s, so the loop rechecks running.
            # It also lets Ctrl+C stop the server on Windows, where a blocking
            # socket call holds back Ctrl+C (https://bugs.python.org/issue41437).
            # https://docs.python.org/3/library/socket.html#socket.socket.settimeout
            self.server_socket.settimeout(0.5)
            self.running = True
            print(f"{self} - press Ctrl+C to stop.")
            while self.running:
                try:
                    connection, address = self.server_socket.accept()
                except socket.timeout:
                    continue
                # Threading.ipynb, BasicQueueTechnique.start(): keep Thread's
                # target/start pattern; args passes this client's socket.
                # A separate handler lets the main loop accept other clients.
                thread = threading.Thread(
                    target=self.handle_client,
                    args=(connection, address),
                    daemon=True,
                )
                self.threads.append(thread)
                thread.start()
        except KeyboardInterrupt:
            print("Stopping server...")
        except OSError as error:
            print(f"Server socket closed or unavailable: {error}")
        finally:
            self.stop()

    def handle_client(self, connection, address):
        print(f"Connected: {address}")
        pending = b""
        try:
            # Same timeout idea as accept(): recv() wakes every 0.5 s, so this
            # handler sees running=False and stop() can close its socket.
            connection.settimeout(0.5)
            while self.running:
                try:
                    data = connection.recv(1024)
                except socket.timeout:
                    continue
                if not data:
                    break
                # Sockets.ipynb, "Message Framing": collect bytes until a
                # newline; one recv() may contain part of a command or several.
                pending += data
                while b"\n" in pending:
                    message, pending = pending.split(b"\n", 1)
                    opcode = message.decode("utf-8", errors="replace")
                    action = None
                    # The final's rule: only exactly three characters are looked up.
                    if len(opcode) == 3:
                        action = get_action_for_opcode(opcode)
                    response = RESPONSES.get(action, "Invalid command")
                    print(f"{address}: opcode={opcode!r}, action={action!r}, {response}")
                    connection.sendall((response + "\n").encode("utf-8"))
        except OSError as error:
            if self.running:
                print(f"Client connection ended: {address}: {error}")
        finally:
            connection.close()
            print(f"Disconnected: {address}")

    def stop(self):
        self.running = False
        if self.server_socket is not None:
            self.server_socket.close()
            self.server_socket = None
        # Wait for each handler to leave its loop and close its socket.
        for thread in self.threads:
            thread.join()
        self.threads.clear()


if __name__ == "__main__":
    if setup_database():
        RobotServer().start()
