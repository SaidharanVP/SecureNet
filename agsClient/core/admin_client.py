import socket
import platform

class AdminClient:
    def __init__(self):
        self.sio = socketio.Client()
        self.server_url = "http://localhost:3000"
        self.client_info = {
            "ip": "127.0.0.1",
            "name": "Aegis-Client",
            "status": "online",
            "type": "laptop",
            "os": "Windows 11"
        }
        self.connected = False
        self.on_policy_update = None  # Callback function
        
        # Auto-detect immediately
        self._detect_identity()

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

    # ... (Event Handlers omitted)

    def configure(self, ip, port, name):
        """ Configures target server and client identity. """
        self.server_url = f"http://{ip}:{port}"
        if name:
             self.client_info["name"] = name
        # Re-detect IP just in case network changed or config implies different interface? 
        # Usually checking once is enough, but we can re-run:
        self._detect_identity()

        # Event Handlers
        @self.sio.event
        def connect():
            print("[NETWORK] Connected to Admin Server!")
            self.connected = True
            # Register immediately upon connection
            self.register()

        @self.sio.event
        def disconnect():
            print("[NETWORK] Disconnected from Server.")
            self.connected = False

        @self.sio.event
        def policy_sync(data):
            """
            Received Global Rules from Server.
            data: {'target': 'GLOBAL', 'rules': [...]}
            """
            print(f"[NETWORK] Received Policy Update: {len(data.get('rules', []))} rules")
            if self.on_policy_update:
                self.on_policy_update(data.get('rules', []))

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
        t = threading.Thread(target=self._connect_loop, daemon=True)
        t.start()

    def _connect_loop(self):
        while True:
            try:
                if not self.connected:
                    self.sio.connect(self.server_url)
                    self.sio.wait() # Wait until disconnected
                else:
                    time.sleep(5)
            except Exception as e:
                # print(f"[NETWORK] Connection refused. Retrying... ({e})")
                time.sleep(5)

    def register(self):
        """ Sends identity packet to server. """
        try:
            if self.connected:
                print(f"[NETWORK] Sending Registry: {self.client_info}")
                self.sio.emit('register_client', self.client_info)
        except Exception as e:
            print(f"[NETWORK] Register Failed: {e}")

    def send_stats(self, packets, threats):
        """ Sends traffic stats packet to server. """
        try:
            if self.connected:
                payload = {
                    "ip": self.client_info["ip"],
                    "packets": packets,
                    "threats": threats
                }
                self.sio.emit('report_traffic', payload)
        except Exception as e:
            print(f"[NETWORK] Send Stats Failed: {e}")