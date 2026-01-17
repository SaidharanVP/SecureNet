import { useState, useEffect } from 'react';
import PolicyForm from '../components/PolicyForm';
import PolicyList from '../components/PolicyList';
import { fetchPolicies, addPolicy, deletePolicy, fetchClients } from '../services/api';

const PolicyEngine = () => {
    const [policies, setPolicies] = useState([]);
    const [clients, setClients] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        loadPolicies();
        loadClients();
    }, []);

    const loadPolicies = async () => {
        try {
            const response = await fetchPolicies();
            setPolicies(response.data);
            setLoading(false);
        } catch (error) {
            console.warn("Failed to fetch policies, using mock data");
            setPolicies([
                { id: 1, target: "malware-source.com", type: "DOMAIN", scope: "GLOBAL", date_added: "2024-01-15" },
                { id: 2, target: "10.0.0.55", type: "IP", scope: "192.168.1.10", date_added: "2024-01-16" },
            ]);
            setLoading(false);
        }
    };

    const loadClients = async () => {
        try {
            const response = await fetchClients();
            setClients(response.data);
        } catch (error) {
            // fallback mock if fetch fails
            setClients([
                { name: "Admin_MacBook_Pro", ip: "192.168.1.5" },
                { name: "Production_Server_01", ip: "192.168.1.10" }
            ]);
        }
    };

    const handleAddPolicy = async (newPolicy) => {
        try {
            // Optimistic update
            const tempId = Date.now();
            const optimisticPolicy = { id: tempId, ...newPolicy, date_added: new Date().toISOString().split('T')[0] };
            setPolicies([optimisticPolicy, ...policies]);

            await addPolicy(newPolicy);
            // In real app, re-fetch to get server ID, or use response
            loadPolicies();
        } catch (error) {
            console.error("Failed to add policy", error);
            // Revert on failure (simplified)
            loadPolicies();
        }
    };

    const handleDeletePolicy = async (id) => {
        try {
            setPolicies(policies.filter(p => p.id !== id));
            await deletePolicy(id);
        } catch (error) {
            console.error("Failed to delete policy", error);
            loadPolicies();
        }
    };

    return (
        <div style={{ maxWidth: '1000px', margin: '0 auto' }}>
            <div>
                <h2 style={{ fontSize: '1.5rem', fontWeight: 'bold', marginBottom: '0.5rem' }}>Policy Engine</h2>
                <p style={{ color: 'var(--text-secondary)', marginBottom: '2rem' }}>Define global and client-specific blocking rules.</p>
            </div>

            <PolicyForm onAdd={handleAddPolicy} clients={clients} />
            <PolicyList policies={policies} onDelete={handleDeletePolicy} />
        </div>
    );
};

export default PolicyEngine;
