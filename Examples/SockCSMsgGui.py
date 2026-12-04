import socket
import threading
import queue
import tkinter as tk
from tkinter import scrolledtext


# Server settings
HOST = '127.0.0.1'
PORT = 5000

# Queues used to safely pass messages to Tkinter
server_messages = queue.Queue()
client_messages = queue.Queue()

# Sockets used by the Send buttons
server_connection = None
client_socket = None


# -------------------------------------------------
# Server - Marge
# -------------------------------------------------

def Server0():
    global server_connection

    server_socket = socket.socket()
    server_socket.bind((HOST, PORT))
    server_socket.listen(1)

    server_messages.put('Marge waiting for Homer...\n')

    server_connection, addr = server_socket.accept()

    server_messages.put(
        f'Homer connected from {addr}\n\n'
    )

    try:
        # Wait for messages from Homer
        while True:
            data = server_connection.recv(1024)

            if not data:
                break

            message = data.decode()

            server_messages.put(
                f'Homer: {message}\n'
            )

    except OSError:
        pass

    finally:
        server_connection.close()
        server_socket.close()


# -------------------------------------------------
# Client - Homer
# -------------------------------------------------

def Client0():
    global client_socket

    # Give Marge time to start listening
    threading.Event().wait(0.5)

    client_socket = socket.socket()
    client_socket.connect((HOST, PORT))

    client_messages.put(
        'Connected to Marge\n\n'
    )

    try:
        # Wait for messages from Marge
        while True:
            data = client_socket.recv(1024)

            if not data:
                break

            message = data.decode()

            client_messages.put(
                f'Marge: {message}\n'
            )

    except OSError:
        pass

    finally:
        client_socket.close()


# -------------------------------------------------
# Start Server and Client
# -------------------------------------------------

def start():

    start_button.config(state='disabled')

    marge_entry.config(state='normal')
    homer_entry.config(state='normal')

    marge_send_button.config(state='normal')
    homer_send_button.config(state='normal')

    marge_output.delete('1.0', tk.END)
    homer_output.delete('1.0', tk.END)

    server_thread = threading.Thread(
        target=Server0,
        daemon=True
    )

    client_thread = threading.Thread(
        target=Client0,
        daemon=True
    )

    server_thread.start()
    client_thread.start()

    marge_entry.focus()


# -------------------------------------------------
# Marge Sends Message
# -------------------------------------------------

def marge_send():

    message = marge_entry.get().strip()

    if not message:
        return

    if server_connection is not None:

        server_connection.sendall(
            message.encode()
        )

        # Show Marge's own outgoing message
        server_messages.put(
            f'Marge: {message}\n'
        )

        marge_entry.delete(0, tk.END)


# -------------------------------------------------
# Homer Sends Message
# -------------------------------------------------

def homer_send():

    message = homer_entry.get().strip()

    if not message:
        return

    if client_socket is not None:

        client_socket.sendall(
            message.encode()
        )

        # Show Homer's own outgoing message
        client_messages.put(
            f'Homer: {message}\n'
        )

        homer_entry.delete(0, tk.END)


# -------------------------------------------------
# Update GUI
# -------------------------------------------------

def update_gui():

    while not server_messages.empty():

        message = server_messages.get()

        marge_output.insert(
            tk.END,
            message
        )

        marge_output.see(tk.END)

    while not client_messages.empty():

        message = client_messages.get()

        homer_output.insert(
            tk.END,
            message
        )

        homer_output.see(tk.END)

    root.after(100, update_gui)


# -------------------------------------------------
# Create GUI
# -------------------------------------------------

root = tk.Tk()

root.title('Two-Way Socket Messaging')
root.geometry('850x550')

root.columnconfigure(0, weight=1)
root.columnconfigure(1, weight=1)

root.rowconfigure(1, weight=1)


# -------------------------------------------------
# Start Button
# -------------------------------------------------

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
# Marge - Server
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

marge_frame.columnconfigure(0, weight=1)
marge_frame.rowconfigure(0, weight=1)


# Marge message display
marge_output = scrolledtext.ScrolledText(
    marge_frame,
    width=40,
    height=20,
    bg='#ffdede'
)

marge_output.grid(
    row=0,
    column=0,
    columnspan=2,
    sticky='nsew',
    padx=5,
    pady=5
)


# Marge message entry
marge_entry = tk.Entry(
    marge_frame,
    font=('Arial', 12),
    state='disabled'
)

marge_entry.grid(
    row=1,
    column=0,
    sticky='ew',
    padx=(5, 5),
    pady=(0, 5)
)


# Marge Send button
marge_send_button = tk.Button(
    marge_frame,
    text='Send',
    command=marge_send,
    width=10,
    state='disabled'
)

marge_send_button.grid(
    row=1,
    column=1,
    padx=(0, 5),
    pady=(0, 5)
)


# Press Enter to send
marge_entry.bind(
    '<Return>',
    lambda event: marge_send()
)


# -------------------------------------------------
# Homer - Client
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

homer_frame.columnconfigure(0, weight=1)
homer_frame.rowconfigure(0, weight=1)


# Homer message display
homer_output = scrolledtext.ScrolledText(
    homer_frame,
    width=40,
    height=20,
    bg='#ddffdd'
)

homer_output.grid(
    row=0,
    column=0,
    columnspan=2,
    sticky='nsew',
    padx=5,
    pady=5
)


# Homer message entry
homer_entry = tk.Entry(
    homer_frame,
    font=('Arial', 12),
    state='disabled'
)

homer_entry.grid(
    row=1,
    column=0,
    sticky='ew',
    padx=(5, 5),
    pady=(0, 5)
)


# Homer Send button
homer_send_button = tk.Button(
    homer_frame,
    text='Send',
    command=homer_send,
    width=10,
    state='disabled'
)

homer_send_button.grid(
    row=1,
    column=1,
    padx=(0, 5),
    pady=(0, 5)
)


# Press Enter to send
homer_entry.bind(
    '<Return>',
    lambda event: homer_send()
)


# -------------------------------------------------
# Begin checking the GUI queues
# -------------------------------------------------

update_gui()


# -------------------------------------------------
# Start Tkinter
# -------------------------------------------------

root.mainloop()