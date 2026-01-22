import socket
import platform
import socketio
import time
import threading
import sys

# Force unbuffered output for Windows consoles
sys.stdout.reconfigure(line_buffering=True)

class AdminClient:
    def __init__(self):
        # Enable Logger to debug connection issues
        self.sio = socketio.Client(reconnection=False, logger=True, engineio_logger=True)
        self.server_url = "http://localhost:3000"
        self.client_info = {
            "ip": "127.0.0.1",
            "name": "Aegis-Client",
            "status": "online",
            "type": "laptop",
            "os": "Windows 11"
        }
        self.connected = False
        self.on_policy_update = None  # Callback for policies
        self.on_status_change = None  # Callback for approval status
        self.running = False
        
        self.access_token = self._load_token()
        
        # Auto-detect immediately
        self._detect_identity()

        # --- REGISTER EVENT HANDLERS ---
        @self.sio.event
        def connect():
            print("[NETWORK] Connected to Admin Server!", flush=True)
            self.connected = True
            # Register immediately upon connection
            self.register()

        @self.sio.event
        def disconnect():
            print("[NETWORK] Disconnected from Server.", flush=True)
            self.connected = False
            if self.on_status_change:
                self.on_status_change("Disconnected")


        @self.sio.event
        def policy_sync(data):
            """
            Received Global Rules from Server.
            data: {'target': 'GLOBAL', 'rules': [...]}
            """
            print(f"[NETWORK] Received Policy Update: {len(data.get('rules', []))} rules", flush=True)
            if self.on_policy_update:
                self.on_policy_update(data.get('rules', []))

        @self.sio.event
        def client_status_change(data):
            """
            Received status update from Server.
            data: {'target': '...', 'status': 'approved'|'disapproved', 'token': '...'}
            """
            target = data.get('target')
            if target and target != self.client_info['ip']: return

            status = data.get('status')
            token = data.get('token')
            
            print(f"[NETWORK] Client Status Changed: {status}", flush=True)
            
            if status == 'disapproved':
                print("[NETWORK] DISAPPROVE received. Disconnecting...", flush=True)
                # self._delete_token() # Optional: Keep token to prove identity? Or delete to reset?
                # User said "get block token". Maybe we keep it. 
                # But if we want to ensure "cannot access", server blocks IP.
                self.sio.disconnect()
                if self.on_status_change: self.on_status_change("Blocked/Disapproved")
            elif status == 'approved':
                print("[NETWORK] APPROVE received.", flush=True)
                if token:
                    self._save_token(token)
                if self.on_status_change: self.on_status_change("Connected (Approved)")

        @self.sio.event
        def client_identity(data):
            # Check for Isolation/Deletion
            if data.get('id') == self.client_info['ip'] and data.get('action') == 'deleted':
                print("[NETWORK] ISOLATE received. Revoking token...", flush=True)
                self._delete_token()
                self.running = False # Stop persistent connection loop
                self.sio.disconnect()
                if self.on_status_change: self.on_status_change("Disconnected (Isolated)")

    def _detect_identity(self):
        # 1. Detect OS
        try:
            os_name = platform.system()
            os_ver = platform.release()
            self.client_info["os"] = f"{os_name} {os_ver}"
        except:
            pass

        # 2. Detect IP (Outward facing)
        try:
            # Connect to a public DNS (does not actually send data) to get interface IP
            # If no internet, fallback to hostname
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            self.client_info["ip"] = s.getsockname()[0]
            s.close()
        except Exception:
             self.client_info["ip"] = socket.gethostbyname(socket.gethostname())


    def configure(self, ip, port, name):
        """ Configures target server and client identity. """
        self.server_url = f"http://{ip}:{port}"
        if name:
             self.client_info["name"] = name
        # Re-detect IP just in case network changed or config implies different interface? 
        # Usually checking once is enough, but we can re-run:
        self._detect_identity()

    def start(self):
        """ Connects to the server in a background thread. """
        if not self.running:
            self.running = True
            t = threading.Thread(target=self._connect_loop, daemon=True)
            t.start()

    def _connect_loop(self):
        while self.running:
            try:
                if not self.connected:
                    # Force websocket ONLY to avoid polling timeouts
                    self.sio.connect(self.server_url, transports=['websocket'], wait_timeout=10)
                    self.sio.wait() # Wait until disconnected
                else:
                    time.sleep(2)
            except Exception as e:
                # Ensure we reset flag if connect raised exception but handler fired
                self.connected = False 
                time.sleep(2)

    def register(self):
        """ Sends identity packet to server. """
        try:
            if self.connected:
                # Reload token to ensure we have latest
                self.access_token = self._load_token()
                self.client_info['token'] = self.access_token
                
                print(f"[NETWORK] Sending Registry payload: {self.client_info}")
                self.sio.emit('register_client', self.client_info)
        except Exception as e:
            print(f"[NETWORK] Register Failed: {e}")

    def _load_token(self):
        try:
            with open(".aegis_token", "r") as f:
                t = f.read().strip()
                print(f"[TOKEN] Loaded from file: {t[:5]}...")
                return t
        except:
            return None

    def _save_token(self, token):
        try:
            with open(".aegis_token", "w") as f:
                f.write(token)
            self.access_token = token
            print(f"[TOKEN] Saved to file: {token[:5]}...")
        except:
            pass
            
    def _delete_token(self):
        try:
            import os
            if os.path.exists(".aegis_token"):
                os.remove(".aegis_token")
            self.access_token = None
        except:
            pass

    def send_stats(self, upload, download, threats):
        """ Sends traffic stats packet to server. """
        try:
            if self.connected:
                payload = {
                    "ip": self.client_info["ip"],
                    "upload": upload,
                    "download": download,
                    "threats": threats
                }
                self.sio.emit('report_traffic', payload)
        except Exception as e:
            print(f"[NETWORK] Send Stats Failed: {e}", flush=True)

    def report_threat(self, target_ip, score):
        """ Reports a detected threat for Swarm Immunity. """
        try:
            if self.connected:
                print(f"[SWARM] Reporting Threat: {target_ip} (Score: {score})")
                payload = {
                    "source_ip": self.client_info["ip"],
                    "target_ip": target_ip,
                    "score": score
                }
                self.sio.emit('client_threat_alert', payload)
        except Exception as e:
            print(f"[NETWORK] Threat Report Failed: {e}")

    def test_connection(self):
        """
        Manually attempts to connect to the server to verify settings.
        Returns: (Success: bool, Message: str)
        """
        temp_sio = socketio.Client()
        try:
            # Force transports to avoid long polling issues if any
            temp_sio.connect(self.server_url, transports=['websocket', 'polling'], wait_timeout=10)
            temp_sio.disconnect()
            return True, "Connection Successful"
        except Exception as e:
            return False, str(e)