import socket
import threading
import argparse

# Make host/port configurable so server can run on one device and clients on others.
def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip

parser = argparse.ArgumentParser(description='Simple chat server')
parser.add_argument('--host', default='0.0.0.0', help='Host to bind to (default: 0.0.0.0)')
parser.add_argument('--port', type=int, default=55555, help='Port to listen on (default: 55555)')
args = parser.parse_args()

HOST = args.host
PORT = args.port

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen()

clients = []
nicknames = []

def show_active_users():
    if nicknames:
        print(f"📊 Active users ({len(nicknames)}): {', '.join(nicknames)}")
    else:
        print("📊 No active users")

def broadcast(message):
    for client in clients:
        try:
            client.send(message)
        except Exception:
            # ignore send errors for now
            pass

def handle(client):
    while True:
        try:
            message = client.recv(1024)
            if not message:
                break
            broadcast(message)
        except Exception:
            break

    try:
        index = clients.index(client)
    except ValueError:
        return

    clients.remove(client)
    client.close()
    nickname = nicknames[index]
    broadcast(f'{nickname} left the chat!'.encode('utf-8'))
    nicknames.remove(nickname)
    show_active_users()

def receive():
    bind_display = f"{HOST}:{PORT}"
    print(f"Server is running and listening on {bind_display}...")
    if HOST == '0.0.0.0':
        print(f"Accessible on LAN devices at {get_local_ip()}:{PORT}")

    while True:
        client, address = server.accept()
        print(f"Connected with {str(address)}")

        client.send("NICK".encode('utf-8'))
        nickname = client.recv(1024).decode('utf-8')
        nicknames.append(nickname)
        clients.append(client)

        print(f"Nickname of the client is {nickname}")
        broadcast(f"{nickname} joined the chat!".encode('utf-8'))
        show_active_users()
        client.send("Connected to the server!".encode('utf-8'))

        thread = threading.Thread(target=handle, args=(client,))
        thread.daemon = True
        thread.start()

if __name__ == '__main__':
    receive()

