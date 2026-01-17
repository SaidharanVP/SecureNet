import time
import datetime
import pydivert
import joblib
import pandas as pd
from PyQt6.QtCore import QThread, pyqtSignal
from core.utils import AppMapper, get_service_name
from core.policies.engine import PolicyEngine
from core.feature_extractor import FeatureExtractor 
from ml.src.inference import predict
from core.admin_client import AdminClient # Import AdminClient

class KernelHook(QThread):
    # Signals
    packet_signal = pyqtSignal(list)
    stats_signal = pyqtSignal(int, int)
    ai_signal = pyqtSignal(list)
    suspect_signal = pyqtSignal(str, str, float)

    def __init__(self):
        super().__init__()
        self.policy = PolicyEngine()
        self.extractor = FeatureExtractor()
        self.mapper = AppMapper()
        
        # Initialize Admin Client
        self.admin = AdminClient()
        
        # Load Config from DB
        cfg = self.policy.store.get_server_config()
        server_ip = cfg.get('server_ip', 'localhost')
        server_port = cfg.get('server_port', '3000')
        client_name = cfg.get('client_name', 'Sentinel-1')
        
        self.admin.configure(server_ip, server_port, client_name)
        # Link Callback
        self.admin.on_policy_update = self.update_global_policies
        self.admin.start() # Start connection loop
        
        self.is_running = True 
        self.active_popups = set()
        
        # Batch stats to avoid flooding socket
        self.batch_packets = 0
        self.batch_threats = 0
        self.last_sync = time.time()

    def toggle_engine(self, state):
        self.is_running = state

    def run(self):
        print("[SYSTEM] Kernel Engine Starting...")
        print("[SYSTEM] Ultra ML Engine Ready.")

        total, blocked = 0, 0

        try:
            with pydivert.WinDivert("outbound and ip", priority=100) as w:
                for packet in w:

                    if not self.is_running:
                        w.send(packet)
                        continue

                    try:
                        total += 1

                        src = packet.src_addr
                        dst = packet.dst_addr

                        src_port = packet.src_port if packet.src_port else 0
                        dst_port = packet.dst_port if packet.dst_port else 0
                        port_str = str(dst_port)

                        if packet.tcp:
                            l4_proto = "TCP"
                        elif packet.udp:
                            l4_proto = "UDP"
                        elif packet.icmp:
                            l4_proto = "ICMP"
                        else:
                            l4_proto = "OTHER"

                        display_proto = get_service_name(l4_proto, dst_port)

                        pid = getattr(packet, "process_id", None)
                        app = self.mapper.get_app(src_port, pid)

                        ts = datetime.datetime.now().strftime("%H:%M:%S")
                        base_payload = [ts, "OUT", src, dst, app, display_proto, port_str]

                        # --------------------------------------------------
                        # 1. POLICY CHECK
                        # --------------------------------------------------
                        if self.policy.check_packet(dst, dst_port, l4_proto, app):
                            blocked += 1
                            self.batch_threats += 1 # Count as threat
                            self.packet_signal.emit(base_payload + ["BLOCK"])
                            self.stats_signal.emit(total, blocked)
                            continue

                        # --------------------------------------------------
                        # 2. AI ANALYSIS
                        # --------------------------------------------------
                        threat_score = 0.0

                        if l4_proto in ["TCP", "UDP"]:
                            self.extractor.update(dst, packet)
                            features_dict = self.extractor.extract(dst, packet)

                            # 🔒 FIX 1: minimum packets before ML decides
                            if features_dict and features_dict.get("Total Fwd Packets", 0) >= 5:
                                try:
                                    result = predict(features_dict)
                                    threat_score = result["risk"] * 100
                                except Exception:
                                    threat_score = 0.0

                        # --------------------------------------------------
                        # 3. AI DECISION
                        # --------------------------------------------------
                        # --------------------------------------------------
                        # 3. AI DECISION
                        # --------------------------------------------------
                        if threat_score > 85:
                            self.policy.enforce_rule(
                                dst, "ANY", "ANY", "BLOCK", "ML_ULTRA"
                            )
                            blocked += 1
                            self.batch_threats += 1
                            
                            # --- SWARM IMMUNITY TRIGGER ---
                            # Notify Admin Server to block this IP globally
                            self.admin.report_threat(dst, threat_score)

                            self.ai_signal.emit([
                                ts, dst, app, f"{threat_score:.1f}%", "BLOCKED (AUTO)"
                            ])
                            self.packet_signal.emit(base_payload + ["AI BLOCK"])
                            self.stats_signal.emit(total, blocked)
                            continue

                        elif threat_score >= 65:
                            if dst not in self.active_popups:
                                self.active_popups.add(dst)
                                self.suspect_signal.emit(dst, app, threat_score)
                                self.ai_signal.emit([
                                    ts, dst, app,
                                    f"{threat_score:.1f}%", "SUSPICIOUS (PENDING)"
                                ])

                        else:
                            if total % 100 == 0:
                                self.ai_signal.emit([
                                    ts, dst, app,
                                    f"{threat_score:.1f}%", "SAFE"
                                ])

                        # --------------------------------------------------
                        # 4. FINAL ALLOW (GUI SAFE)
                        # --------------------------------------------------
                        w.send(packet)
                        self.packet_signal.emit(base_payload + ["ALLOW"])
                        self.stats_signal.emit(total, blocked)
                        
                        # Accumulate Stats for Admin
                        self.batch_packets += 1
                        
                        # Sync with Admin Server every 5 seconds
                        if time.time() - self.last_sync > 5:
                            self.admin.send_stats(self.batch_packets, self.batch_threats)
                            self.batch_packets = 0
                            self.batch_threats = 0
                            self.last_sync = time.time()

                    except Exception:
                        # Fail-open: allow packet but keep GUI alive
                        try:
                            w.send(packet)
                            self.packet_signal.emit(base_payload + ["ALLOW"])
                            self.stats_signal.emit(total, blocked)
                        except Exception:
                            pass

        except Exception as e:
            print(f"[CRITICAL] Driver Error: {e}")

    def update_global_policies(self, rules):
        """
        Called when Admin Server sends new global rules.
        Merges them into the local Policy Engine.
        """
        print(f"[KERNEL] Merging {len(rules)} Global Rules...")
        self.policy.merge_global_rules(rules)