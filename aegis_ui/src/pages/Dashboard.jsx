import { useState, useEffect } from 'react';
import { ShieldAlert, MonitorCheck } from 'lucide-react';
import StatCard from '../components/StatCard';
import LiveAreaChart from '../components/LiveAreaChart';
import NetworkUsageChart from '../components/NetworkUsageChart';
import { fetchStats } from '../services/api';
import { socket } from '../services/socket';

const Dashboard = () => {
    const [stats, setStats] = useState({
        activeEndpoints: 0,
        threatsMitigated: 0,
        history: [],
        clientUsage: []
    });
    const [loading, setLoading] = useState(true);

    const loadStats = async () => {
        try {
            const response = await fetchStats();
            // Expecting { activeEndpoints, threatsMitigated, history, clientUsage }
            setStats(response.data);
            setLoading(false);
        } catch (error) {
            console.error("Failed to fetch stats:", error);
            // Fallback/Mock data
            setStats({
                activeEndpoints: 42,
                threatsMitigated: 128,
                history: Array.from({ length: 20 }, (_, i) => ({
                    time: `${10 + Math.floor(i / 2)}:${i % 2 === 0 ? '00' : '30'}`,
                    clients: 30 + Math.random() * 20,
                    threats: 5 + Math.random() * 10
                })),
                clientUsage: [
                    { name: 'Admin_MBP', download: 120, upload: 45 },
                    { name: 'Prod_Server', download: 450, upload: 890 },
                    { name: 'Dev_Workst', download: 210, upload: 120 },
                    { name: 'Guest_Phone', download: 15, upload: 5 },
                    { name: 'IoT_Gateway', download: 5, upload: 35 },
                ]
            });
            setLoading(false);
        }
    };

    useEffect(() => {
        loadStats();

        // New Socket Events
        socket.on('client_stats_update', () => {
            loadStats();
        });

        socket.on('client_identity', () => {
            loadStats();
        });

        socket.on('connect_error', (err) => {
            console.warn("Socket connect error:", err);
        });

        return () => {
            socket.off('client_stats_update');
            socket.off('client_identity');
            socket.off('connect_error');
        };
    }, []);

    return (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
            <div>
                <h2 style={{ fontSize: '1.5rem', fontWeight: 'bold', marginBottom: '0.5rem' }}>Overview</h2>
                <p style={{ color: 'var(--text-secondary)' }}>Real-time system status and threat analysis.</p>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.5rem' }}>
                <StatCard
                    title="Active Endpoints"
                    value={loading ? "..." : stats.activeEndpoints}
                    icon={MonitorCheck}
                    color="var(--accent-blue)"
                />
                <StatCard
                    title="Threats Mitigated"
                    value={loading ? "..." : stats.threatsMitigated}
                    icon={ShieldAlert}
                    color="var(--accent-red)"
                />
            </div>

            <div className="card">
                <h3 style={{ fontSize: '1.125rem', fontWeight: 600, marginBottom: '1.5rem' }}>Network Traffic & Threats</h3>
                {loading ? (
                    <div style={{ height: '400px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-secondary)' }}>
                        Loading visualization...
                    </div>
                ) : (
                    <LiveAreaChart data={stats.history} />
                )}
            </div>

            <div className="card">
                <h3 style={{ fontSize: '1.125rem', fontWeight: 600, marginBottom: '1.5rem' }}>Top Clients by Bandwidth</h3>
                {loading ? (
                    <div style={{ height: '400px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-secondary)' }}>
                        Loading visualization...
                    </div>
                ) : (
                    <NetworkUsageChart data={stats.clientUsage} />
                )}
            </div>
        </div>
    );
};

export default Dashboard;
