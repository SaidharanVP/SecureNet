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

## 🧠 Technical Deep Dive

### **Network Layer Operation**
Aegis operates primarily at **Layer 3 (Network)** and **Layer 4 (Transport)** of the OSI Model.
*   **Layer 3**: Intercepts raw IP packets (IPv4/IPv6).
*   **Layer 4**: Parses TCP/UDP headers to extract Ports, Flags (SYN/ACK/FIN), and Flow information.
*   **Layer 7 (Inference)**: While it doesn't decrypt SSL/TLS, the ML Engine infers Layer 7 Application behavior (e.g., "This looks like a DDoS attack" or "This is video streaming") based on packet timing, size distribution, and inter-arrival rates.

### **Operation Mode & Driver Architecture**
The system creates a **hybrid User/Kernel mode architecture**:
1.  **Kernel Level (`WinDivert.sys`)**: The WinDivert driver installs a hook into the Windows Network Stack. It intercepts packets *before* they reach the OS firewall or the application.
2.  **User Level (`agsClient`)**: The Python application runs in User Mode. It polls the driver for captured packets.
3.  **Decision Loop**:
    *   **Packet Arrives** -> **Kernel Hook** -> **Copy to User Space**.
    *   **Python Engine** checks Policy & ML Model.
    *   **Verdict**: If Safe -> **Re-inject** into stack (Latency impact < 1ms). If Threat -> **Drop** (Packet never reaches destination).

This "Man-in-the-Middle" Design allows Aegis to have **absolute control** over the network flow without requiring complex kernel programming.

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

## � Technology Stack

### **Frontend (Command Center)**
*   **[React 18](https://react.dev/)**: Component-based UI library.
*   **[Vite](https://vitejs.dev/)**: Next-generation frontend build tool for fast HMR.
*   **[Socket.IO Client](https://socket.io/)**: For real-time, bi-directional event communication.
*   **[Recharts](https://recharts.org/)**: Composable charting library for React (Traffc/Stats).
*   **[Lucide React](https://lucide.dev/)**: Beautiful & consistent icon set.
*   **[Axios](https://axios-http.com/)**: Promise-based HTTP client.

### **Backend (Orchestrator)**
*   **[Python 3.10+](https://www.python.org/)**: Core language.
*   **[Flask](https://flask.palletsprojects.com/)**: Lightweight WSGI web application framework.
*   **[Flask-SocketIO](https://flask-socketio.readthedocs.io/)**: Socket.IO integration for Flask.
*   **[SQLite](https://www.sqlite.org/)**: Serverless, zero-configuration SQL database engine.

### **Security Client (Aegis Agent)**
*   **[PyQt6](https://pypi.org/project/PyQt6/)**: Python bindings for Qt application framework (GUI).
*   **[PyDivert](https://pypi.org/project/pydivert/)**: Python binding for **WinDivert** (Windows Packet Divert), allowing user-mode packet capture and modification.
*   **[Scikit-learn](https://scikit-learn.org/)**: Machine learning library for flow feature analysis.
*   **[Pandas](https://pandas.pydata.org/)**: Data structures for efficient packet log manipulation.

## �📜 License
MIT License - Open for Education and Research.