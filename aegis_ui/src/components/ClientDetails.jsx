import { useState, useEffect } from 'react';
import PropTypes from 'prop-types';
import { X, Globe, Clock, Shield, Plus, Trash2, AlertTriangle } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { fetchClientRules, addClientRule, deleteClientRule, isolateClient, approveClient } from '../services/api';

// ... (code omitted for brevity) ...



const ClientDetails = ({ client, onClose, historyData, onClientUpdate }) => {
    const [rules, setRules] = useState([]);
    const [newRuleTarget, setNewRuleTarget] = useState('');

    useEffect(() => {
        if (client) {
            loadRules(client.ip);
        }
    }, [client]);

    const loadRules = async (ip) => {
        try {
            const response = await fetchClientRules(ip);
            setRules(response.data);
        } catch (error) {
            // Mock data fallback
            setRules([
                { id: 101, target: 'social-media.com', type: 'DOMAIN', date_added: '2024-01-20' }
            ]);
        }
    };

    /* Update handleAddRule to reflect API structure if needed. 
     The endpoint takes { target, type } in body. 
     Our previous logic works, but let's Ensure we only send necessary data. */
    const handleAddRule = async (e) => {
        e.preventDefault();
        if (!newRuleTarget.trim()) return;

        const newRule = { target: newRuleTarget, type: 'DOMAIN' };
        try {
            // Optimistic
            const tempId = Date.now();
            setRules([{ id: tempId, ...newRule, date_added: new Date().toISOString().split('T')[0] }, ...rules]);
            setNewRuleTarget('');

            await addClientRule(client.ip, newRule);
            // In real scneario, maybe re-fetch to get valid ID
        } catch (error) {
            console.error("Failed to add client rule", error);
            loadRules(client.ip); // Revert
        }
    };

    const handleDeleteRule = async (ruleId) => {
        try {
            setRules(rules.filter(r => r.id !== ruleId));
            await deleteClientRule(client.ip, ruleId);
        } catch (error) {
            console.error("Failed to delete client rule", error);
        }
    };

    if (!client) return null;

    return (
        <div style={{
            height: '100%',
            backgroundColor: 'var(--bg-secondary)',
            borderLeft: '1px solid var(--border-color)',
            display: 'flex',
            flexDirection: 'column'
        }}>
            <div style={{
                padding: '1.5rem',
                borderBottom: '1px solid var(--border-color)',
                display: 'flex', alignItems: 'center', justifyContent: 'space-between'
            }}>
                <h2 style={{ fontSize: '1.25rem', fontWeight: 'bold' }}>Client Details</h2>
                <button onClick={onClose} style={{ background: 'none', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer' }}>
                    <X size={24} />
                </button>
            </div>

            <div style={{ padding: '1.5rem', flex: 1, overflowY: 'auto' }}>
                <div style={{ marginBottom: '2rem' }}>
                    <h3 style={{ fontSize: '1.5rem', color: 'var(--accent-blue)', marginBottom: '0.25rem' }}>{client.name}</h3>
                    <div style={{ display: 'flex', gap: '1rem', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
                        <span style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}><Globe size={14} /> {client.ip}</span>
                        <span style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}><Shield size={14} /> {client.os || 'Unknown OS'}</span>
                    </div>
                </div>

                <div className="card" style={{ marginBottom: '1.5rem' }}>
                    <h4 style={{ marginBottom: '1rem', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>TRAFFIC HISTORY</h4>
                    <div style={{ width: '100%', height: '200px' }}>
                        <ResponsiveContainer>
                            <LineChart data={historyData || []}>
                                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" vertical={false} />
                                <XAxis dataKey="time" stroke="var(--text-secondary)" tick={{ fontSize: 10 }} />
                                <YAxis stroke="var(--text-secondary)" tick={{ fontSize: 10 }} />
                                <Tooltip contentStyle={{ backgroundColor: 'var(--bg-primary)', borderColor: 'var(--border-color)' }} />
                                <Line type="monotone" dataKey="packets" stroke="var(--accent-blue)" strokeWidth={2} dot={false} />
                                <Line type="monotone" dataKey="threats" stroke="var(--accent-red)" strokeWidth={2} dot={false} />
                            </LineChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                {/* Client Specific Rules Section */}
                <div className="card" style={{ marginBottom: '1.5rem' }}>
                    <h4 style={{ marginBottom: '1rem', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>CLIENT RULES</h4>

                    <form onSubmit={handleAddRule} style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem' }}>
                        <input
                            type="text"
                            value={newRuleTarget}
                            onChange={(e) => setNewRuleTarget(e.target.value)}
                            placeholder="Block Domain for this client..."
                            style={{
                                flex: 1,
                                padding: '0.5rem',
                                backgroundColor: 'var(--bg-primary)',
                                border: '1px solid var(--border-color)',
                                borderRadius: '0.25rem',
                                color: 'var(--text-primary)',
                                fontSize: '0.875rem',
                                outline: 'none'
                            }}
                        />
                        <button
                            type="submit"
                            className="btn btn-primary"
                            style={{ padding: '0.5rem', display: 'flex', alignItems: 'center', justifyContent: 'center' }}
                        >
                            <Plus size={16} />
                        </button>
                    </form>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                        {rules.length === 0 && (
                            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', textAlign: 'center' }}>No specific rules for this client.</p>
                        )}
                        {rules.map(rule => (
                            <div key={rule.id} style={{
                                display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                                padding: '0.5rem', backgroundColor: 'var(--bg-primary)', borderRadius: '0.25rem', border: '1px solid var(--border-color)'
                            }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                    <AlertTriangle size={12} color="var(--accent-red)" />
                                    <span style={{ fontSize: '0.85rem' }}>{rule.target}</span>
                                </div>
                                <button
                                    onClick={() => handleDeleteRule(rule.id)}
                                    style={{ background: 'none', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer' }}
                                >
                                    <Trash2 size={14} />
                                </button>
                            </div>
                        ))}
                    </div>
                </div>

                import {fetchClientRules, addClientRule, deleteClientRule, isolateClient, approveClient} from '../services/api';

                // ... (existing code)

                <div>
                    <h4 style={{ marginBottom: '1rem', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>ACTIONS</h4>

                    {client.is_approved === 0 && (
                        <button
                            onClick={async () => {
                                try {
                                    await approveClient(client.ip);
                                    if (onClientUpdate) onClientUpdate();
                                    onClose();
                                } catch (error) {
                                    alert("Failed to approve client.");
                                }
                            }}
                            className="btn btn-primary"
                            style={{ width: '100%', marginBottom: '1rem' }}
                        >
                            Approve Device
                        </button>
                    )}

                    {client.is_approved === 0 && (
                        <button
                            onClick={async () => {
                                try {
                                    await approveClient(client.ip);
                                    if (onClientUpdate) onClientUpdate();
                                    onClose();
                                } catch (error) {
                                    alert("Failed to approve client.");
                                }
                            }}
                            className="btn btn-primary"
                            style={{ width: '100%', marginBottom: '1rem' }}
                        >
                            Approve Device
                        </button>
                    )}

                    <button
                        onClick={async () => {
                            if (!window.confirm(`Are you sure you want to isolate/remove ${client.name}?`)) return;
                            try {
                                console.log(`Attempting to isolate ${client.ip}...`);
                                await isolateClient(client.ip);
                                console.log("Isolation successful");
                                if (onClientUpdate) onClientUpdate();
                                onClose();
                            } catch (error) {
                                console.error("Failed to isolate client", error);
                                alert(`Failed to isolate client: ${error.message}`);
                            }
                        }}
                        className="btn btn-danger"
                        style={{ width: '100%' }}
                    >
                        Isolate Endpoint
                    </button>
                </div>
            </div>
        </div>
    );
};

ClientDetails.propTypes = {
    client: PropTypes.object,
    onClose: PropTypes.func.isRequired,
    historyData: PropTypes.array,
};

export default ClientDetails;
