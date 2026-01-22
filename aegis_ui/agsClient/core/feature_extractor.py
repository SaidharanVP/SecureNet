import numpy as np
import time
from collections import deque

class FeatureExtractor:
    def __init__(self):
        self.flow_history = {} 

    def update(self, ip, packet):

        now = time.time()
        for k in list(self.flow_history.keys()):
            if now - self.flow_history[k]["start_time"] > 300:  # 5 min TTL
                del self.flow_history[k]
                
        if ip not in self.flow_history:
            self.flow_history[ip] = {
                "start_time": time.time(),
                "ts": deque(maxlen=100),       
                "fwd_sizes": deque(maxlen=100),
                "total_fwd_pkts": 0, "total_fwd_len": 0,
                "flags": {"FIN": 0, "SYN": 0, "RST": 0, "PSH": 0, "ACK": 0, "URG": 0, "CWE": 0, "ECE": 0},
                "init_win_fwd": 0
            }
            
        data = self.flow_history[ip]
        data["ts"].append(time.time())
        data["fwd_sizes"].append(len(packet.payload))
        data["total_fwd_pkts"] += 1
        data["total_fwd_len"] += len(packet.payload)
        
        if packet.tcp:
            if data["total_fwd_pkts"] == 1: data["init_win_fwd"] = packet.tcp.window_size
            if packet.tcp.fin: data["flags"]["FIN"] += 1
            if packet.tcp.syn: data["flags"]["SYN"] += 1
            if packet.tcp.rst: data["flags"]["RST"] += 1
            if packet.tcp.psh: data["flags"]["PSH"] += 1
            if packet.tcp.ack: data["flags"]["ACK"] += 1
            if packet.tcp.urg: data["flags"]["URG"] += 1
            if packet.tcp.cwr: data["flags"]["CWE"] += 1
            if packet.tcp.ece: data["flags"]["ECE"] += 1

    def extract(self, ip, packet):
        if ip not in self.flow_history: return None
        d = self.flow_history[ip]
        ts = list(d["ts"])
        sz = list(d["fwd_sizes"])
        
        dur = (ts[-1] - d["start_time"]) * 1e6
        iat = np.diff(ts) * 1e6 if len(ts) > 1 else [0]
        
        # Mapping exactly to your dataset columns
        return {
            "Destination Port": packet.dst_port if packet.tcp or packet.udp else 0,
            "Flow Duration": dur,
            "Total Fwd Packets": d["total_fwd_pkts"],
            "Total Length of Fwd Packets": d["total_fwd_len"],
            "Fwd Packet Length Max": np.max(sz),
            "Fwd Packet Length Min": np.min(sz),
            "Fwd Packet Length Mean": np.mean(sz),
            "Fwd Packet Length Std": np.std(sz),
            "Flow IAT Mean": np.mean(iat),
            "Flow IAT Std": np.std(iat),
            "Flow IAT Max": np.max(iat),
            "Flow IAT Min": np.min(iat),
            "Fwd IAT Total": dur,
            "FIN Flag Count": d["flags"]["FIN"],
            "SYN Flag Count": d["flags"]["SYN"],
            "ACK Flag Count": d["flags"]["ACK"],
            "PSH Flag Count": d["flags"]["PSH"],
            "Init_Win_bytes_forward": d["init_win_fwd"],
            "act_data_pkt_fwd": d["total_fwd_pkts"]
        }