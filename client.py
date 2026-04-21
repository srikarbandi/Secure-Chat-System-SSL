import socket
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext, filedialog
import ssl
from protocol import make_message, parse_message
from file_utils import encode_file_to_base64, save_base64_file

HOST = "10.20.203.20"
PORT = 5000

context = ssl.create_default_context()
context.check_hostname = False
context.verify_mode = ssl.CERT_NONE

raw_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client_socket = context.wrap_socket(raw_socket, server_hostname=HOST)

class ChatApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Secure Multi Room Chat")
        self.root.geometry("700x550")

        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.room_var = tk.StringVar()
        self.message_var = tk.StringVar()
        self.logged_in = False

        self.build_login_screen()
        self.connect_to_server()

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def build_login_screen(self):
        self.clear_window()

        tk.Label(self.root, text="Username", font=("Arial", 12)).pack(pady=10)
        tk.Entry(self.root, textvariable=self.username_var, width=30).pack(pady=5)

        tk.Label(self.root, text="Password", font=("Arial", 12)).pack(pady=10)
        tk.Entry(self.root, textvariable=self.password_var, show="*", width=30).pack(pady=5)

        tk.Button(self.root, text="Register", width=20, command=self.register_user).pack(pady=10)
        tk.Button(self.root, text="Login", width=20, command=self.login_user).pack(pady=10)

        self.status_label = tk.Label(self.root, text="", fg="blue", font=("Arial", 11))
        self.status_label.pack(pady=10)

    def build_chat_screen(self):
        self.clear_window()

        top_frame = tk.Frame(self.root)
        top_frame.pack(pady=10)

        tk.Label(top_frame, text="Room").grid(row=0, column=0, padx=5)
        tk.Entry(top_frame, textvariable=self.room_var, width=20).grid(row=0, column=1, padx=5)
        tk.Button(top_frame, text="Join Room", command=self.join_room).grid(row=0, column=2, padx=5)
        tk.Button(top_frame, text="List Rooms", command=self.list_rooms).grid(row=0, column=3, padx=5)

        self.chat_box = scrolledtext.ScrolledText(self.root, width=80, height=22, state="disabled")
        self.chat_box.pack(pady=10)

        bottom_frame = tk.Frame(self.root)
        bottom_frame.pack(pady=10)

        tk.Entry(bottom_frame, textvariable=self.message_var, width=40).grid(row=0, column=0, padx=5)
        tk.Button(bottom_frame, text="Send", width=10, command=self.send_message).grid(row=0, column=1, padx=5)
        tk.Button(bottom_frame, text="Send File", width=10, command=self.send_file).grid(row=0, column=2, padx=5)
        tk.Button(bottom_frame, text="Logout", width=10, command=self.logout_user).grid(row=0, column=3, padx=5)

    def connect_to_server(self):
        try:
            client_socket.connect((HOST, PORT))
            threading.Thread(target=self.receive_messages, daemon=True).start()
        except Exception as e:
            messagebox.showerror("Connection Error", str(e))

    def register_user(self):
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()

        if not username or not password:
            self.status_label.config(text="Enter username and password")
            return

        client_socket.send(make_message("auth", {
            "action": "register",
            "username": username,
            "password": password
        }))

    def login_user(self):
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()

        if not username or not password:
            self.status_label.config(text="Enter username and password")
            return

        client_socket.send(make_message("auth", {
            "action": "login",
            "username": username,
            "password": password
        }))

    def join_room(self):
        room = self.room_var.get().strip()
        if not room:
            messagebox.showwarning("Room", "Enter room name")
            return

        client_socket.send(make_message("join_room", {"room": room}))

    def list_rooms(self):
        client_socket.send(make_message("list_rooms", {}))

    def send_message(self):
        msg = self.message_var.get().strip()
        if not msg:
            return

        client_socket.send(make_message("chat", {"message": msg}))
        self.message_var.set("")

    def send_file(self):
        path = filedialog.askopenfilename()
        if not path:
            return

        filename, data = encode_file_to_base64(path)
        if not filename or not data:
            messagebox.showerror("File Error", "Could not read file")
            return

        client_socket.send(make_message("file", {
            "filename": filename,
            "filedata": data
        }))

        self.append_chat(f"[FILE SENT] {filename}")

    def logout_user(self):
        try:
            client_socket.send(make_message("logout", {}))
        except:
            pass
        self.root.destroy()

    def append_chat(self, text):
        self.chat_box.config(state="normal")
        self.chat_box.insert(tk.END, text + "\n")
        self.chat_box.config(state="disabled")
        self.chat_box.see(tk.END)

    def receive_messages(self):
        while True:
            try:
                data = client_socket.recv(65536)
                if not data:
                    break

                message = parse_message(data)
                if not message:
                    continue

                msg_type = message.get("type")
                msg_data = message.get("data")

                if msg_type == "info":
                    if self.logged_in:
                        self.root.after(0, lambda m=msg_data: self.append_chat(f"[INFO] {m}"))
                    else:
                        self.root.after(0, lambda m=msg_data: self.status_label.config(text=m))

                elif msg_type == "error":
                    if self.logged_in:
                        self.root.after(0, lambda m=msg_data: self.append_chat(f"[ERROR] {m}"))
                    else:
                        self.root.after(0, lambda m=msg_data: self.status_label.config(text=m))

                elif msg_type == "auth":
                    self.root.after(0, lambda m=msg_data["message"]: self.status_label.config(text=m))
                    if msg_data["success"]:
                        self.logged_in = True
                        self.root.after(200, self.build_chat_screen)

                elif msg_type == "join_room":
                    self.root.after(0, lambda r=msg_data["room"]: self.append_chat(f"[ROOM] Joined room: {r}"))

                elif msg_type == "room_list":
                    self.root.after(0, lambda r=msg_data: self.append_chat("[ROOMS] " + ", ".join(r)))

                elif msg_type == "chat":
                    sender = msg_data["sender"]
                    text = msg_data["message"]
                    self.root.after(0, lambda s=sender, t=text: self.append_chat(f"[{s}] {t}"))

                elif msg_type == "file":
                    sender = msg_data["sender"]
                    filename = msg_data["filename"]
                    filedata = msg_data["filedata"]
                    saved_path = save_base64_file(filename, filedata, "downloads")
                    self.root.after(0, lambda s=sender, f=filename, p=saved_path: self.append_chat(f"[FILE] {s} sent {f} -> saved to {p}"))

            except:
                break

root = tk.Tk()
app = ChatApp(root)
root.mainloop()