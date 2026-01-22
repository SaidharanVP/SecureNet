import sqlite3
import time
import random

DB_PATH = "aegis_data.db"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        
        # 1. Clients Table (Updated Schema)
        c.execute("""CREATE TABLE IF NOT EXISTS clients 
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                      ip TEXT UNIQUE, name TEXT, status TEXT, 
                      type TEXT, os TEXT, last_seen TEXT,
                      is_approved INTEGER DEFAULT 0,
                      is_blocked INTEGER DEFAULT 0,
                      access_token TEXT)""")

        # 2. Rules Table (Supports GLOBAL or Client IP scope)
        # Note: Added 'remarks' column for Swarm Immunity attribution
        c.execute("""CREATE TABLE IF NOT EXISTS rules 
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                      target TEXT, rule_type TEXT, scope TEXT, date_added TEXT, remarks TEXT)""")

        # 3. Client Traffic History (For detailed graphs)
        c.execute("DROP TABLE IF EXISTS client_traffic") # Reset for schema change
        c.execute("""CREATE TABLE IF NOT EXISTS client_traffic 
                     (timestamp REAL, client_ip TEXT, upload INTEGER, download INTEGER, threats INTEGER)""")
        
        # 4. Global Stats History (For main area chart)
        c.execute("""CREATE TABLE IF NOT EXISTS global_stats 
                     (timestamp REAL, active_clients INTEGER, total_threats INTEGER)""")
        
        conn.commit()

# --- CLIENTS ---
def upsert_client(ip, name, status, device_type="server", os_info="Linux", token=None):
    """ Updates client status or adds new client """
    date = time.strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_PATH) as conn:
        # Check if exists
        cur = conn.cursor()
        row = cur.execute("SELECT is_approved, is_blocked, access_token FROM clients WHERE ip=?", (ip,)).fetchone()
        
        if row:
            is_approved, is_blocked, current_token = row
            
            # If Blocked, do NOT update status or token (reject logic handled in app, but here we just ensure we don't overwrite blocked state)
            # Actually app.py handles rejection. Here we just update metadata if they manage to talk.
            
            # If token provided? Usually client doesn't send token on 'register' unless we implemented that.
            # Assuming 'register' sends token.
            
            cur.execute("""
                UPDATE clients SET status=?, last_seen=?, name=?, type=?, os=? 
                WHERE ip=?
            """, (status, date, name, device_type, os_info, ip))
        else:
            # Insert new (Not Approved by default)
            cur.execute("""
                INSERT INTO clients (ip, name, status, type, os, last_seen, is_approved, is_blocked, access_token) 
                VALUES (?, ?, ?, ?, ?, ?, 0, 0, ?)
            """, (ip, name, status, device_type, os_info, date, token))
        
        conn.commit()

def update_client_status(ip, status):
    """ Quick status update (e.g., for disconnects) """
    date = time.strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_PATH) as conn:
        conn.cursor().execute("UPDATE clients SET status=?, last_seen=? WHERE ip=?", (status, date, ip))
        conn.commit()

def get_client(ip):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        return conn.cursor().execute("SELECT * FROM clients WHERE ip=?", (ip,)).fetchone()

def get_all_clients():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.cursor().execute("SELECT * FROM clients").fetchall()
        return [dict(row) for row in rows]

def approve_client(ip, token):
    with sqlite3.connect(DB_PATH) as conn:
        # Set Approved, Clear Blocked, Set Token
        conn.cursor().execute("UPDATE clients SET is_approved=1, is_blocked=0, access_token=? WHERE ip=?", (token, ip))
        conn.commit()
    return True

def disapprove_client(ip):
    with sqlite3.connect(DB_PATH) as conn:
        # Set Blocked, Revoke Approval, Revoke Token (NULL)
        conn.cursor().execute("UPDATE clients SET is_approved=0, is_blocked=1, access_token=NULL WHERE ip=?", (ip,))
        conn.commit()
    return True

def delete_client(ip):
    with sqlite3.connect(DB_PATH) as conn:
        conn.cursor().execute("DELETE FROM clients WHERE ip=?", (ip,))
        conn.commit()
    return True

# --- RULES (POLICIES) ---
def add_rule(target, r_type, scope="GLOBAL", remarks="Manual"):
    date = time.strftime("%Y-%m-%d")
    with sqlite3.connect(DB_PATH) as conn:
        try:
            conn.cursor().execute("INSERT INTO rules (target, rule_type, scope, date_added, remarks) VALUES (?, ?, ?, ?, ?)", 
                                  (target, r_type, scope, date, remarks))
        except sqlite3.OperationalError:
            # Migration hack: if column missing, alter table (simple fix for dev)
            try:
                conn.cursor().execute("ALTER TABLE rules ADD COLUMN remarks TEXT DEFAULT 'Manual'")
                conn.cursor().execute("INSERT INTO rules (target, rule_type, scope, date_added, remarks) VALUES (?, ?, ?, ?, ?)", 
                                      (target, r_type, scope, date, remarks))
            except:
                pass # Already exists or multiple threads
        conn.commit()
    return True

def get_rules(scope=None):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        if scope:
            # Get rules for specific Client OR Global
            rows = conn.cursor().execute("SELECT * FROM rules WHERE scope=? OR scope='GLOBAL'", (scope,)).fetchall()
        else:
            # Get ALL rules
            rows = conn.cursor().execute("SELECT * FROM rules").fetchall()
        
        # Rename 'rule_type' to 'type' to match your API Spec
        results = []
        for r in rows:
            d = dict(r)
            d['type'] = d.pop('rule_type') # Rename key
            results.append(d)
        return results

def delete_rule(rule_id):
    with sqlite3.connect(DB_PATH) as conn:
        conn.cursor().execute("DELETE FROM rules WHERE id=?", (rule_id,))
        conn.commit()

# --- STATS & HISTORY ---
def log_traffic(ip, upload, download, threats):
    ts = time.time()
    with sqlite3.connect(DB_PATH) as conn:
        conn.cursor().execute("INSERT INTO client_traffic VALUES (?, ?, ?, ?, ?)", (ts, ip, upload, download, threats))
        conn.commit()

def get_client_history(ip):
    with sqlite3.connect(DB_PATH) as conn:
        # Fetch last 20 points
        rows = conn.cursor().execute("""
            SELECT timestamp, upload, download, threats FROM client_traffic 
            WHERE client_ip=? ORDER BY timestamp DESC LIMIT 20
        """, (ip,)).fetchall()
        
        # Format time to HH:MM
        data = []
        for r in reversed(rows):
            t_str = time.strftime("%H:%M", time.localtime(r[0]))
            # Maintain 'packets' for legacy frontend compatibility (Sum)
            total_pkts = r[1] + r[2]
            data.append({"time": t_str, "packets": total_pkts, "threats": r[3], "upload": r[1], "download": r[2]})
        return data

def get_global_stats():
    """ Aggregates data for the Dashboard /api/stats endpoint """
    with sqlite3.connect(DB_PATH) as conn:
        # 1. Active Clients Count
        active = conn.cursor().execute("SELECT count(*) FROM clients WHERE status='online'").fetchone()[0]
        
        # 2. Total Threats (Sum of all history)
        threats = conn.cursor().execute("SELECT sum(threats) FROM client_traffic").fetchone()[0] or 0
        
        # 3. History (Mocking aggregate data from recent traffic)
        rows = conn.cursor().execute("""
            SELECT timestamp, sum(upload), sum(download), sum(threats) 
            FROM client_traffic 
            GROUP BY timestamp 
            ORDER BY timestamp DESC LIMIT 10
        """).fetchall()
        
        history = []
        for r in reversed(rows):
            t_str = time.strftime("%H:%M", time.localtime(r[0]))
            history.append({"time": t_str, "clients": active, "threats": r[3]})

        # 4. Client Usage (Top 5 by traffic)
        usage_rows = conn.cursor().execute("""
            SELECT client_ip, sum(upload), sum(download)
            FROM client_traffic 
            GROUP BY client_ip 
            ORDER BY (sum(upload)+sum(download)) DESC LIMIT 5
        """).fetchall()
        
        client_usage = []
        for r in usage_rows:
            # Find name
            name_row = conn.cursor().execute("SELECT name FROM clients WHERE ip=?", (r[0],)).fetchone()
            name = name_row[0] if name_row else r[0]
            client_usage.append({"name": name, "upload": r[1], "download": r[2]})

        return {
            "activeEndpoints": active,
            "threatsMitigated": threats,
            "history": history,
            "clientUsage": client_usage
        }

# --- SEED DATA (Run once to populate dummy data for testing) ---
def seed_data():
    init_db()
    # Add dummy clients - MOSTLY WINDOWS
    upsert_client("192.168.1.10", "HR_Workstation", "online", "laptop", "Windows 11")
    upsert_client("192.168.1.11", "Finance_Server", "online", "server", "Windows Server 2022")
    upsert_client("192.168.1.12", "CEO_Laptop", "online", "laptop", "Windows 10")
    upsert_client("192.168.1.13", "Reception_PC", "offline", "desktop", "Windows 11")
    
    # Add dummy rules
    add_rule("malware-site.com", "DOMAIN", "GLOBAL")
    add_rule("10.50.0.5", "IP", "192.168.1.11")

    # Generate dummy traffic history
    now = time.time()
    for i in range(20):
        t = now - (i * 300) # Every 5 mins
        log_traffic("192.168.1.10", random.randint(100, 500), random.randint(0, 2))
        log_traffic("192.168.1.11", random.randint(1000, 5000), random.randint(0, 5))