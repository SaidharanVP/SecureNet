class PolicyMap:
    def __init__(self):
        # Structure: self._rules[ip] = [ {port: "80", proto: "TCP", type: "BLOCK"}, ... ]
        self._rules = {} 

    def add(self, ip, port, proto, rule_type, source):
        if ip not in self._rules:
            self._rules[ip] = []
        
        # Avoid duplicates in memory
        for r in self._rules[ip]:
            if r['port'] == port and r['proto'] == proto:
                return 
        
        self._rules[ip].append({
            "port": str(port),
            "proto": proto,
            "type": rule_type,
            "source": source
        })

    def remove(self, ip, port, proto):
        if ip in self._rules:
            # Filter out the specific rule
            self._rules[ip] = [r for r in self._rules[ip] if not (r['port'] == port and r['proto'] == proto)]
            if not self._rules[ip]:
                del self._rules[ip]

    def check(self, ip, port, proto):
        """
        Returns True if a BLOCK rule exists for this specific IP/Port/Proto.
        """
        if ip not in self._rules:
            return False
            
        for rule in self._rules[ip]:
            # Check Protocol (Exact match or Rule is ANY)
            proto_match = (rule['proto'] == "ANY") or (rule['proto'] == proto)
            
            # Check Port (Exact match or Rule is ANY)
            port_match = (rule['port'] == "ANY") or (rule['port'] == str(port))
            
            if proto_match and port_match:
                return True # Block match found
                
        return False

    def get_all(self):
        return self._rules