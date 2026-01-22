import sqlite3
import os

class PolicyStore:
    def __init__(self, db_path="firewall_data.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            # 1. Existing IP Rules Table
            c.execute("""CREATE TABLE IF NOT EXISTS rules 
                         (target TEXT, port TEXT, proto TEXT, type TEXT, source TEXT, 
                         UNIQUE(target, port, proto))""")
            
            # 2. Domain Rules Table (Host File)
            c.execute("""CREATE TABLE IF NOT EXISTS domains 
                         (domain TEXT PRIMARY KEY, source TEXT)""")
            
            # 3. Stats & Logs
            c.execute("CREATE TABLE IF NOT EXISTS stats (scanned INTEGER, blocked INTEGER)")
            c.execute("CREATE TABLE IF NOT EXISTS logs (time TEXT, direction TEXT, target TEXT, proto TEXT, port TEXT, action TEXT)")
            
            # 4. NEW: Server Config Table (For Admin Connection)
            c.execute("""CREATE TABLE IF NOT EXISTS server_config 
                         (key TEXT PRIMARY KEY, value TEXT)""")
            
            # Init stats if empty
            c.execute("SELECT count(*) FROM stats")
            if c.fetchone()[0] == 0:
                c.execute("INSERT INTO stats VALUES (0, 0)")
            conn.commit()

    # --- IP RULE METHODS ---
    def add_rule(self, target, port, proto, r_type, source):
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.cursor().execute("INSERT INTO rules VALUES (?, ?, ?, ?, ?)", 
                                      (target, port, proto, r_type, source))
                conn.commit()
            return True
        except sqlite3.IntegrityError: return False

    def remove_rule(self, target, port, proto):
        with sqlite3.connect(self.db_path) as conn:
            conn.cursor().execute("DELETE FROM rules WHERE target=? AND port=? AND proto=?", 
                                  (target, port, proto))
            conn.commit()

    def fetch_all_rules(self):
        with sqlite3.connect(self.db_path) as conn:
            return conn.cursor().execute("SELECT * FROM rules").fetchall()

    # --- DOMAIN METHODS ---
    def add_domain(self, domain, source="USER"):
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.cursor().execute("INSERT INTO domains VALUES (?, ?)", (domain, source))
                conn.commit()
            return True
        except sqlite3.IntegrityError: return False

    def remove_domain(self, domain):
        with sqlite3.connect(self.db_path) as conn:
            conn.cursor().execute("DELETE FROM domains WHERE domain=?", (domain,))
            conn.commit()

    def fetch_domains(self):
        with sqlite3.connect(self.db_path) as conn:
            return conn.cursor().execute("SELECT * FROM domains").fetchall()

    # --- NEW: SERVER CONFIG METHODS ---
    def save_server_config(self, ip, port, name):
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            c.execute("REPLACE INTO server_config VALUES ('server_ip', ?)", (ip,))
            c.execute("REPLACE INTO server_config VALUES ('server_port', ?)", (port,))
            c.execute("REPLACE INTO server_config VALUES ('client_name', ?)", (name,))
            conn.commit()

    def get_server_config(self):
        config = {}
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.cursor().execute("SELECT key, value FROM server_config").fetchall()
            for key, val in rows:
                config[key] = val
        return config

    # --- LOGS & STATS ---
    def log_event(self, direction, target, proto, port, action):
        import datetime
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with sqlite3.connect(self.db_path) as conn:
            conn.cursor().execute("INSERT INTO logs VALUES (?, ?, ?, ?, ?, ?)", 
                                  (ts, direction, target, proto, port, action))
            conn.commit()

    def fetch_logs(self, limit=50):
        with sqlite3.connect(self.db_path) as conn:
            return conn.cursor().execute("SELECT * FROM logs ORDER BY rowid DESC LIMIT ?", (limit,)).fetchall()

    def update_stats(self, s, b):
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            c.execute("UPDATE stats SET scanned = scanned + ?, blocked = blocked + ?", (s, b))
            conn.commit()

    def fetch_stats(self):
        with sqlite3.connect(self.db_path) as conn:
            return conn.cursor().execute("SELECT * FROM stats").fetchone()