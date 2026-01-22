import time
import threading
import os
import datetime
import pydivert
import keyboard
from rich.live import Live
from rich.table import Table
from rich.layout import Layout
from rich.panel import Panel
from rich.console import Console
from rich.text import Text
from rich import box

# --- UPDATED IMPORTS ---
# Removed 'get_process_name', added 'AppMapper'
from core.utils import AppMapper, get_service_name
from core.policies.engine import PolicyEngine

MAX_ROWS = 25

class FirewallCLI:
    def __init__(self):
        self.console = Console()
        self.policy = PolicyEngine()
        
        # Initialize the App Mapper for accurate names
        self.mapper = AppMapper()
        
        self.running = True
        self.paused = False
        
        # Stats
        self.total_scanned = 0
        self.total_blocked = 0
        
        # Traffic Log
        self.traffic_log = []
        
        # Start Sniffer
        self.sniffer_thread = threading.Thread(target=self.packet_sniffer, daemon=True)
        self.sniffer_thread.start()

    def packet_sniffer(self):
        filter_rule = "outbound and ip"
        try:
            with pydivert.WinDivert(filter_rule, priority=100) as w:
                for packet in w:
                    if not self.running: break
                    
                    self.total_scanned += 1
                    
                    src = packet.src_addr
                    dst = packet.dst_addr
                    
                    # Get Ports for App Mapping
                    src_port = packet.src_port if packet.src_port else 0
                    dst_port = packet.dst_port if packet.dst_port else 0
                    
                    if packet.tcp: proto = "TCP"
                    elif packet.udp: proto = "UDP"
                    elif packet.icmp: proto = "ICMP"
                    else: proto = "OTHER"
                    
                    # --- NEW APP NAME LOGIC ---
                    pid = getattr(packet, "process_id", None)
                    app = self.mapper.get_app(src_port, pid)
                    # --------------------------

                    ts = datetime.datetime.now().strftime("%H:%M:%S")

                    action = "ALLOW"
                    status_color = "green"
                    
                    if self.policy.check_packet(dst, dst_port, proto, app):
                        self.total_blocked += 1
                        action = "BLOCK"
                        status_color = "red"
                    else:
                        w.send(packet)

                    if not self.paused:
                        row_data = [ts, "OUT", src, dst, app, f"{proto}/{dst_port}", action]
                        self.traffic_log.insert(0, (row_data, status_color))
                        if len(self.traffic_log) > MAX_ROWS:
                            self.traffic_log.pop()
        except Exception:
            pass

    def make_layout(self):
        layout = Layout()
        layout.split(
            Layout(name="header", size=3),
            Layout(name="body"),
            Layout(name="footer", size=3)
        )
        return layout

    def generate_table(self):
        table = Table(box=box.SIMPLE_HEAD, expand=True)
        table.add_column("TIME", style="cyan", width=10)
        table.add_column("DIR", justify="center", width=6)
        table.add_column("SOURCE", style="dim white")
        table.add_column("DESTINATION", style="bold white")
        table.add_column("APP", style="magenta")
        table.add_column("PROTO", justify="center")
        table.add_column("STATUS", justify="center")

        for row, color in self.traffic_log:
            status_style = "bold red" if row[6] == "BLOCK" else "bold green"
            dir_style = "yellow"
            table.add_row(
                row[0], 
                f"[{dir_style}]{row[1]}[/{dir_style}]", 
                row[2], 
                row[3], 
                row[4], 
                row[5], 
                f"[{status_style}]{row[6]}[/{status_style}]"
            )
        return Panel(table, title="[bold cyan]LIVE NETWORK MATRIX[/]", border_style="blue")

    def generate_stats(self):
        stats_text = Text()
        stats_text.append(f" SCANNED: {self.total_scanned} ", style="bold black on green")
        stats_text.append(" | ", style="dim")
        stats_text.append(f" BLOCKED: {self.total_blocked} ", style="bold white on red")
        stats_text.append(" | ", style="dim")
        status_msg = " RUNNING " if not self.paused else " PAUSED "
        status_color = "blue" if not self.paused else "yellow"
        stats_text.append(f" MODE: {status_msg} ", style=f"bold white on {status_color}")
        return Panel(stats_text, title="AEGIS CORE CLI", border_style="green")

    def command_prompt(self):
        self.paused = True
        os.system('cls')
        print("\n" + "="*50)
        print("  🔒 AEGIS COMMAND MODE")
        print("  Type 'block <ip>' to block an IP")
        print("  Type 'del <ip>'   to remove a rule")
        print("  Type 'resume'     to return to monitoring")
        print("="*50 + "\n")
        
        while True:
            try:
                cmd = input("  Aegis > ").strip().lower()
            except: break
            parts = cmd.split()
            
            if cmd == "resume":
                self.paused = False
                break
            elif len(parts) == 2 and parts[0] == "block":
                target = parts[1]
                self.policy.enforce_rule(target, "ANY", "ANY", "BLOCK", "CLI_USER")
                print(f"  [+] RULE ADDED: {target} is now BLOCKED.")
            elif len(parts) == 2 and parts[0] == "del":
                target = parts[1]
                self.policy.remove_rule(target, "ANY", "ANY")
                print(f"  [-] RULE REMOVED: {target} is now ALLOWED.")
            else:
                print("  [!] Invalid Command. Try 'block', 'del', or 'resume'.")

    def run(self):
        layout = self.make_layout()
        with Live(layout, refresh_per_second=5, screen=True) as live:
            while self.running:
                layout["header"].update(self.generate_stats())
                layout["body"].update(self.generate_table())
                layout["footer"].update(Panel("Press [SPACE] for Commands | [Q] to Quit", style="dim white"))
                
                if keyboard.is_pressed('space'):
                    live.stop()
                    self.command_prompt()
                    live.start()
                
                if keyboard.is_pressed('q'):
                    self.running = False
                    break
                time.sleep(0.1)
        print("\n[System] Aegis CLI Terminated.")