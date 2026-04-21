import socket
import threading
import ssl
from database import register_user, authenticate_user
from protocol import make_message, parse_message
from file_utils import save_base64_file

HOST = "0.0.0.0"
PORT = 5000

clients = {}
client_rooms = {}
rooms = {"general": []}
lock = threading.Lock()

def send_to_client(client_socket, msg_type, data):
    try:
        client_socket.send(make_message(msg_type, data))
    except:
        pass

def broadcast_room(room_name, msg_type, data, exclude_socket=None):
    with lock:
        if room_name not in rooms:
            return

        dead_clients = []
        for client_socket in rooms[room_name]:
            if client_socket != exclude_socket:
                try:
                    client_socket.send(make_message(msg_type, data))
                except:
                    dead_clients.append(client_socket)

        for dead in dead_clients:
            if dead in rooms[room_name]:
                rooms[room_name].remove(dead)
            if dead in clients:
                del clients[dead]
            if dead in client_rooms:
                del client_rooms[dead]

def remove_client(client_socket):
    with lock:
        user_data = clients.get(client_socket)
        room = client_rooms.get(client_socket)

        if user_data:
            username = user_data["username"]
            print(f"[DISCONNECT] User '{username}' disconnected")

        if room and room in rooms and client_socket in rooms[room]:
            rooms[room].remove(client_socket)
            if user_data:
                broadcast_room(room, "info", f"{username} left the room")

        if client_socket in clients:
            del clients[client_socket]

        if client_socket in client_rooms:
            del client_rooms[client_socket]

    try:
        client_socket.close()
    except:
        pass

def handle_auth(client_socket, message):
    action = message["data"].get("action")
    username = message["data"].get("username")
    password = message["data"].get("password")

    if not username or not password:
        send_to_client(client_socket, "auth", {"success": False, "message": "Username and password required"})
        return False, None

    if action == "register":
        ok, msg = register_user(username, password)
        send_to_client(client_socket, "auth", {"success": ok, "message": msg})
        return ok, username if ok else None

    if action == "login":
        ok, msg = authenticate_user(username, password)
        send_to_client(client_socket, "auth", {"success": ok, "message": msg})
        return ok, username if ok else None

    send_to_client(client_socket, "auth", {"success": False, "message": "Invalid auth action"})
    return False, None

def handle_join_room(client_socket, room_name):
    user_data = clients.get(client_socket)
    username = user_data["username"]

    with lock:
        old_room = client_rooms.get(client_socket)

        if old_room and old_room in rooms and client_socket in rooms[old_room]:
            rooms[old_room].remove(client_socket)
            broadcast_room(old_room, "info", f"{username} left the room")

        if room_name not in rooms:
            rooms[room_name] = []

        if client_socket not in rooms[room_name]:
            rooms[room_name].append(client_socket)

        client_rooms[client_socket] = room_name

    print(f"[ROOM] User '{username}' joined '{room_name}'")

    send_to_client(client_socket, "join_room", {"success": True, "room": room_name})
    broadcast_room(room_name, "info", f"{username} joined the room", exclude_socket=client_socket)

def handle_chat(client_socket, text):
    user_data = clients.get(client_socket)
    username = user_data["username"]
    room = client_rooms.get(client_socket)

    if not room:
        send_to_client(client_socket, "error", "Join a room first")
        return

    print(f"[CHAT] {username} ({room}): {text}")

    broadcast_room(room, "chat", {"sender": username, "message": text})

def handle_file(client_socket, filename, filedata):
    user_data = clients.get(client_socket)
    username = user_data["username"]
    room = client_rooms.get(client_socket)

    if not room:
        send_to_client(client_socket, "error", "Join a room first")
        return

    if not filename or not filedata:
        send_to_client(client_socket, "error", "Invalid file data")
        return

    save_base64_file(filename, filedata, "received_files")

    print(f"[FILE] {username} sent file '{filename}' in room '{room}'")

    broadcast_room(room, "file", {
        "sender": username,
        "filename": filename,
        "filedata": filedata
    })

def handle_client(client_socket, address):
    authenticated = False

    send_to_client(client_socket, "info", "Connected to server")

    while True:
        try:
            data = client_socket.recv(65536)
            if not data:
                break

            message = parse_message(data)

            if not message:
                send_to_client(client_socket, "error", "Invalid message format")
                continue

            msg_type = message.get("type")

            if not authenticated:
                if msg_type != "auth":
                    send_to_client(client_socket, "error", "Please login or register first")
                    continue

                ok, user = handle_auth(client_socket, message)
                if ok:
                    authenticated = True
                    with lock:
                        clients[client_socket] = {
                            "username": user,
                            "address": address
                        }

                    print(f"[LOGIN] User '{user}' connected from {address}")

                continue

            if msg_type == "join_room":
                room_name = message["data"].get("room")
                if room_name:
                    handle_join_room(client_socket, room_name)
                else:
                    send_to_client(client_socket, "error", "Room name missing")

            elif msg_type == "chat":
                text = message["data"].get("message")
                if text:
                    handle_chat(client_socket, text)
                else:
                    send_to_client(client_socket, "error", "Empty message")

            elif msg_type == "list_rooms":
                with lock:
                    room_list = list(rooms.keys())
                send_to_client(client_socket, "room_list", room_list)

            elif msg_type == "file":
                filename = message["data"].get("filename")
                filedata = message["data"].get("filedata")
                handle_file(client_socket, filename, filedata)

            elif msg_type == "logout":
                send_to_client(client_socket, "info", "Logged out")
                break

            else:
                send_to_client(client_socket, "error", "Unknown request")

        except:
            break

    remove_client(client_socket)

def start_server():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile="cert.pem", keyfile="key.pem")

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.bind((HOST, PORT))
    server_socket.listen(10)

    print(f"Secure server running on {HOST}:{PORT}")

    while True:
        client_socket, address = server_socket.accept()
        try:
            secure_socket = context.wrap_socket(client_socket, server_side=True)
            print(f"[CONNECT] New connection from {address}")
            thread = threading.Thread(target=handle_client, args=(secure_socket, address))
            thread.start()
        except:
            try:
                client_socket.close()
            except:
                pass

if __name__ == "__main__":
    start_server()