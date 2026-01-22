from flask import Flask, jsonify, request
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_cors import CORS
import database
import threading
import time
import random
import uuid

app = Flask(__name__)
app.config['SECRET_KEY'] = 'aegis_secret_key'
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# Track Connected SIDs
SID_TO_IP = {}

# Initialize and Seed Database (Remove seed_data() in production)
database.init_db()
# database.seed_data()  <-- Disabled to prevent auto-resetting/adding data

# --- 1. DASHBOARD & ANALYTICS ---
@app.route('/api/stats', methods=['GET'])
def get_stats():
    """ Returns aggregate system statistics and historical data. """
    data = database.get_global_stats()
    return jsonify(data)

# --- 2. CLIENT MANAGEMENT ---
@app.route('/api/clients', methods=['GET'])
def get_clients():
    """ Returns list of all connected devices. """
    return jsonify(database.get_all_clients())

@app.route('/api/client_history/<path:ip>', methods=['GET'])
def get_client_history(ip):
    """ Returns detailed traffic history for a specific client. """
    return jsonify(database.get_client_history(ip))

@app.route('/api/clients/<path:ip>/rules', methods=['GET'])
def get_client_rules(ip):
    """ Returns active blocking rules for a specific client. """
    # Filter rules where scope is this IP
    all_rules = database.get_rules(scope=ip)
    # We only want Client specific ones for this endpoint, or both?
    # Spec says "active blocking rules", usually implies inherited global + specific.
    # Logic in DB returns both.
    return jsonify(all_rules)

@app.route('/api/clients/<path:ip>/isolate', methods=['POST'])
def isolate_client(ip):
    """ Isolate a specific client (REMOVE from network as per user request). """
    database.delete_client(ip)
    socketio.emit('client_identity', {'id': ip, 'action': 'deleted'})
    return jsonify({"msg": f"Client {ip} Removed"}), 200

import uuid # Add at top

# ...

@app.route('/api/clients/<path:ip>/approve', methods=['POST'])
def approve_client_endpoint(ip):
    """ Approve a waiting client. """
    print(f"[API] Request to APPROVE: {ip}")
    try:
        # Generate Access Token
        access_token = uuid.uuid4().hex
        
        database.approve_client(ip, access_token)
        
        # 1. Notify Frontend to update UI (remove 'Pending' badge)
        socketio.emit('client_identity', {'id': ip, 'action': 'approved'})
        
        # 2. Push Global Policies to this Client
        global_rules = database.get_rules(scope="GLOBAL")
        socketio.emit('policy_sync', {'target': 'GLOBAL', 'rules': global_rules})
        
        # 3. Notify Client directly logic -> SEND TOKEN
        socketio.emit('client_status_change', {'target': ip, 'status': 'approved', 'token': access_token})
        
        return jsonify({"msg": f"Client {ip} Approved", "token": access_token}), 200
    except Exception as e:
        print(f"[API] Approve Failed: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/clients/<path:ip>/disapprove', methods=['POST'])
def disapprove_client_endpoint(ip):
    """ Disapprove/Block a client. """
    print(f"[API] Request to DISAPPROVE: {ip}")
    try:
        database.disapprove_client(ip)
        
        # 1. Notify Frontend
        socketio.emit('client_identity', {'id': ip, 'action': 'disapproved'})
        
        # 2. Notify Client
        socketio.emit('client_status_change', {'target': ip, 'status': 'disapproved'})
        
        return jsonify({"msg": f"Client {ip} Disapproved"}), 200
    except Exception as e:
        print(f"[API] Disapprove Failed: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/clients/<path:ip>/rules', methods=['POST'])
def add_client_rule(ip):
    """ Add a new blocking rule for a specific client. """
    data = request.json
    database.add_rule(data['target'], data['type'], scope=ip)
    
    socketio.emit('client_identity', {'id': ip, 'action': 'rule_added'})

    # Sync this Specific Client
    client_rules = database.get_rules(scope=ip)
    socketio.emit('policy_sync', {'target': 'GLOBAL', 'rules': client_rules}, to=ip)
    
    return jsonify({"msg": "Rule Created"}), 201

@app.route('/api/clients/<path:ip>/rules/<int:ruleId>', methods=['DELETE'])
def delete_client_rule(ip, ruleId):
    """ Remove a client-specific rule. """
    database.delete_rule(ruleId)
    socketio.emit('client_identity', {'id': ip, 'action': 'rule_deleted'})

    # Sync this Specific Client
    client_rules = database.get_rules(scope=ip)
    socketio.emit('policy_sync', {'target': 'GLOBAL', 'rules': client_rules}, to=ip)
    
    return jsonify({"msg": "Rule Deleted"}), 200

# --- 3. GLOBAL POLICY ENGINE ---
@app.route('/api/policies', methods=['GET'])
def get_policies():
    """ Returns all blocking rules. """
    return jsonify(database.get_rules())

@app.route('/api/policies', methods=['POST'])
def add_policy():
    """ Add a new blocking rule (Global or Client-scoped). """
    data = request.json
    scope = data.get('scope', 'GLOBAL')
    database.add_rule(data['target'], data['type'], scope, remarks="Admin Manual")
    
    # 1. Notify Frontend (Refresh List)
    socketio.emit('client_identity', {'id': 'global', 'action': 'policy_added'})
    
    # 2. Sync
    if scope == 'GLOBAL':
        global_rules = database.get_rules(scope="GLOBAL")
        socketio.emit('policy_sync', {'target': 'GLOBAL', 'rules': global_rules})
    else:
        # Client Scoped
        client_rules = database.get_rules(scope=scope)
        socketio.emit('policy_sync', {'target': 'GLOBAL', 'rules': client_rules}, to=scope)
        
    return jsonify({"msg": "Policy Created"}), 200

@app.route('/api/policies/<int:id>', methods=['DELETE'])
def delete_policy(id):
    """ Remove a rule. """
    # Ideally check scope first, but assuming global for simplicity or sync all
    database.delete_rule(id)
    
    socketio.emit('client_identity', {'id': 'global', 'action': 'policy_deleted'})
    
    # Sync Global (Inefficient but robust: Just push all globals again)
    global_rules = database.get_rules(scope="GLOBAL")
    socketio.emit('policy_sync', {'target': 'GLOBAL', 'rules': global_rules})
    
    return jsonify({"msg": "Policy Deleted"}), 200

# --- SOCKET EVENTS ---
@socketio.on('connect')
def handle_connect():
    print(f"Client/Frontend connected: {request.sid}")
    # Optionally send initial state
    emit('client_identity', {'msg': 'Connected'})

@socketio.on('disconnect')
def handle_disconnect():
    print(f"Client disconnected: {request.sid}")
    
    # 1. Identify Client
    ip = SID_TO_IP.get(request.sid)
    if ip:
        print(f"[NETWORK] Client Offline: {ip}")
        # 2. Update DB
        database.update_client_status(ip, "offline")
        # 3. Notify Frontend
        socketio.emit('client_identity', {'id': ip, 'action': 'offline'})
        
        leave_room(ip)
        
        # Cleanup
        del SID_TO_IP[request.sid]

@socketio.on('register_client')
def handle_register(data):
    """
    Called by agsClient to register itself.
    Expected data: {'ip': '...', 'name': '...', 'token': '...'}
    """
    print(f"[REGISTER] Device: {data}")
    ip = data.get('ip')
    token = data.get('token')
    
    # Map SID to IP for disconnect handling
    SID_TO_IP[request.sid] = ip
    join_room(ip)
    
    # Check if blocked BEFORE upserting
    existing = database.get_client(ip)
    if existing and existing['is_blocked']:
        print(f"[REGISTER] BLOCKED client attempted connection: {ip}")
        emit('client_status_change', {'target': ip, 'status': 'disapproved'}) # Reject immediately
        return

    # Upsert with Token (if valid provided or just updating metadata)
    database.upsert_client(
        ip, 
        data.get('name', 'Unknown Device'), 
        data.get('status', 'online'),
        data.get('type', 'laptop'),
        data.get('os', 'Unknown OS'),
        token=token
    )
    
    # Check if Approved matches Token?
    # Simple validation: If Approved, client should have token.
    # For now, we trust the connection flow. 
    # If client connects and is approved, we send "Approved" status back just in case they missed it.
    if existing and existing['is_approved']:
        # verify token matches if we want strict security, but for now just restore session
        emit('client_status_change', {'target': ip, 'status': 'approved'})
        
        # Sync Policies Immediately (Global + Specific)
        client_rules = database.get_rules(scope=ip)
        emit('policy_sync', {'target': 'GLOBAL', 'rules': client_rules})

    # Notify Frontend that a new/existing device is here
    socketio.emit('client_identity', {'id': ip, 'action': 'registered'})

@socketio.on('report_traffic')
def handle_traffic(data):
    """
    Called by agsClient to report traffic stats.
    Expected data: {'ip': '...', 'upload': 50, 'download': 50, 'threats': 0}
    """
    # Fallback for legacy clients sending 'packets'
    total = data.get('packets', 0)
    upload = data.get('upload', total)     # If no upload key, assume all is upload (or split 50/50?) No, upload safest default.
    download = data.get('download', 0)
    threats = data.get('threats', 0)
    
    database.log_traffic(data.get('ip'), upload, download, threats)
    # Notify Frontend to update charts
    emit('client_stats_update', {'id': data.get('ip')}, broadcast=True)

@socketio.on('client_threat_alert')
def handle_threat_alert(data):
    """
    SWARM IMMUNITY: Called when a client detects a high-severity threat.
    Propagates this block to ALL other clients effectively immediately.
    Expected data: {'source_ip': '...', 'target_ip': '...', 'score': 95}
    """
    print(f"[SWARM] threat detected by {data.get('source_ip')}: {data.get('target_ip')}")
    
    # 1. Create GLOBAL Rule
    target = data.get('target_ip')
    # Prevent duplicate rules if possible (database.add_rule implementation is simple insert, might need check, but it's fine for now)
    database.add_rule(target, "IP", "GLOBAL", remarks="ML (Swarm)")
    
    # 2. Push Update to ALL Clients (Swarm Defense)
    global_rules = database.get_rules(scope="GLOBAL")
    emit('policy_sync', {'target': 'GLOBAL', 'rules': global_rules}, broadcast=True)
    
    # 3. Notify Dashboard (Optional, maybe via client_stats_update or special alert)
    emit('client_identity', {'id': 'global', 'action': 'swarm_activated', 'details': f"Blocked {target}"}, broadcast=True)

if __name__ == '__main__':
    # REMOVED: Background simulator to ensure REAL stats only
    
    # CHANGED PORT FROM 5001 TO 3000
    print("🚀 Aegis Backend running on http://localhost:3000")
    socketio.run(app, host='0.0.0.0', port=3000)