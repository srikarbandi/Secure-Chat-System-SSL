# Multi-Room Secure Chat System (SSL Version)

A real-time chat application built using Python socket programming that allows multiple users to connect to a central server, join chat rooms, and exchange messages across multiple devices on the same network.

This version includes SSL-based secure communication between client and server.

---

## Demo Screenshots

Screenshots of the application are available in the `assets/` folder.

These include:
- Login Screen
- Chat Interface
- Room System
- Multi-Client Communication
- Server Console View (shows usernames and live chat messages)

---

## Features

- Multi-client support using multithreading
- Real-time messaging using TCP sockets
- Room-based communication system
- User authentication (login/register)
- GUI interface using Tkinter
- Server-side monitoring (usernames + chat logs)
- SSL-based secure communication
- Works across multiple laptops on the same network

---

## How It Works

1. The server listens for incoming client connections.
2. Clients connect to the server using its IP address.
3. SSL encryption is used to secure communication.
4. Users authenticate using login/register.
5. Clients join chat rooms.
6. Messages are sent to the server.
7. The server broadcasts messages to all users in the same room.
8. The server console displays connected users and chat activity.
9. Multiple clients are handled using multithreading.

---

## Technologies Used

- Python
- Socket Programming (TCP)
- SSL/TLS Encryption
- Multithreading
- Tkinter (GUI)
- JSON (data exchange)

---

## Setup Instructions

1. Clone the repository  
   git clone https://github.com/srikarbandi/Secure-Chat-System-SSL.git  

2. Navigate to the folder  
   cd Secure-Chat-System-SSL  

3. Run the server  
   python server.py  

4. Run the client (on multiple devices)  
   python client.py  

---

## Important Notes

- All devices must be connected to the same WiFi or hotspot
- Update the server IP address in `client.py`
- Only one system should run the server
- SSL certificates are included for secure communication

---

## Project Structure

- server.py → Handles connections and message routing  
- client.py → GUI client application  
- database.py → User authentication logic  
- protocol.py → Message formatting  
- file_utils.py → File handling utilities  
- cert.pem / key.pem → SSL certificates  

---

## Future Improvements

- Persistent database storage  
- Private messaging  
- File transfer integration in GUI  
- Improved security mechanisms  

---

## Contributors

- Sreekar Bandi  
- Spoorthy M  
- Soha Rafiq  