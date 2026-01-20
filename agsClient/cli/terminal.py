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

from core.utils import AppMapper, get_service_name
from core.policies.engine import PolicyEngine
from core.feature_extractor import FeatureExtractor
from ml.src.inference import predict

MAX_ROWS = 25

class FirewallCLI:
    def __init__(self):
        self.console = Console()
        self.policy = PolicyEngine()
        self.extractor = FeatureExtractor()
        self.mapper = AppMapper()
        
        self.running = True
        self.paused = False
        
        # Stats
        self.total_scanned = 0
        self.total_blocked = 0
        self.ai_threats = 0
        
        # Traffic Log
        self.traffic_log = []
        
        # Start Sniffer
        self.sniffer_thread = threading.Thread(target=self.packet_sniffer, daemon=True)
        self.sniffer_thread.start()

    def packet_sniffer(self):
        filter_rule = "ip" # Capture In/Out
        try:
            with pydivert.WinDivert(filter_rule, priority=100) as w:
                for packet in w:
                    if not self.running: break
                    
                    self.total_scanned += 1
                    
                    is_outbound = packet.is_outbound
                    direction = "OUT" if is_outbound else "IN"
                    
                    src = packet.src_addr
                    dst = packet.dst_addr
                    remote_ip = dst if is_outbound else src
                    
                    src_port = packet.src_port if packet.src_port else 0
                    dst_port = packet.dst_port if packet.dst_port else 0
                    check_port = dst_port if is_outbound else src_port
                    
                    if packet.tcp: proto = "TCP"
                    elif packet.udp: proto = "UDP"
                    elif packet.icmp: proto = "ICMP"
                    else: proto = "OTHER"
                    
                    # App Mapping
                    pid = getattr(packet, "process_id", None)
                    app = self.mapper.get_app(check_port, pid)

                    ts = datetime.datetime.now().strftime("%H:%M:%S")

                    # 1. Policy Check
                    action = "ALLOW"
                    status_color = "green"
                    risk_txt = "SAFE"
                    
                    if self.policy.check_packet(remote_ip, check_port, proto, app):
                        self.total_blocked += 1
                        action = "BLOCK"
                        status_color = "red"
                        risk_txt = "POLICY"
                    else:
                        # 2. AI Check
                        threat_score = 0.0
                        if proto in ["TCP", "UDP"]:
                            self.extractor.update(remote_ip, packet)
                            features = self.extractor.extract(remote_ip, packet)
                            if features and features.get("Total Fwd Packets", 0) >= 2:
                                try:
                                    res = predict(features)
                                    threat_score = res["risk"] * 100
                                except: pass
                        
                        if threat_score > 85:
                            self.policy.enforce_rule(remote_ip, "ANY", "ANY", "BLOCK", "AI_CLI")
                            self.total_blocked += 1
                            self.ai_threats += 1
                            action = "BLOCK"
                            status_color = "red"
                            risk_txt = f"AI {threat_score:.0f}%"
                        elif threat_score > 50:
                            risk_txt = f"{threat_score:.0f}%"
                            status_color = "yellow"
                            w.send(packet)
                        else:
                            w.send(packet)

                    if not self.paused:
                        # [Time, Dir, RemoteIP, App, Proto, Risk, Action]
                        row_data = [ts, direction, remote_ip, app, f"{proto}/{check_port}", risk_txt, action]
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
        table.add_column("TIME", style="cyan", width=8)
        table.add_column("DIR", justify="center", width=5)
        table.add_column("REMOTE IP", style="bold white")
        table.add_column("APP / PROCESS", style="magenta")
        table.add_column("PROTO", justify="center")
        table.add_column("RISK", justify="center")
        table.add_column("STATUS", justify="center")

        for row, color in self.traffic_log:
            status_style = "bold red" if row[6] == "BLOCK" else "bold green"
            dir_style = "yellow" if row[1] == "OUT" else "blue"
            
            risk_val = row[5]
            risk_style = "green"
            if "AI" in risk_val or "POLICY" in risk_val: risk_style = "red"
            elif "%" in risk_val and int(risk_val.replace("%","")) > 50: risk_style = "yellow"
            
            table.add_row(
                row[0], 
                f"[{dir_style}]{row[1]}[/{dir_style}]", 
                row[2], 
                row[3], 
                row[4], 
                f"[{risk_style}]{risk_val}[/{risk_style}]",
                f"[{status_style}]{row[6]}[/{status_style}]"
            )
        return Panel(table, title="[bold cyan]LIVE THREAT MATRIX[/]", border_style="blue")

    def generate_stats(self):
        stats_text = Text()
        stats_text.append(f" SCANNED: {self.total_scanned} ", style="bold black on green")
        stats_text.append(" | ", style="dim")
        stats_text.append(f" BLOCKED: {self.total_blocked} ", style="bold white on red")
        stats_text.append(" | ", style="dim")
        stats_text.append(f" AI THREATS: {self.ai_threats} ", style="bold white on magenta")
        stats_text.append(" | ", style="dim")
        
        status_msg = " RUNNING " if not self.paused else " PAUSED "
        status_color = "blue" if not self.paused else "yellow"
        stats_text.append(f" MODE: {status_msg} ", style=f"bold white on {status_color}")
        
        return Panel(stats_text, title="AEGIS CORE CLI", border_style="green")

    def command_prompt(self):
        self.paused = True
        os.system('cls' if os.name == 'nt' else 'clear')
        print("\n" + "="*50)
        print("  🔒 AEGIS COMMAND MODE")
        print("  block <ip>      : Block an IP permanently")
        print("  del <ip>        : Remove rule")
        print("  resume          : Return to monitoring")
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
                self.policy.enforce_rule(target, "ANY", "ANY", "BLOCK", "CLI")
                print(f"  [+] BLOCKED {target}")
            elif len(parts) == 2 and parts[0] == "del":
                self.policy.remove_rule(target, "ANY", "ANY")
                print(f"  [-] REMOVED {target}")
            else:
                print("  [!] Invalid Command.")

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