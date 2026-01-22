import sys
import socket
import pyqtgraph as pg
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QStackedWidget, QLabel, QTableWidget, 
                             QHeaderView, QFrame, QTableWidgetItem, QLineEdit, 
                             QGridLayout, QMessageBox, QAbstractItemView, QComboBox, QDialog)
from PyQt6.QtCore import Qt, pyqtSlot, QPropertyAnimation, pyqtProperty, QEasingCurve, QRectF, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QBrush
from ui.styles import THEME, STYLESHEET
from core.utils import get_port_from_name
from core.admin_client import AdminClient  # NEW IMPORT

# --- 0. CUSTOM POPUP DIALOG ---
class ThreatDialog(QDialog):
    def __init__(self, ip, app, score, parent=None):
        super().__init__(parent)
        self.setWindowTitle("⚠️ SUSPICIOUS ACTIVITY DETECTED")
        self.setFixedSize(400, 250)
        self.setStyleSheet(f"background-color: #1e293b; color: white; border: 2px solid {THEME['danger']};")
        
        layout = QVBoxLayout(self)
        
        lbl_icon = QLabel("⚠️"); lbl_icon.setStyleSheet("font-size: 40px; margin-bottom: 10px;")
        lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl_icon)
        
        msg = QLabel(f"The AI Engine detected suspicious traffic.\n\nTarget: {ip}\nApp: {app}\nThreat Score: {score:.1f}%")
        msg.setStyleSheet("font-size: 14px; font-weight: bold; color: #e2e8f0;")
        msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(msg)
        
        btn_layout = QHBoxLayout()
        self.btn_block = QPushButton("⛔ BLOCK NOW")
        self.btn_block.setStyleSheet(f"background-color: {THEME['danger']}; padding: 10px; font-weight: bold;")
        self.btn_block.clicked.connect(self.accept) 
        
        self.btn_allow = QPushButton("✅ ALLOW")
        self.btn_allow.setStyleSheet(f"background-color: {THEME['success']}; padding: 10px; font-weight: bold; color: black;")
        self.btn_allow.clicked.connect(self.reject) 
        
        btn_layout.addWidget(self.btn_block)
        btn_layout.addWidget(self.btn_allow)
        layout.addLayout(btn_layout)

# --- 1. ANIMATED TOGGLE ---
class AnimatedToggle(QPushButton):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True); self.setFixedSize(60, 28); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._circle_pos = 3.0
        self.animation = QPropertyAnimation(self, b"circle_pos", self)
        self.animation.setEasingCurve(QEasingCurve.Type.InOutCubic); self.animation.setDuration(200)
    @pyqtProperty(float)
    def circle_pos(self): return self._circle_pos
    @circle_pos.setter
    def circle_pos(self, pos): self._circle_pos = pos; self.update()
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QColor(THEME['success']) if self.isChecked() else QColor("#334155")
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(c))
        p.drawRoundedRect(0, 0, self.width(), self.height(), 14, 14)
        p.setBrush(QBrush(QColor("white"))); p.drawEllipse(QRectF(self._circle_pos, 3, 22, 22)); p.end()
    def nextCheckState(self):
        super().nextCheckState(); self.animation.stop()
        self.animation.setStartValue(self._circle_pos)
        self.animation.setEndValue(self.width() - 26 if self.isChecked() else 3.0); self.animation.start()

# --- 2. THREAT DONUT CHART ---
class ThreatPieChart(FigureCanvas):
    def __init__(self):
        self.fig, self.ax = plt.subplots(figsize=(3, 3), facecolor=THEME['panel'])
        super().__init__(self.fig); self.update_chart(1, 0)
    def update_chart(self, benign, attacks):
        self.ax.clear(); self.ax.set_facecolor(THEME['panel'])
        self.ax.pie([benign if benign > 0 else 1, attacks], labels=['SAFE', 'THREATS'], 
                    autopct='%1.1f%%', colors=[THEME['success'], THEME['danger']], startangle=90, 
                    textprops={'color':"white", 'weight':'bold', 'fontsize': 9}, 
                    wedgeprops={'edgecolor': THEME['bg'], 'linewidth': 2})
        self.ax.add_artist(plt.Circle((0,0), 0.70, fc=THEME['panel']))
        self.ax.axis('equal'); self.draw()

# --- 3. MAIN WINDOW ---
class MainWindow(QMainWindow):
    status_signal = pyqtSignal(str) # Signal for thread-safe UI updates

    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        self.live_paused = False
        
        # --- NEW: Init Network Client ---
        # USE SHARED INSTANCE FROM KERNEL
        self.admin_client = self.engine.admin
        
        # Bridge the callback to the Qt Signal
        self.admin_client.on_status_change = self._handle_status_change
        self.status_signal.connect(self.update_connection_status)

        self.setWindowTitle("AEGIS CORE - Command Center"); self.resize(1400, 850)
        self.setStyleSheet(STYLESHEET)

        # Load Stats
        try:
            db_stats = self.engine.policy.store.fetch_stats()
            self.scan_offset = db_stats[0] if db_stats else 0
            self.block_offset = db_stats[1] if db_stats else 0
        except: self.scan_offset = 0; self.block_offset = 0
        self.live_scan = 0; self.live_block = 0; self.benign_live = 0; self.attack_live = 0

        self.proto_keys = ['HTTP', 'HTTPS', 'DNS', 'TCP', 'UDP', 'OTHER']
        self.proto_map = {k: 0 for k in self.proto_keys}

        main = QWidget(); self.setCentralWidget(main); lay = QHBoxLayout(main)
        lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)
        
        # Sidebar
        side_frame = QFrame(); side_frame.setStyleSheet(f"background-color: #0f172a; border-right: 1px solid {THEME['border']};")
        side_frame.setFixedWidth(240)
        side = QVBoxLayout(side_frame); side.setContentsMargins(10, 30, 10, 30); side.setSpacing(10)
        title = QLabel("AEGIS CORE"); title.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {THEME['primary']}; margin-bottom: 20px;")
        side.addWidget(title, alignment=Qt.AlignmentFlag.AlignCenter)
        self.btns = []
        
        # Navigation Items - ADDED NETWORK ADMIN
        nav_items = [("Dashboard", 0), ("Live Traffic", 1), ("Audit Logs", 2), 
                     ("Policy Engine", 3), ("AI Monitor", 4), ("Network Admin", 5)]
        
        for t, i in nav_items:
            b = QPushButton(t); b.setObjectName("NavBtn"); b.setCheckable(True); b.setFixedHeight(50)
            b.clicked.connect(lambda _, x=i, btn=b: self.switch_page(x, btn))
            side.addWidget(b); self.btns.append(b)
        self.btns[0].setChecked(True)
        side.addStretch(); lay.addWidget(side_frame)

        # Content
        content_area = QWidget(); content_lay = QVBoxLayout(content_area)
        content_lay.setContentsMargins(30, 30, 30, 30)
        self.pages = QStackedWidget(); content_lay.addWidget(self.pages); lay.addWidget(content_area)

        # Init All Tabs
        self._init_dashboard()
        self._init_live()
        self._init_audit()
        self._init_policy()
        self._init_ai_monitor()
        self._init_admin_tab() # NEW TAB

        self.engine.packet_signal.connect(self.dispatch)
        self.engine.stats_signal.connect(self.update_live_stats)
        
        self.engine.ai_signal.connect(self.dispatch_ai)
        self.engine.suspect_signal.connect(self.show_threat_popup)
        self.engine.policy_signal.connect(self.refresh_policy_ui) # Connect Policy Signal

    def switch_page(self, idx, btn):
        self.pages.setCurrentIndex(idx)
        for b in self.btns: b.setChecked(False)
        btn.setChecked(True)

    # --- DASHBOARD ---
    def _init_dashboard(self):
        p = QWidget(); l = QVBoxLayout(p); l.setSpacing(20)
        r1 = QHBoxLayout(); r1.setSpacing(20)
        
        g_panel = QFrame(); g_panel.setObjectName("Panel"); g_lay = QVBoxLayout(g_panel)
        self.graph = pg.PlotWidget(title="LIVE PROTOCOL ANALYZER")
        self.graph.setBackground(THEME['panel'])
        self.graph.getPlotItem().hideAxis('bottom'); self.graph.getPlotItem().hideAxis('left')
        self.graph.setYRange(0, 15)
        self.bar_x = [1, 2, 3, 4, 5, 6]; self.bar_y = [0, 0, 0, 0, 0, 0]
        brushes = [QColor("#ef4444"), QColor("#22c55e"), QColor("#e879f9"), QColor("#38bdf8"), QColor("#facc15"), QColor("#94a3b8")]
        self.bars = pg.BarGraphItem(x=self.bar_x, height=self.bar_y, width=0.6, brushes=brushes)
        self.graph.addItem(self.bars)
        
        leg = QHBoxLayout()
        labels = ["HTTP", "HTTPS", "DNS", "TCP", "UDP", "OTHER"]
        colors = ["#ef4444", "#22c55e", "#e879f9", "#38bdf8", "#facc15", "#94a3b8"]
        for name, col in zip(labels, colors):
            lbl = QLabel(f"◼ {name}"); lbl.setStyleSheet(f"color: {col}; font-weight: bold; font-size: 11px;")
            leg.addWidget(lbl, alignment=Qt.AlignmentFlag.AlignCenter)
        g_lay.addWidget(self.graph); g_lay.addLayout(leg); r1.addWidget(g_panel, 2)

        p_panel = QFrame(); p_panel.setObjectName("Panel"); p_lay = QVBoxLayout(p_panel)
        p_lay.addWidget(QLabel("THREAT DISTRIBUTION"), alignment=Qt.AlignmentFlag.AlignCenter)
        self.pie = ThreatPieChart(); p_lay.addWidget(self.pie)
        r1.addWidget(p_panel, 1); l.addLayout(r1, 2)

        r2 = QHBoxLayout(); r2.setSpacing(20)
        self.lbl_scan = self._hud_card(r2, "PACKETS SCANNED", str(self.scan_offset), THEME['success'])
        self.lbl_blk = self._hud_card(r2, "THREATS BLOCKED", str(self.block_offset), THEME['danger'])
        c_panel = QFrame(); c_panel.setObjectName("Panel"); c_lay = QVBoxLayout(c_panel)
        c_lay.addWidget(QLabel("AI ENGINE STATUS"), alignment=Qt.AlignmentFlag.AlignCenter)
        self.tg = AnimatedToggle(); self.tg.setChecked(True); self.tg.toggled.connect(self.engine.toggle_engine)
        c_lay.addWidget(self.tg, alignment=Qt.AlignmentFlag.AlignCenter)
        r2.addWidget(c_panel); l.addLayout(r2, 1); self.pages.addWidget(p)

    def _hud_card(self, layout, title, val, color):
        f = QFrame(); f.setObjectName("Panel"); v = QVBoxLayout(f)
        t = QLabel(title); t.setStyleSheet(f"color: {THEME['text_dim']}; font-size: 12px; font-weight: bold;")
        l = QLabel(val); l.setStyleSheet(f"color: {color}; font-size: 36px; font-weight: bold; font-family: 'Consolas';")
        v.addWidget(t); v.addWidget(l); layout.addWidget(f); return l

    # --- LIVE TRAFFIC ---
    def _init_live(self):
        p = QWidget(); l = QVBoxLayout(p); l.setSpacing(15)
        ctrl_bar = QHBoxLayout()
        self.search = QLineEdit(); self.search.setPlaceholderText("Search IP, Port, or Protocol...")
        self.search.textChanged.connect(self._filter_live)
        
        self.combo_filter_proto = QComboBox()
        self.combo_filter_proto.addItems(["All Protos", "TCP", "UDP", "DNS", "HTTP", "HTTPS", "ICMP"])
        self.combo_filter_proto.setStyleSheet(f"background: #1e293b; color: white; padding: 5px; border: 1px solid {THEME['border']};")
        self.combo_filter_proto.currentIndexChanged.connect(self._filter_live)
        
        self.combo_filter_dir = QComboBox()
        self.combo_filter_dir.addItems(["All Dirs", "IN", "OUT"])
        self.combo_filter_dir.setStyleSheet(f"background: #1e293b; color: white; padding: 5px; border: 1px solid {THEME['border']};")
        self.combo_filter_dir.currentIndexChanged.connect(self._filter_live)

        self.combo_filter_status = QComboBox()
        self.combo_filter_status.addItems(["All Status", "ALLOW", "BLOCK"])
        self.combo_filter_status.setStyleSheet(f"background: #1e293b; color: white; padding: 5px; border: 1px solid {THEME['border']};")
        self.combo_filter_status.currentIndexChanged.connect(self._filter_live)
        
        self.btn_pause = QPushButton("⏸ PAUSE"); self.btn_pause.setFixedSize(120, 35)
        self.btn_pause.setObjectName("Danger")
        self.btn_pause.clicked.connect(self.toggle_live_capture)
        self.btn_pause.setStyleSheet(f"background-color: #d97706; border: 1px solid #b45309; color: white;")

        ctrl_bar.addWidget(self.search, 3); ctrl_bar.addWidget(self.combo_filter_proto, 1)
        ctrl_bar.addWidget(self.combo_filter_dir, 1); ctrl_bar.addWidget(self.combo_filter_status, 1)
        ctrl_bar.addWidget(self.btn_pause); l.addLayout(ctrl_bar)
        
        self.live_t = self._tbl(["TIME", "DIR", "SOURCE IP", "DEST IP", "APP", "PROTO", "PORT", "STATUS"])
        l.addWidget(self.live_t); self.pages.addWidget(p)

    def toggle_live_capture(self):
        self.live_paused = not self.live_paused
        if self.live_paused:
            self.btn_pause.setText("▶️ RESUME"); self.btn_pause.setStyleSheet(f"background-color: {THEME['success']}; border: 1px solid {THEME['success']}; color: black;") 
        else:
            self.btn_pause.setText("⏸ PAUSE"); self.btn_pause.setStyleSheet(f"background-color: #d97706; border: 1px solid #b45309; color: white;")

    # --- FILTER LOGIC ---
    def _filter_live(self):
        txt = self.search.text().lower()
        f_proto = self.combo_filter_proto.currentText()
        f_dir = self.combo_filter_dir.currentText()
        f_stat = self.combo_filter_status.currentText()
        
        for i in range(self.live_t.rowCount()):
            show_row = True
            if txt:
                row_match = False
                for j in range(self.live_t.columnCount()):
                    item = self.live_t.item(i, j)
                    if item and txt in item.text().lower(): row_match = True; break
                if not row_match: show_row = False
            if show_row and f_proto != "All Protos":
                if f_proto not in self.live_t.item(i, 5).text(): show_row = False
            if show_row and f_dir != "All Dirs":
                if f_dir not in self.live_t.item(i, 1).text(): show_row = False
            if show_row and f_stat != "All Status":
                if f_stat not in self.live_t.item(i, 7).text(): show_row = False
            self.live_t.setRowHidden(i, not show_row)

    # --- AUDIT LOGS ---
    def _init_audit(self):
        p = QWidget(); l = QVBoxLayout(p); l.setSpacing(15)
        l.addWidget(QLabel("AUDIT HISTORY (Policy Changes Only)"), alignment=Qt.AlignmentFlag.AlignLeft)
        self.audit_t = self._tbl(["TIME", "TARGET IP", "PROTOCOL", "PORT", "ACTION"])
        l.addWidget(self.audit_t)
        try:
            for log in reversed(self.engine.policy.store.fetch_logs(50)):
                action_text = str(log[5]).upper()
                if any(k in action_text for k in ["MANUAL", "POLICY", "REMOVED", "DETECTED", "BLOCK", "DOMAIN", "ALLOW"]):
                    action_str = f"{log[5]} ({log[1]})"
                    self.audit_log_ui(log[0], log[3], log[4], "N/A", action_str, save=False)
        except: pass
        self.pages.addWidget(p)

    # --- POLICY TAB ---
    def _init_policy(self):
        p = QWidget(); l = QVBoxLayout(p); l.setSpacing(15)
        l.addWidget(QLabel("ACTIVE FILTER RULES"), alignment=Qt.AlignmentFlag.AlignLeft)
        
        self.pol_t = self._tbl(["TARGET", "PORT/TYPE", "PROTO", "ACTION", "SOURCE"])
        l.addWidget(self.pol_t)
        
        # Load IPs
        try:
            for r in self.engine.policy.store.fetch_all_rules(): 
                self._add_row(self.pol_t, list(r))
        except: pass

        # Load DOMAINS
        try:
            for d in self.engine.policy.store.fetch_domains():
                # [Domain, N/A, DOMAIN, BLOCK, Source]
                self._add_row(self.pol_t, [d[0], "N/A", "DOMAIN", "BLOCK", d[1]])
        except: pass

        c = QFrame(); c.setObjectName("Panel"); cl = QHBoxLayout(c); cl.setContentsMargins(10,10,10,10)
        
        self.inp_ip = QLineEdit(); self.inp_ip.setPlaceholderText("Target IP or Domain")
        self.inp_port = QLineEdit(); self.inp_port.setPlaceholderText("Port"); self.inp_port.setFixedWidth(80)
        
        self.combo_proto = QComboBox()
        self.combo_proto.addItems(["Select...", "DOMAIN", "ANY", "TCP", "UDP", "ICMP", "HTTP", "HTTPS", "DNS"])
        self.combo_proto.setStyleSheet(f"background: #0f172a; border: 1px solid {THEME['border']}; color: white; padding: 5px;")
        self.combo_proto.currentTextChanged.connect(self.auto_fill_port)
        
        b1 = QPushButton("ADD RULE"); b1.setObjectName("Danger"); b1.clicked.connect(self.add_rule)
        b2 = QPushButton("DELETE"); b2.setObjectName("Primary"); b2.clicked.connect(self.del_rule)
        cl.addWidget(self.inp_ip, 2); cl.addWidget(self.inp_port); cl.addWidget(self.combo_proto, 1); cl.addWidget(b1); cl.addWidget(b2); l.addWidget(c); self.pages.addWidget(p)

    # --- AI MONITOR TAB ---
    def _init_ai_monitor(self):
        p = QWidget(); l = QVBoxLayout(p); l.setSpacing(15)
        # 1. Header
        head = QLabel("🧠 NEURAL NETWORK MONITOR"); head.setStyleSheet(f"font-size: 16px; color: {THEME['primary']}; font-weight: bold;")
        l.addWidget(head)
        # 2. Table
        self.ai_t = self._tbl(["TIME", "TARGET IP", "APP", "CONFIDENCE", "DECISION"])
        l.addWidget(self.ai_t)
        self.pages.addWidget(p)

    # --- NEW: NETWORK ADMIN TAB ---
    def _init_admin_tab(self):
        p = QWidget(); l = QVBoxLayout(p); l.setSpacing(20)
        l.setContentsMargins(40, 40, 40, 40)

        # 1. Header
        header = QLabel("🔗 CENTRAL COMMAND CONNECTION")
        header.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {THEME['primary']};")
        l.addWidget(header)

        # 2. Connection Form Panel
        form_frame = QFrame(); form_frame.setObjectName("Panel")
        form_lay = QGridLayout(form_frame); form_lay.setVerticalSpacing(15)

        # Inputs
        self.inp_server_ip = QLineEdit(); self.inp_server_ip.setPlaceholderText("Admin Server IP (e.g., 192.168.1.50)")
        self.inp_server_port = QLineEdit(); self.inp_server_port.setText("5000")
        self.inp_client_name = QLineEdit(); self.inp_client_name.setText(socket.gethostname())
        
        # Labels
        form_lay.addWidget(QLabel("Server IP:"), 0, 0)
        form_lay.addWidget(self.inp_server_ip, 0, 1)
        form_lay.addWidget(QLabel("Port:"), 1, 0)
        form_lay.addWidget(self.inp_server_port, 1, 1)
        form_lay.addWidget(QLabel("Device Name:"), 2, 0)
        form_lay.addWidget(self.inp_client_name, 2, 1)

        l.addWidget(form_frame)

        # 3. Status & Buttons
        btn_lay = QHBoxLayout()
        self.btn_connect = QPushButton("CONNECT TO ADMIN")
        self.btn_connect.setStyleSheet(f"background-color: {THEME['primary']}; color: black; font-weight: bold; padding: 12px;")
        self.btn_connect.clicked.connect(self.connect_to_admin)
        
        self.lbl_status = QLabel("STATUS: DISCONNECTED")
        self.lbl_status.setStyleSheet("color: #94a3b8; font-weight: bold; font-size: 14px;")
        
        btn_lay.addWidget(self.btn_connect)
        l.addLayout(btn_lay)
        l.addWidget(self.lbl_status, alignment=Qt.AlignmentFlag.AlignCenter)
        
        l.addStretch() # Push everything up
        self.pages.addWidget(p)
        
        # Load saved config
        self._load_network_config()

    def _load_network_config(self):
        cfg = self.engine.policy.store.get_server_config()
        if cfg:
            # 1. Fill the boxes from Database
            saved_ip = cfg.get('server_ip', '')
            self.inp_server_ip.setText(saved_ip)
            self.inp_server_port.setText(cfg.get('server_port', '5000'))
            self.inp_client_name.setText(cfg.get('client_name', socket.gethostname()))
            
            # 2. NEW: Auto-Connect if an IP was saved
            # if saved_ip:
            #     print(f"[SYSTEM] Auto-connecting to {saved_ip}...")
            #     self.connect_to_admin()

    def connect_to_admin(self):
        ip = self.inp_server_ip.text().strip()
        port = self.inp_server_port.text().strip()
        name = self.inp_client_name.text().strip()

        if not ip or not port:
            QMessageBox.warning(self, "Input Error", "Please enter IP and Port.")
            return

        # 1. Save Config
        self.engine.policy.store.save_server_config(ip, port, name)
        
        # 2. Configure Client
        self.admin_client.configure(ip, port, name)
        
        # 3. Connect (Async)
        self.lbl_status.setText("STATUS: CONNECTING...")
        self.lbl_status.setStyleSheet("color: #facc15; font-weight: bold;")
        self.btn_connect.setEnabled(False)
        self.repaint() 

        # Start the background loop - it will update status via signal
        self.admin_client.start()

    # --- HELPERS ---
    def _tbl(self, h):
        t = QTableWidget(0, len(h)); t.setHorizontalHeaderLabels(h)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        t.verticalHeader().setVisible(False); t.setShowGrid(False)
        t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        t.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        return t

    def auto_fill_port(self, text):
        if text == "DOMAIN":
            self.inp_port.setText("N/A")
            self.inp_port.setEnabled(False)
        else:
            self.inp_port.setEnabled(True)
            port, proto = get_port_from_name(text)
            if port: self.inp_port.setText(str(port))

    def add_rule(self):
        target = self.inp_ip.text().strip()
        port_txt = self.inp_port.text().strip()
        selected = self.combo_proto.currentText()
        
        if not target or selected == "Select...": return

        if selected == "DOMAIN":
            if self.engine.policy.block_domain(target, "USER"):
                self._add_row(self.pol_t, [target, "N/A", "DOMAIN", "BLOCK", "USER"])
                self.audit_log_ui("Now", target, "DNS", "N/A", "DOMAIN BLOCKED")
                self.inp_ip.clear()
            else:
                QMessageBox.warning(self, "Error", "Domain already blocked or invalid.")
        else:
            mapped_port, mapped_proto = get_port_from_name(selected)
            final_port = port_txt; final_proto = selected
            if mapped_port: final_port = str(mapped_port); final_proto = mapped_proto
            if not final_port: final_port = "ANY"
            if not mapped_proto and final_proto not in ["TCP", "UDP", "ICMP", "ANY"]: final_proto = "TCP"

            if self.engine.policy.store.add_rule(target, final_port, final_proto, "BLOCK", "USER"):
                self.engine.policy.enforce_rule(target, final_port, final_proto, "BLOCK", "USER")
                self._add_row(self.pol_t, [target, final_port, final_proto, "BLOCK", "USER"])
                self.audit_log_ui("Now", target, final_proto, final_port, "MANUAL BLOCK")
                self.inp_ip.clear(); self.inp_port.clear()
            else: 
                QMessageBox.warning(self, "Duplicate", "Rule exists!")

    def del_rule(self):
        r = self.pol_t.currentRow()
        if r >= 0:
            # 1. Check Source (Protection)
            try:
                source = self.pol_t.item(r, 4).text()
                if "GLOBAL" in source or "ADMIN" in source:
                    QMessageBox.warning(self, "Access Denied", "This rule is enforced by the Admin Server and cannot be removed locally.")
                    return
            except: pass

            target = self.pol_t.item(r, 0).text()
            port = self.pol_t.item(r, 1).text()
            proto = self.pol_t.item(r, 2).text()
            if proto == "DOMAIN":
                self.engine.policy.unblock_domain(target)
                self.audit_log_ui("Now", target, "DNS", "N/A", "DOMAIN UNBLOCKED")
            else:
                self.engine.policy.remove_rule(target, port, proto)
                self.audit_log_ui("Now", target, proto, port, "RULE REMOVED")
            self.pol_t.removeRow(r)

    # --- DISPATCH LOGIC ---
    @pyqtSlot(list)
    def dispatch(self, row):
        raw_proto = row[5].upper()
        target_key = "OTHER"
        if "HTTP" in raw_proto and "HTTPS" not in raw_proto: target_key = "HTTP"
        elif "HTTPS" in raw_proto: target_key = "HTTPS"
        elif "DNS" in raw_proto: target_key = "DNS"
        elif "TCP" in raw_proto: target_key = "TCP"
        elif "UDP" in raw_proto: target_key = "UDP"
        self.proto_map[target_key] += 1
        for k in self.proto_keys: self.proto_map[k] = max(0, self.proto_map[k] - 0.2)
        self.bars.setOpts(height=[self.proto_map[k] for k in self.proto_keys])

        if not self.live_paused: self._add_colored_row(self.live_t, row)

        status = row[7]
        if "AI BLOCK" in status:
            self.audit_log_ui(row[0], row[3], row[5], row[6], "THREAT DETECTED (AI)")
            target_ip = row[3]
            already_shown = False
            for i in range(self.pol_t.rowCount()):
                if self.pol_t.item(i, 0).text() == target_ip:
                    already_shown = True
                    break
            if not already_shown:
                self._add_row(self.pol_t, [target_ip, "ANY", "ANY", "BLOCK", "AI_AUTO"])

        if "BLOCK" in status: self.attack_live += 1
        else: self.benign_live += 1
        if (self.benign_live+self.attack_live)%10==0: self.pie.update_chart(self.benign_live, self.attack_live)

    # --- NEW SLOTS ---
    @pyqtSlot(list)
    def dispatch_ai(self, row):
        self._add_colored_row(self.ai_t, row)

    @pyqtSlot(str, str, float)
    def show_threat_popup(self, ip, app, score):
        dlg = ThreatDialog(ip, app, score, self)
        if dlg.exec():
            self.engine.policy.enforce_rule(ip, "ANY", "ANY", "BLOCK", "USER_POPUP")
            self._add_colored_row(self.audit_t, ["Now", ip, "ANY", "ANY", "MANUAL BLOCK (Popup)"])
            self._add_row(self.pol_t, [ip, "ANY", "ANY", "BLOCK", "USER_POPUP"])

    def audit_log_ui(self, time, target, proto, port, action, save=True):
        self.audit_t.insertRow(0)
        bg = QColor(THEME['bg']); fg = QColor(THEME['text'])
        # COLOR LOGIC
        if "UNBLOCK" in action or "REMOVED" in action or "ALLOW" in action:
            fg = QColor(THEME['success'])
        elif "BLOCK" in action or "DETECTED" in action:
            fg = QColor(THEME['danger'])
        data = [time, target, proto, port, action]
        for i, val in enumerate(data):
            it = QTableWidgetItem(str(val)); it.setForeground(QBrush(fg)); it.setBackground(QBrush(bg))
            self.audit_t.setItem(0, i, it)
        if save: self.engine.policy.store.log_event("SYSTEM", "N/A", target, proto, action)

    def _add_colored_row(self, t, d):
        t.insertRow(0); bg = QColor(THEME['panel']); fg = QColor(THEME['text_dim'])
        direction = str(d[1]); status = str(d[-1])
        for i, v in enumerate(d):
            it = QTableWidgetItem(str(v)); it.setBackground(QBrush(bg)); it.setForeground(QBrush(fg))
            
            # 1. Row-wide Status Color
            if "BLOCK" in status: it.setForeground(QBrush(QColor(THEME['danger'])))
            elif "SAFE" in status: it.setForeground(QBrush(QColor(THEME['success'])))
            elif "SUSPICIOUS" in status: it.setForeground(QBrush(QColor("#facc15")))
            elif "ALLOW" in status: it.setForeground(QBrush(QColor(THEME['success'])))

            # 2. Direction Column Override (Distinct Colors)
            if i == 1:
                if "OUT" in direction: it.setForeground(QBrush(QColor("#f59e0b"))) # Orange
                elif "IN" in direction: it.setForeground(QBrush(QColor("#06b6d4"))) # Cyan
            
            t.setItem(0, i, it)
        if t.rowCount()>150: t.removeRow(150)

    def _add_row(self, t, d):
        t.insertRow(0); 
        for i,v in enumerate(d): t.setItem(0,i,QTableWidgetItem(str(v)))

    @pyqtSlot(int, int)
    def update_live_stats(self, s, b):
        self.lbl_scan.setText(str(self.scan_offset + s))
        self.lbl_blk.setText(str(self.block_offset + b))

    @pyqtSlot(str)
    def update_connection_status(self, status_msg):
        self.lbl_status.setText(f"STATUS: {status_msg}")
        if "Blocked" in status_msg or "Failed" in status_msg:
            self.lbl_status.setStyleSheet(f"color: {THEME['danger']}; font-weight: bold; font-size: 14px;")
        elif "Connected" in status_msg:
             self.lbl_status.setStyleSheet(f"color: {THEME['success']}; font-weight: bold; font-size: 14px;")
             self.btn_connect.setEnabled(False) # Ensure disabled while connected
        elif "Pending" in status_msg:
             self.lbl_status.setStyleSheet(f"color: #facc15; font-weight: bold; font-size: 14px;")
        
        if "Blocked" in status_msg or "Failed" in status_msg or "Disconnected" in status_msg:
             self.btn_connect.setEnabled(True)
             self.btn_connect.setText("CONNECT TO ADMIN")

    @pyqtSlot()
    def refresh_policy_ui(self):
        """ Reloads Policy and Audit tables from DB """
        # 1. Refresh Policy Table
        self.pol_t.setRowCount(0)
        try:
            # IPs
            for r in self.engine.policy.store.fetch_all_rules(): 
                self._add_row(self.pol_t, list(r))
            # Domains
            for d in self.engine.policy.store.fetch_domains():
                self._add_row(self.pol_t, [d[0], "N/A", "DOMAIN", "BLOCK", d[1]])
        except: pass
        
        # 2. Refresh Audit Table
        self.audit_t.setRowCount(0)
        try:
            for log in reversed(self.engine.policy.store.fetch_logs(50)):
                # Reuse existing audit UI logic
                action_str = f"{log[5]} ({log[1]})"
                self.audit_log_ui(log[0], log[2], log[3], log[4], action_str, save=False)
        except: pass

    def _handle_status_change(self, msg):
        """ Runs in background thread, emits info to main thread """
        self.status_signal.emit(msg)

    def closeEvent(self, event):
        try: self.engine.policy.store.update_stats(self.live_scan, self.live_block)
        except: pass
        event.accept()