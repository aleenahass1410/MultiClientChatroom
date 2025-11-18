import sys
import socket
import threading
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QTextEdit, 
                             QLineEdit, QPushButton, QLabel, QHBoxLayout)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QPropertyAnimation, QPoint
from PyQt5.QtGui import QFont

class NotificationPopup(QWidget):
    """Custom notification popup window"""
    def __init__(self, title, message, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        
        # Setup UI
        self.setFixedSize(350, 100)
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Title
        title_label = QLabel(title)
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(10)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: white;")
        layout.addWidget(title_label)
        
        # Message
        message_label = QLabel(message)
        message_label.setWordWrap(True)
        message_label.setStyleSheet("color: white;")
        layout.addWidget(message_label)
        
        self.setLayout(layout)
        
        # Style
        self.setStyleSheet("""
            QWidget {
                background-color: rgba(50, 50, 50, 230);
                border-radius: 10px;
                border: 2px solid rgba(100, 100, 100, 200);
            }
        """)
        
        # Position at bottom-right of screen
        screen = QApplication.desktop().screenGeometry()
        self.move(screen.width() - self.width() - 20, screen.height() - self.height() - 50)
        
        # Auto-close timer
        self.close_timer = QTimer()
        self.close_timer.timeout.connect(self.fade_out)
        self.close_timer.start(5000)  # 5 seconds
        
    def fade_out(self):
        """Fade out and close"""
        self.close()

class ChatClient(QWidget):
    # Signal to safely update UI from threads
    message_received = pyqtSignal(str)
    notification_signal = pyqtSignal(str, str)
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyQt Chat Client")
        self.setGeometry(200, 200, 500, 600)

        self.client = None
        self.nickname = "Client"
        self.is_connected = False
        self.active_notifications = []

        self.init_ui()
        
        # Connect signals
        self.message_received.connect(self.update_chat_display)
        self.notification_signal.connect(self.show_notification)

    def init_ui(self):
        self.layout = QVBoxLayout()

        # Label
        self.label = QLabel("Chat Window")
        self.layout.addWidget(self.label)

        # Chat display
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.layout.addWidget(self.chat_display)

        # Input layout
        input_layout = QHBoxLayout()
        self.input_box = QLineEdit()
        self.input_box.setPlaceholderText("Type your message...")
        self.input_box.returnPressed.connect(self.send_message)
        input_layout.addWidget(self.input_box)

        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self.send_message)
        input_layout.addWidget(self.send_button)
        self.layout.addLayout(input_layout)

        # Nickname input
        nick_layout = QHBoxLayout()
        self.nickname_input = QLineEdit()
        self.nickname_input.setPlaceholderText("Enter nickname")
        self.nickname_input.setText("Client")
        nick_layout.addWidget(self.nickname_input)
        # Server address input (so client can connect to remote server)
        self.server_addr_input = QLineEdit()
        self.server_addr_input.setPlaceholderText("Server IP (e.g. 192.168.1.10)")
        self.server_addr_input.setText("127.0.0.1")
        self.server_addr_input.setFixedWidth(140)
        nick_layout.addWidget(self.server_addr_input)

        # Server port input
        self.server_port_input = QLineEdit()
        self.server_port_input.setPlaceholderText("Port")
        self.server_port_input.setText("55555")
        self.server_port_input.setFixedWidth(70)
        nick_layout.addWidget(self.server_port_input)

        self.connect_btn = QPushButton("Connect")
        self.connect_btn.clicked.connect(self.connect_to_server)
        nick_layout.addWidget(self.connect_btn)
        self.layout.addLayout(nick_layout)

        self.setLayout(self.layout)

    def show_notification(self, title, message):
        """Show custom popup notification"""
        try:
            # Clean up closed notifications
            self.active_notifications = [n for n in self.active_notifications if n.isVisible()]
            
            # Create new notification
            notification = NotificationPopup(title, message, self)
            self.active_notifications.append(notification)
            
            # Stack notifications if multiple
            offset = len(self.active_notifications) - 1
            screen = QApplication.desktop().screenGeometry()
            notification.move(
                screen.width() - notification.width() - 20,
                screen.height() - notification.height() - 50 - (offset * 110)
            )
            
            notification.show()
            print(f"✅ Notification shown: {title} - {message}")
            
        except Exception as e:
            print(f"❌ Notification error: {e}")

    def connect_to_server(self):
        if self.client and self.is_connected:
            self.client.close()
            self.is_connected = False
            
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.nickname = self.nickname_input.text().strip() or "Client"
        # Read server address/port from UI so clients can run on different machines
        host = self.server_addr_input.text().strip() or '127.0.0.1'
        port_text = self.server_port_input.text().strip() or '55555'
        try:
            port = int(port_text)
        except Exception as e:
            self.message_received.emit(f"⚠ Invalid port: {port_text}")
            return

        try:
            self.client.connect((host, port))
            # Wait for NICK handshake
            server_msg = self.client.recv(1024).decode('utf-8')
            if server_msg == "NICK":
                self.client.send(self.nickname.encode('utf-8'))

            self.message_received.emit(f"✅ Connected to server {host}:{port}.")
            self.is_connected = True
            
            # Test notification on connect
            self.notification_signal.emit(
                "✅ Connected", 
                "Successfully connected to chat server!"
            )

            # Start receiving messages in a separate thread
            receive_thread = threading.Thread(target=self.receive_messages, daemon=True)
            receive_thread.start()

        except Exception as e:
            self.message_received.emit(f"⚠ Connection error: {e}")
            self.notification_signal.emit(
                "❌ Connection Error", 
                f"Failed to connect: {e}"
            )

    def receive_messages(self):
        while self.is_connected:
            try:
                message = self.client.recv(2048).decode('utf-8')
                if not message:
                    break
                
                # Emit signal to update GUI in main thread
                self.message_received.emit(message)

                # Handle notifications based on message content
                if "joined the chat" in message:
                    self.notification_signal.emit(
                        "👋 New User Joined", 
                        message
                    )
                elif "left the chat" in message:
                    self.notification_signal.emit(
                        "🚪 User Left", 
                        message
                    )
                elif ":" in message:  # Regular chat message
                    sender = message.split(":", 1)[0].strip()
                    if sender != self.nickname:  # Don't notify for own messages
                        msg_content = message.split(":", 1)[1].strip()
                        msg_preview = msg_content[:80] + ("..." if len(msg_content) > 80 else "")
                        self.notification_signal.emit(
                            f"💬 {sender}",
                            msg_preview
                        )
                        
            except Exception as e:
                if self.is_connected:  # Only show error if we were connected
                    print(f"Receive error: {e}")
                break

        # Cleanup on disconnect
        if self.is_connected:
            self.is_connected = False
            self.message_received.emit("⚠ Disconnected from server.")
            self.notification_signal.emit(
                "⚠️ Disconnected",
                "Lost connection to chat server"
            )

    def update_chat_display(self, message):
        """Update chat display (called from main thread via signal)"""
        self.chat_display.append(message)
        self.chat_display.verticalScrollBar().setValue(
            self.chat_display.verticalScrollBar().maximum()
        )

    def send_message(self):
        if not self.is_connected:
            self.chat_display.append("⚠ Not connected to server.")
            return
            
        message = self.input_box.text().strip()
        if message:
            full_message = f"{self.nickname}: {message}"
            try:
                self.client.send(full_message.encode('utf-8'))
                self.input_box.clear()
            except Exception as e:
                self.chat_display.append(f"⚠ Failed to send message: {e}")
                self.is_connected = False

    def closeEvent(self, event):
        """Handle window close event"""
        if self.is_connected:
            self.client.close()
        # Close all notifications
        for notification in self.active_notifications:
            notification.close()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("PyQt Chat Client")
    
    window = ChatClient()
    window.show()
    sys.exit(app.exec_())