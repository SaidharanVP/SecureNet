import psutil
import threading
import time

class AppMapper:
    def __init__(self):
        self.port_map = {}          # Maps local port -> PID
        self.pid_name_cache = {}    # Maps PID -> process name
        self.lock = threading.Lock()

        self.running = True
        self.thread = threading.Thread(target=self._refresh_loop, daemon=True)
        self.thread.start()

    def _refresh_loop(self):
        """
        Refresh port -> PID mappings every second
        """
        while self.running:
            try:
                new_port_map = {}
                for conn in psutil.net_connections(kind="inet"):
                    if conn.laddr and conn.pid:
                        new_port_map[conn.laddr.port] = conn.pid

                with self.lock:
                    self.port_map = new_port_map
            except:
                pass

            time.sleep(1)

    def get_app(self, src_port=None, packet_pid=None):
        pid = packet_pid

        # Fallback to port-based lookup
        if pid is None and src_port is not None:
            with self.lock:
                pid = self.port_map.get(src_port)

        if pid is None:
            return "Unknown"

        # Cached lookup
        if pid in self.pid_name_cache:
            return self.pid_name_cache[pid]

        try:
            name = psutil.Process(pid).name()
            self.pid_name_cache[pid] = name
            return name
        except:
            return "System"


# ---- Global Mapper Instance ----
_app_mapper = AppMapper()


def get_process_name(pid=None, src_port=None):
    """
    Public helper used by CLI
    """
    return _app_mapper.get_app(src_port=src_port, packet_pid=pid)


def get_service_name(proto, port):
    if proto == "ICMP":
        return "PING"
    if proto == "TCP":
        if port == 80: return "HTTP"
        if port == 443: return "HTTPS"
        if port == 53: return "DNS"
        if port == 21: return "FTP"
        if port == 22: return "SSH"
        if port == 3389: return "RDP"
    if proto == "UDP":
        if port == 53: return "DNS"
        if port == 123: return "NTP"
        if port == 443: return "QUIC"
    return proto


def get_port_from_name(service_name):
    mapping = {
        "HTTP": (80, "TCP"),
        "HTTPS": (443, "TCP"),
        "DNS": (53, "ANY"),
        "SMTP": (25, "TCP"),
        "FTP": (21, "TCP"),
        "SSH": (22, "TCP"),
        "RDP": (3389, "TCP"),
        "NTP": (123, "UDP"),
    }
    return mapping.get(service_name, (None, None))
