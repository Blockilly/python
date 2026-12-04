import socket
import threading
import queue
import os
import tkinter as tk
from tkinter import scrolledtext, filedialog


# Server settings
HOST = '127.0.0.1'
PORT = 5000

# Queues used to send messages from the threads to Tkinter
server_messages = queue.Queue()
client_messages = queue.Queue()

# Selected file
selected_file = ''


# -------------------------------------------------
# Server
# -------------------------------------------------

def Server1():
    server_socket = socket.socket()
    server_socket.bind((HOST, PORT))
    server_socket.listen(1)

    server_messages.put(
        f'Server listening on {HOST}:{PORT}'
    )

    conn, addr = server_socket.accept()

    server_messages.put(
        f'Connection from: {addr}'
    )

    try:
        # Receive the requested file name
        file_name = conn.recv(1024).decode()

        server_messages.put(
            f'Requested file: {os.path.basename(file_name)}'
        )

        try:
            with open(file_name, 'rb') as file:

                server_messages.put(
                    f'Sending file: {os.path.basename(file_name)}'
                )

                while True:
                    bytes_read = file.read(16)

                    if not bytes_read:
                        break

                    conn.sendall(bytes_read)

            server_messages.put(
                'File transfer complete'
            )

        except FileNotFoundError:

            message = 'File not found'

            server_messages.put(message)
            conn.sendall(message.encode())

    finally:
        conn.close()
        server_socket.close()


# -------------------------------------------------
# Client
# -------------------------------------------------

def Client1(file_name):

    # Give the server a moment to start
    threading.Event().wait(0.5)

    client_socket = socket.socket()
    client_socket.connect((HOST, PORT))

    try:
        # Send the selected file name to the server
        client_socket.sendall(file_name.encode())

        # Receive the file in 16-byte chunks
        while True:
            data = client_socket.recv(16)

            if not data:
                break

            client_messages.put(
                data.decode(errors='replace')
            )

    finally:
        client_socket.close()


# -------------------------------------------------
# Start Server
# -------------------------------------------------

def start():

    start_button.config(state='disabled')
    select_button.config(state='normal')

    server_output.delete('1.0', tk.END)
    client_output.delete('1.0', tk.END)

    server_thread = threading.Thread(
        target=Server1,
        daemon=True
    )

    server_thread.start()


# -------------------------------------------------
# Select File
# -------------------------------------------------

def select_file():

    global selected_file

    selected_file = filedialog.askopenfilename(
        title='Select a file to transfer',
        filetypes=[
            ('Text files', '*.txt'),
            ('Python files', '*.py'),
            ('Json files', '*.json'),
            ('All files', '*.*')
        ]
    )

    if selected_file:

        file_name_label.config(
            text=os.path.basename(selected_file)
        )

        retrieve_button.config(state='normal')


# -------------------------------------------------
# Retrieve File
# -------------------------------------------------

def retrieve_file():

    if not selected_file:
        return

    retrieve_button.config(state='disabled')
    select_button.config(state='disabled')

    client_output.delete('1.0', tk.END)

    client_thread = threading.Thread(
        target=Client1,
        args=(selected_file,),
        daemon=True
    )

    client_thread.start()


# -------------------------------------------------
# Update GUI
# -------------------------------------------------

def update_gui():

    while not server_messages.empty():

        message = server_messages.get()

        server_output.insert(
            tk.END,
            message + '\n'
        )

        server_output.see(tk.END)

    while not client_messages.empty():

        message = client_messages.get()

        client_output.insert(
            tk.END,
            message
        )

        client_output.see(tk.END)

    root.after(100, update_gui)


# -------------------------------------------------
# Create GUI
# -------------------------------------------------

root = tk.Tk()

root.title('Socket File Transfer Demo')
root.geometry('850x500')

root.columnconfigure(0, weight=1)
root.columnconfigure(1, weight=1)

root.rowconfigure(2, weight=1)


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
# File Selection
# -------------------------------------------------

file_frame = tk.Frame(root)

file_frame.grid(
    row=1,
    column=0,
    columnspan=2,
    sticky='ew',
    padx=10,
    pady=(0, 10)
)

file_frame.columnconfigure(1, weight=1)


select_button = tk.Button(
    file_frame,
    text='Select File',
    command=select_file,
    width=12,
    state='disabled'
)

select_button.grid(
    row=0,
    column=0,
    padx=(0, 10)
)


file_name_label = tk.Label(
    file_frame,
    text='No file selected',
    anchor='w',
    relief='sunken'
)

file_name_label.grid(
    row=0,
    column=1,
    sticky='ew',
    padx=(0, 10)
)


retrieve_button = tk.Button(
    file_frame,
    text='Retrieve File',
    command=retrieve_file,
    width=12,
    state='disabled'
)

retrieve_button.grid(
    row=0,
    column=2
)


# -------------------------------------------------
# Server Pane
# -------------------------------------------------

server_frame = tk.LabelFrame(
    root,
    text='Server - Sent File'
)

server_frame.grid(
    row=2,
    column=0,
    sticky='nsew',
    padx=(10, 5),
    pady=(0, 10)
)

server_frame.rowconfigure(0, weight=1)
server_frame.columnconfigure(0, weight=1)


server_output = scrolledtext.ScrolledText(
    server_frame,
    width=40,
    height=20,
    bg='#ffdede'
)

server_output.grid(
    row=0,
    column=0,
    sticky='nsew',
    padx=5,
    pady=5
)


# -------------------------------------------------
# Client Pane
# -------------------------------------------------

client_frame = tk.LabelFrame(
    root,
    text='Client - Received File'
)

client_frame.grid(
    row=2,
    column=1,
    sticky='nsew',
    padx=(5, 10),
    pady=(0, 10)
)

client_frame.rowconfigure(0, weight=1)
client_frame.columnconfigure(0, weight=1)


client_output = scrolledtext.ScrolledText(
    client_frame,
    width=40,
    height=20,
    bg='#ddffdd'
)

client_output.grid(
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