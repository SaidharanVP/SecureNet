import os
import platform

from core.policies.map import PolicyMap
from core.policies.store import PolicyStore

# Define Path to Windows Hosts File
HOSTS_PATH = r"C:\Windows\System32\drivers\etc\hosts"
REDIRECT_IP_V4 = "0.0.0.0"
REDIRECT_IP_V6 = "::"
TAG = "# AEGIS_BLOCK"

class PolicyEngine:
    def __init__(self):
        self.map = PolicyMap()     # RAM Map for IPs
        self.store = PolicyStore() # Database
        self._load_startup_rules() # Load IPs
        self._sync_hosts_file()    # Load Domains

    def _load_startup_rules(self):
        # Load IPs into Fast Hash Map
        rules = self.store.fetch_all_rules()
        for r in rules:
            self.map.add(r[0], r[1], r[2], r[3], r[4])

    # --- HOST FILE SYNC ---
    def _sync_hosts_file(self):
        """
        Ensures the Windows HOSTS file matches the Database on startup.
        """
        db_domains = [d[0] for d in self.store.fetch_domains()]
        self._rewrite_hosts(db_domains)

    def _rewrite_hosts(self, active_domains):
        """
        Reads hosts file, removes old Aegis blocks, and writes NEW expanded blocks.
        """
        try:
            if not os.path.exists(HOSTS_PATH): return

            # 1. Read existing lines
            with open(HOSTS_PATH, 'r') as f:
                lines = f.readlines()

            # 2. Filter out OLD Aegis blocks
            new_lines = [line for line in lines if TAG not in line]

            # 3. Add NEW Aegis blocks (With Auto-Expansion)
            # Ensure there is a newline at the end before we start
            if new_lines and not new_lines[-1].endswith('\n'):
                new_lines[-1] += '\n'

            for domain in active_domains:
                # Clean the domain input
                clean_domain = domain.strip().lower().replace("www.", "")
                
                # VARIATION 1: Root Domain (example.com)
                new_lines.append(f"{REDIRECT_IP_V4}       {clean_domain}       {TAG}\n")
                new_lines.append(f"{REDIRECT_IP_V6}       {clean_domain}       {TAG}\n")
                
                # VARIATION 2: WWW Subdomain (www.example.com)
                new_lines.append(f"{REDIRECT_IP_V4}       www.{clean_domain}       {TAG}\n")
                new_lines.append(f"{REDIRECT_IP_V6}       www.{clean_domain}       {TAG}\n")

            # 4. Write back safely
            with open(HOSTS_PATH, 'w') as f:
                f.writelines(new_lines)
            
            # 5. Flush DNS Cache to make it effective immediately
            os.system("ipconfig /flushdns >nul 2>&1")
            
        except PermissionError:
            print("[ERROR] No Admin Rights to modify Hosts file.")
        except Exception as e:
            print(f"[ERROR] Host File Error: {e}")

    # --- IP BLOCKING (Unchanged) ---
    def check_packet(self, ip, port, proto, app_name):
        return self.map.check(ip, port, proto)

    def enforce_rule(self, target, port, proto, rule_type="BLOCK", source="USER"):
        self.map.add(target, port, proto, rule_type, source)
        return self.store.add_rule(target, port, proto, rule_type, source)

    def remove_rule(self, target, port, proto):
        self.map.remove(target, port, proto)
        self.store.remove_rule(target, port, proto)

    # --- DOMAIN BLOCKING ---
    def block_domain(self, domain, source="USER"):
        # 1. Add to DB
        if self.store.add_domain(domain, source):
            # 2. Update Hosts File
            all_domains = [d[0] for d in self.store.fetch_domains()]
            self._rewrite_hosts(all_domains)
            return True
        return False

    def unblock_domain(self, domain):
        # 1. Remove from DB
        self.store.remove_domain(domain)
        # 2. Update Hosts File
        all_domains = [d[0] for d in self.store.fetch_domains()]
        self._rewrite_hosts(all_domains)

    def merge_global_rules(self, rules):
        """
        Syncs rules with Admin Server (Add & Remove).
        rules: [{'target': '...', 'type': 'IP'|'DOMAIN', ...}, ...]
        """
        # 1. Parse Incoming
        incoming_ips = set()
        incoming_domains = set()
        
        for r in rules:
            if r.get('type') == 'IP': incoming_ips.add(r.get('target'))
            elif r.get('type') == 'DOMAIN': incoming_domains.add(r.get('target'))
            
        # 2. Add New Rules
        domains_modified = False
        
        # IPS
        for target in incoming_ips:
            if self.enforce_rule(target, "ANY", "ANY", "BLOCK", "GLOBAL_ADMIN"):
                self.store.log_event("SYSTEM", target, "ANY", "ANY", "POLICY SYNC (ADMIN)")

        # DOMAINS
        for target in incoming_domains:
            if self.store.add_domain(target, "GLOBAL_ADMIN"):
                domains_modified = True
                self.store.log_event("SYSTEM", target, "DNS", "N/A", "POLICY SYNC (ADMIN)")

        # 3. Remove Stale Rules (Deletions on Server)
        # Fetch all rules and check source
        try:
            # IPs
            current_rules = self.store.fetch_all_rules()
            for r in current_rules:
                # r: (target, port, proto, action, source)
                target, port, proto, action, source = r
                if "GLOBAL_ADMIN" in source and target not in incoming_ips:
                    self.remove_rule(target, port, proto)
                    self.store.log_event("SYSTEM", target, "ANY", "ANY", "POLICY REMOVED (SYNC)")
            
            # Domains
            current_domains = self.store.fetch_domains()
            for d in current_domains:
                # d: (domain, source)
                domain, source = d
                if "GLOBAL_ADMIN" in source and domain not in incoming_domains:
                    self.store.remove_domain(domain)
                    domains_modified = True
                    self.store.log_event("SYSTEM", domain, "DNS", "N/A", "POLICY REMOVED (SYNC)")
                    
        except Exception as e:
            print(f"[SYNC ERROR] Failed to clean stale rules: {e}")

        # Batch update hosts file if any new domains were added
        if domains_modified:
            all_domains = [d[0] for d in self.store.fetch_domains()]
            self._rewrite_hosts(all_domains)