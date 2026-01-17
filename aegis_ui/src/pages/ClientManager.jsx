import { useState, useEffect } from 'react';
import ClientTable from '../components/ClientTable';
import ClientDetails from '../components/ClientDetails';
import { fetchClients, fetchClientHistory } from '../services/api';

import { socket } from '../services/socket';

const ClientManager = () => {
    const [clients, setClients] = useState([]);
    const [selectedClient, setSelectedClient] = useState(null);
    const [clientHistory, setClientHistory] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        loadClients();

        socket.on('client_identity', () => {
            loadClients();
        });

        return () => {
            socket.off('client_identity');
        };
    }, []);

    useEffect(() => {
        if (selectedClient) {
            loadClientHistory(selectedClient.ip);
        }
    }, [selectedClient]);

    const loadClients = async () => {
        try {
            const response = await fetchClients();
            setClients(response.data);
            setLoading(false);
        } catch (error) {
            console.warn("Failed to fetch clients, using mock data");
            setClients([
                { id: 1, name: "Admin_MacBook_Pro", ip: "192.168.1.5", status: "online", type: "laptop", os: "macOS Sonoma" },
                { id: 2, name: "Production_Server_01", ip: "192.168.1.10", status: "online", type: "server", os: "Ubuntu 22.04" },
                { id: 3, name: "Guest_iPhone", ip: "192.168.1.15", status: "offline", type: "mobile", os: "iOS 17" },
                { id: 4, name: "Dev_Workstation", ip: "192.168.1.8", status: "online", type: "laptop", os: "Windows 11" },
            ]);
            setLoading(false);
        }
    };

    const loadClientHistory = async (ip) => {
        try {
            const response = await fetchClientHistory(ip);
            setClientHistory(response.data);
        } catch (error) {
            // Mock history
            setClientHistory(Array.from({ length: 10 }, (_, i) => ({
                time: `${12 + i}:00`,
                packets: Math.floor(Math.random() * 1000),
                threats: Math.floor(Math.random() * 5)
            })));
        }
    }

    return (
        <div style={{ display: 'flex', height: '100%', gap: '1.5rem', overflow: 'hidden' }}>
            <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '1.5rem', overflow: 'hidden' }}>
                <div>
                    <h2 style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>Connected Devices</h2>
                    <p style={{ color: 'var(--text-secondary)' }}>Manage and monitor network endpoints.</p>
                </div>

                <div style={{ flex: 1, overflowY: 'auto' }}>
                    <ClientTable clients={clients} onView={setSelectedClient} />
                </div>
            </div>

            {selectedClient && (
                <div style={{ width: '400px', flexShrink: 0 }}>
                    <ClientDetails
                        client={selectedClient}
                        onClose={() => setSelectedClient(null)}
                        historyData={clientHistory}
                        onClientUpdate={loadClients}
                    />
                </div>
            )}
        </div>
    );
};

export default ClientManager;
