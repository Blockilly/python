import socket
import threading
import queue
import tkinter as tk
from tkinter import scrolledtext


# Server settings
HOST = '127.0.0.1'
PORT = 65432

# Create a bounded buffer with a maximum size of 10
buffer = queue.Queue(maxsize=10)

# Queues used to send messages from the threads to Tkinter
marge_messages = queue.Queue()
homer_messages = queue.Queue()


# Function to send cookies to the client
def send_cookies(conn):
    for i in range(10):
        cookie = f'Cookie {i + 1}'

        buffer.put(cookie)
        conn.sendall(cookie.encode())

        # Send the message to the GUI queue
        marge_messages.put(f'Sent: {cookie}')

        # Wait one second between cookies
        threading.Event().wait(1)

    conn.close()


# Server function
def Marge():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, PORT))
        s.listen(1)

        marge_messages.put(
            f'Server (Marge) listening on {HOST}:{PORT}'
        )

        conn, addr = s.accept()

        marge_messages.put(
            f'Connected by {addr}'
        )

        send_cookies(conn)

    marge_messages.put('Server closed')


# Client function
def Homer():
    # Give the server a moment to start
    threading.Event().wait(0.5)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((HOST, PORT))

        homer_messages.put(
            f'Connected to server (Marge) at {HOST}:{PORT}'
        )

        while True:
            data = s.recv(1024)

            if not data:
                break

            homer_messages.put(
                f'Received: {data.decode()}'
            )

    homer_messages.put('Connection closed')


# Start Marge and Homer on separate threads
def start():
    # Prevent Start from being clicked more than once
    start_button.config(state='disabled')

    marge_output.delete('1.0', tk.END)
    homer_output.delete('1.0', tk.END)

    server_thread = threading.Thread(target=Marge)
    client_thread = threading.Thread(target=Homer)

    server_thread.start()
    client_thread.start()


# Check the message queues and update the GUI
def update_gui():
    while not marge_messages.empty():
        message = marge_messages.get()

        marge_output.insert(
            tk.END,
            message + '\n'
        )

        marge_output.see(tk.END)

    while not homer_messages.empty():
        message = homer_messages.get()

        homer_output.insert(
            tk.END,
            message + '\n'
        )

        homer_output.see(tk.END)

    # Check again in 100 milliseconds
    root.after(100, update_gui)


# -------------------------------------------------
# Create the GUI
# -------------------------------------------------

root = tk.Tk()
root.title('Marge and Homer Socket Demo')
root.geometry('800x450')


# Allow the two columns to resize with the window
root.columnconfigure(0, weight=1)
root.columnconfigure(1, weight=1)

root.rowconfigure(1, weight=1)


# Start button
start_button = tk.Button(
    root,
    text='Start',
    command=start,
    width=12,
    font=('Arial', 12)
)

start_button.grid(
    row=0,
    column=0,
    columnspan=2,
    pady=10
)


# -------------------------------------------------
# Marge Server
# -------------------------------------------------

marge_frame = tk.LabelFrame(
    root,
    text='Marge - Server'
)

marge_frame.grid(
    row=1,
    column=0,
    sticky='nsew',
    padx=(10, 5),
    pady=(0, 10)
)

marge_frame.rowconfigure(0, weight=1)
marge_frame.columnconfigure(0, weight=1)


marge_output = scrolledtext.ScrolledText(
    marge_frame,
    width=40,
    height=20,
    bg='#ffdede'   
)

marge_output.grid(
    row=0,
    column=0,
    sticky='nsew',
    padx=5,
    pady=5
)


# -------------------------------------------------
# Homer Client
# -------------------------------------------------

homer_frame = tk.LabelFrame(
    root,
    text='Homer - Client'
)

homer_frame.grid(
    row=1,
    column=1,
    sticky='nsew',
    padx=(5, 10),
    pady=(0, 10)
)

homer_frame.rowconfigure(0, weight=1)
homer_frame.columnconfigure(0, weight=1)


homer_output = scrolledtext.ScrolledText(
    homer_frame,
    width=40,
    height=20,
    bg='#ddffdd'
)

homer_output.grid(
    row=0,
    column=0,
    sticky='nsew',
    padx=5,
    pady=5
)


# Begin checking the queues
update_gui()


# Start Tkinter
root.mainloop()