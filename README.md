# 🛡️ Aegis Command Center (Securent)

**Next-Generation Endpoint Security & Swarm Immunity System**

Aegis is a full-stack cybersecurity platform designed to monitor, analyze, and defend networked devices against threats in real-time. It features a centralized command center, a distributed policy engine, and a unique "Swarm Immunity" mechanism that allows all connected clients to instantly block threats detected by a single peer.

![Aegis Banner](/assets/banner_placeholder.png)

## 🚀 Key Features

*   **centralized Command Dashboard**: Real-time traffic analytics, bandwidth usage, and threat monitoring across the entire network.
*   **🐝 Swarm Immunity**: When one client detects a high-confidence threat (via ML or manual trigger), the signature is instantly propagated to the central server and pushed to **ALL** other clients as a global block rule.
*   **Adaptive Policy Engine**: Manage Global and Client-specific firewall rules. Supports Domain and IP blocking.
*   **Live Traffic Analysis**: The `agsClient` performs **Flow Feature Extraction** locally. Instead of invasive Deep Packet Inspection (DPI), it analyzes packet headers, timing, and size patterns to determine intent while preserving user privacy.
*   **Machine Learning Integration**: On-device ML engine extracts flow features to detect anomalies and zero-day attacks.
*   **Resilient Architecture**: Clients cache policies locally and can operate offline, syncing automatically upon reconnection.

---

## 🏗️ System Architecture

The project consists of three main components:

1.  **Aegis Backend (`aegis_backend`)**: 
    *   Python Flask + Socket.IO Server.
    *   Manages device identity, policy synchronization, and database persistence (SQLite).
    *   Acts as the Swarm Controller.
    
2.  **Aegis Command UI (`aegis_ui`)**: 
    *   Modern React (Vite) Frontend.
    *   Interactive Data Visualization (Recharts).
    *   Admin panel for Policy Management and Client Oversight.

3.  **Aegis Client / Sentinel (`agsClient`)**: 
    *   Python Desktop Agent (PyQt6 + PyDivert).
    *   Runs a kernel-level network interceptor (WinDivert).
    *   Enforces firewall rules and performs ML inference.

---

## 🛠️ Installation & Setup

### Prerequisites
*   Node.js (v16+)
*   Python 3.10+
*   Windows OS (for `agsClient` driver support) / macOS (Backend/UI only)

### 1. Backend Setup
```bash
cd aegis_backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
python app.py
```
*Server runs on `http://localhost:3000`*

### 2. Frontend Setup
```bash
cd aegis_ui
npm install
npm run dev
```
*UI runs on `http://localhost:5173`*

### 3. Client Agent Setup (Windows Required)
*Note: This component requires Administrator privileges to hook into the network stack.*
```bash
cd agsClient
pip install -r requirements.txt
python main.py
```
*Select "1" for GUI Mode.*

---

## 🧪 Testing Swarm Immunity

The system includes a verification mechanism to test the Swarm Logic:
1.  Connect **Client A** and **Client B** to the server.
2.  On **Client A**, initiate traffic to the test IP `103.11.22.33`.
3.  **Trigger**: The Client ML Engine detects this specific IP pattern and flags it with **99.9% Confidence**.
4.  **Reaction**:
    *   Client A blocks the connection.
    *   Server receives the Threat Alert.
    *   Server pushes a **Global Block Rule** for `103.11.22.33` to **Client B**.
5.  **Result**: Both clients are now immune to the threat. 

---

## 📁 Project Structure

```
securent/
├── aegis_backend/      # Flask API & Socket.IO Server
│   ├── app.py          # Entry Point
│   ├── database.py     # SQLite wrapper
│   └── aegis_data.db   # Persistence
├── aegis_ui/           # React Admin Dashboard
│   ├── src/pages/      # Dashboard, Policy Engine, Client Manager
│   └── src/services/   # API & Socket connectors
└── agsClient/          # Desktop Security Agent
    ├── core/           # Kernel Hooks, Logic, AdminClient
    ├── ui/             # PyQt6 Interface
    └── ml/             # Machine Learning Models
```

## 📜 License
MIT License - Open for Education and Research.