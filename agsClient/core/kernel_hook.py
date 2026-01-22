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
    policy_signal = pyqtSignal() # Notify UI of policy changes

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
        # self.admin.start() # REMOVED: Managed by UI now
        
        self.is_running = True 
        self.active_popups = set()
        
        self.active_popups = set()
        
        # Batch stats to avoid flooding socket
        self.batch_upload = 0
        self.batch_download = 0
        self.batch_threats = 0
        self.last_sync = time.time()

    def toggle_engine(self, state):
        self.is_running = state

    def run(self):
        print("[SYSTEM] Kernel Engine Starting...")
        print("[SYSTEM] Ultra ML Engine Ready.")

        total, blocked = 0, 0

        try:
            # Capture BOTH Inbound and Outbound
            with pydivert.WinDivert("ip", priority=100) as w:
                for packet in w:

                    if not self.is_running:
                        w.send(packet)
                        continue

                    try:
                        total += 1

                        is_outbound = packet.is_outbound
                        direction_str = "OUT" if is_outbound else "IN"
                        
                        src = packet.src_addr
                        dst = packet.dst_addr
                        remote_ip = dst if is_outbound else src

                        src_port = packet.src_port if packet.src_port else 0
                        dst_port = packet.dst_port if packet.dst_port else 0
                        port_str = str(dst_port) if is_outbound else str(src_port)

                        if packet.tcp:
                            l4_proto = "TCP"
                        elif packet.udp:
                            l4_proto = "UDP"
                        elif packet.icmp:
                            l4_proto = "ICMP"
                        else:
                            l4_proto = "OTHER"

                        display_proto = get_service_name(l4_proto, int(port_str))

                        pid = getattr(packet, "process_id", None)
                        app = self.mapper.get_app(src_port if is_outbound else dst_port, pid)

                        ts = datetime.datetime.now().strftime("%H:%M:%S")
                        base_payload = [ts, direction_str, src, dst, app, display_proto, port_str]

                        # --------------------------------------------------
                        # 1. POLICY CHECK
                        # --------------------------------------------------
                        # Check against Remote IP
                        # For Port Check: If OUT, check dst_port. If IN, check src_port? 
                        # Or usually firewall blocks local port?
                        # Existing check_packet uses (remote_ip, remote_port, ...)
                        check_port = dst_port if is_outbound else src_port
                        check_ip = remote_ip
                        
                        if self.policy.check_packet(check_ip, check_port, l4_proto, app):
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
                            self.extractor.update(remote_ip, packet)
                            features_dict = self.extractor.extract(remote_ip, packet)

                            # 🔒 FIX 1: minimum packets before ML decides
                            if features_dict and features_dict.get("Total Fwd Packets", 0) >= 5:
                                try:
                                    result = predict(features_dict)
                                    threat_score = result["risk"] * 100
                                except Exception:
                                    threat_score = 0.0

                        # [NEW] HARDCODED TRIGGER FOR TESTING (SWARM IMMUNITY)
                        # "Add that logic alone i will ping and block it see this must be triggered by ml"
                        if remote_ip == "103.11.22.33":
                            threat_score = 99.9

                        # --------------------------------------------------
                        # 3. AI DECISION
                        # --------------------------------------------------
                        if threat_score > 85:
                            self.policy.enforce_rule(
                                remote_ip, "ANY", "ANY", "BLOCK", "ML_ULTRA"
                            )
                            blocked += 1
                            self.batch_threats += 1
                            
                            # --- SWARM IMMUNITY TRIGGER ---
                            # Notify Admin Server to block this IP globally
                            self.admin.report_threat(remote_ip, threat_score)

                            self.ai_signal.emit([
                                ts, remote_ip, app, f"{threat_score:.1f}%", "BLOCKED (AUTO)"
                            ])
                            self.packet_signal.emit(base_payload + ["AI BLOCK"])
                            self.stats_signal.emit(total, blocked)
                            continue

                        elif threat_score >= 65:
                            if remote_ip not in self.active_popups:
                                self.active_popups.add(remote_ip)
                                self.suspect_signal.emit(remote_ip, app, threat_score)
                                self.ai_signal.emit([
                                    ts, remote_ip, app,
                                    f"{threat_score:.1f}%", "SUSPICIOUS (PENDING)"
                                ])

                        else:
                            if total % 100 == 0:
                                self.ai_signal.emit([
                                    ts, remote_ip, app,
                                    f"{threat_score:.1f}%", "SAFE"
                                ])

                        # --------------------------------------------------
                        # 4. FINAL ALLOW (GUI SAFE)
                        # --------------------------------------------------
                        w.send(packet)
                        self.packet_signal.emit(base_payload + ["ALLOW"])
                        self.stats_signal.emit(total, blocked)
                        
                        # Accumulate Stats for Admin
                        if is_outbound:
                            self.batch_upload += 1
                        else:
                            self.batch_download += 1
                        
                        # Sync with Admin Server every 5 seconds
                        if time.time() - self.last_sync > 5:
                            self.admin.send_stats(self.batch_upload, self.batch_download, self.batch_threats)
                            self.batch_upload = 0
                            self.batch_download = 0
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
        self.policy_signal.emit()