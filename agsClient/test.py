import socket

TARGET_IP = "8.8.8.8"

def port_scan_test():
    print(f"[!] Starting Stealthy Port Scan on {TARGET_IP}...")
    # Scanning ports 1 through 500
    for port in range(1, 501):
        try:
            # We just try to connect. The AI will see the high "Flow Count"
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(0.01)
            sock.connect((TARGET_IP, port))
            sock.close()
        except:
            pass
    print("[DONE] Scan finished. Check for 🤖 AI Block.")

if __name__ == "__main__":
    port_scan_test()