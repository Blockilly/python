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

# Selected binary file
selected_file = ''


# -------------------------------------------------
# Server
# -------------------------------------------------

def Server2():
    server_socket = socket.socket()
    server_socket.bind((HOST, PORT))
    server_socket.listen(1)

    server_messages.put(
        f'Server listening on {HOST}:{PORT}\n'
    )

    conn, addr = server_socket.accept()

    server_messages.put(
        f'Connection from: {addr}\n'
    )

    try:
        # Receive the requested file name
        file_name = conn.recv(1024).decode()

        server_messages.put(
            f'Sending: {os.path.basename(file_name)}\n\n'
        )

        try:
            buffer_number = 1

            # Open the image as a binary file
            with open(file_name, 'rb') as file:

                while True:
                    bytes_read = file.read(1024)

                    if not bytes_read:
                        break

                    # Add this buffer to the display queue
                    server_messages.put(
                        f'Buffer {buffer_number}\n'
                        f'{bytes_read}\n\n'
                    )

                    # Send the binary buffer
                    conn.sendall(bytes_read)

                    buffer_number += 1

            server_messages.put(
                'File transfer complete\n'
            )

        except FileNotFoundError:

            server_messages.put(
                'File not found\n'
            )

    finally:
        conn.close()
        server_socket.close()


# -------------------------------------------------
# Client
# -------------------------------------------------

def Client2(file_name):

    # Give the server a moment to start
    threading.Event().wait(0.5)

    client_socket = socket.socket()
    client_socket.connect((HOST, PORT))

    try:
        # Send the requested file name
        client_socket.sendall(file_name.encode())

        # Create the received filename
        received_file = os.path.join(
            os.path.dirname(file_name),
            'received_' + os.path.basename(file_name)
        )

        buffer_number = 1

        # Open the destination file in binary write mode
        with open(received_file, 'wb') as file:

            while True:
                data = client_socket.recv(1024)

                if not data:
                    break

                # Write the received binary data
                file.write(data)

                # Add this buffer to the display queue
                client_messages.put(
                    f'Buffer {buffer_number}\n'
                    f'{data}\n\n'
                )

                buffer_number += 1

        client_messages.put(
            f'File transfer complete\n\n'
            f'Saved as:\n'
            f'{os.path.basename(received_file)}\n'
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
        target=Server2,
        daemon=True
    )

    server_thread.start()


# -------------------------------------------------
# Select Image
# -------------------------------------------------

def select_file():

    global selected_file

    selected_file = filedialog.askopenfilename(
        title='Select an image to transfer',
        filetypes=[
            ('Image files', '*.png *.jpg *.jpeg *.gif'),
            ('PNG files', '*.png'),
            ('JPEG files', '*.jpg *.jpeg'),
            ('GIF files', '*.gif'),
            ('All files', '*.*')
        ]
    )

    if selected_file:

        file_name_label.config(
            text=os.path.basename(selected_file)
        )

        retrieve_button.config(state='normal')


# -------------------------------------------------
# Retrieve Image
# -------------------------------------------------

def retrieve_file():

    if not selected_file:
        return

    retrieve_button.config(state='disabled')
    select_button.config(state='disabled')

    client_output.delete('1.0', tk.END)

    client_thread = threading.Thread(
        target=Client2,
        args=(selected_file,),
        daemon=True
    )

    client_thread.start()


# -------------------------------------------------
# Update GUI
# -------------------------------------------------

def update_gui():

    # Display ONE server buffer at a time
    if not server_messages.empty():

        message = server_messages.get()

        server_output.insert(
            tk.END,
            message
        )

        server_output.see(tk.END)

    # Display ONE client buffer at a time
    if not client_messages.empty():

        message = client_messages.get()

        client_output.insert(
            tk.END,
            message
        )

        client_output.see(tk.END)

    # Wait before displaying the next buffers
    root.after(250, update_gui)


# -------------------------------------------------
# Create GUI
# -------------------------------------------------

root = tk.Tk()

root.title('Socket Binary File Transfer Demo')
root.geometry('950x550')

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
    text='Select Image',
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
    text='No image selected',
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
    text='Retrieve Image',
    command=retrieve_file,
    width=14,
    state='disabled'
)

retrieve_button.grid(
    row=0,
    column=2
)


# -------------------------------------------------
# Sent Binary Data
# -------------------------------------------------

server_frame = tk.LabelFrame(
    root,
    text='Server - Sent Binary Data'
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
    width=50,
    height=25,
    bg='#ffdede',
    wrap=tk.WORD
)

server_output.grid(
    row=0,
    column=0,
    sticky='nsew',
    padx=5,
    pady=5
)


# -------------------------------------------------
# Received Binary Data
# -------------------------------------------------

client_frame = tk.LabelFrame(
    root,
    text='Client - Received Binary Data'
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
    width=50,
    height=25,
    bg='#ddffdd',
    wrap=tk.WORD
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