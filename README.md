# Chat App (Server + PyQt Client)

This project is a simple multi-client chatroom using Python sockets and a PyQt5 GUI client.

Goal: run the server on one device and clients on other devices across the same LAN (or over routed networks if port forwarding is configured).

Prerequisites
- Python 3.8+
- On each machine running the client GUI: `pip install PyQt5`

Files
- `server.py` — TCP chat server. Use `--host` and `--port` to configure.
- `client.py` — PyQt5 GUI client. Enter server IP and port in the GUI before connecting.

Quick start (PowerShell)

1) On the server machine (device A):

```powershell
# Run server binding to all interfaces so other devices can connect
python .\server.py --host 0.0.0.0 --port 55555

# Example output will show the LAN address to connect to (e.g. 192.168.1.10:55555)
```

2) On any client machine (device B, C, ...):

```powershell
# Run the GUI client
python .\client.py

# In the GUI, set:
# - Nickname
# - Server IP: the LAN IP printed by the server (e.g. 192.168.1.10)
# - Port: 55555
# Click Connect
```

Notes and troubleshooting
- Firewall: allow inbound TCP on the server port (default 55555) on the server machine. On Windows, you may need to add a firewall rule for `python.exe` or the specific port.
- LAN access: make sure all devices are on the same network/subnet and you use the server machine's LAN IP (not `127.0.0.1`). The server prints a guessed LAN IP when started.
- If clients cannot connect, verify with `ping <server-ip>` and `test-netconnection -ComputerName <server-ip> -Port 55555` (PowerShell) from a client.
- For internet-wide access, set up port forwarding on the server's router and secure the app before opening it to the public.

Next steps (optional)
- Add TLS/SSL for encryption, or a simple authentication mechanism.
- Add a command-line argument to the client to prefill server IP/port when starting headless.

If you want, I can also add a small `requirements.txt` and a short script to package the client.
