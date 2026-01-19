import { useState, useEffect } from 'react';
import PropTypes from 'prop-types';
import { X, Globe, Clock, Shield, Plus, Trash2, AlertTriangle } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { fetchClientRules, addClientRule, deleteClientRule, isolateClient, approveClient, disapproveClient } from '../services/api';

// ... (code omitted for brevity) ...



const ClientDetails = ({ client, onClose, historyData, onClientUpdate }) => {
    const [rules, setRules] = useState([]);
    const [newRuleTarget, setNewRuleTarget] = useState('');
    const [newRuleType, setNewRuleType] = useState('DOMAIN');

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

        const newRule = { target: newRuleTarget, type: newRuleType };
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
                        <select
                            value={newRuleType}
                            onChange={(e) => setNewRuleType(e.target.value)}
                            style={{
                                padding: '0.5rem',
                                backgroundColor: 'var(--bg-primary)',
                                border: '1px solid var(--border-color)',
                                borderRadius: '0.375rem',
                                color: 'var(--text-primary)',
                                fontSize: '0.875rem',
                                outline: 'none',
                                cursor: 'pointer',
                                height: '38px' // Consistent height
                            }}
                        >
                            <option value="DOMAIN">Domain</option>
                            <option value="IP">IP Address</option>
                        </select>
                        <input
                            type="text"
                            value={newRuleTarget}
                            onChange={(e) => setNewRuleTarget(e.target.value)}
                            placeholder={newRuleType === 'DOMAIN' ? "example.com" : "192.168.1.5"}
                            style={{
                                flex: 1,
                                minWidth: 0,
                                padding: '0.5rem',
                                backgroundColor: 'var(--bg-primary)',
                                border: '1px solid var(--border-color)',
                                borderRadius: '0.375rem',
                                color: 'var(--text-primary)',
                                fontSize: '0.875rem',
                                outline: 'none',
                                height: '38px'
                            }}
                        />
                        <button
                            type="submit"
                            style={{
                                padding: '0 1rem',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                backgroundColor: 'var(--accent-blue)',
                                color: 'white',
                                border: 'none',
                                borderRadius: '0.375rem',
                                cursor: 'pointer',
                                height: '38px',
                                transition: 'opacity 0.2s'
                            }}
                            onMouseOver={(e) => e.currentTarget.style.opacity = '0.9'}
                            onMouseOut={(e) => e.currentTarget.style.opacity = '1'}
                            title="Add Rule"
                        >
                            <Plus size={18} />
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


                <div>
                    <h4 style={{ marginBottom: '1rem', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>ACTIONS</h4>

                    {client.is_approved === 0 ? (
                        <div style={{ display: 'flex', gap: '1rem', marginBottom: '1rem' }}>
                            <button
                                onClick={async () => {
                                    try {
                                        console.log("Approving:", client.ip);
                                        await approveClient(client.ip);
                                        if (onClientUpdate) onClientUpdate();
                                        onClose();
                                    } catch (error) {
                                        console.error("Approve Error:", error);
                                        alert("Failed to approve client. Check console for details.");
                                    }
                                }}
                                className="btn"
                                style={{ flex: 1, backgroundColor: 'var(--success-color, #22c55e)', color: 'white', border: 'none', padding: '0.75rem', borderRadius: '0.5rem', cursor: 'pointer', fontWeight: 'bold' }}
                            >
                                ✅ Approve
                            </button>
                            <button
                                onClick={async () => {
                                    try {
                                        console.log("Blocking (Disapproving):", client.ip);
                                        await disapproveClient(client.ip);
                                        if (onClientUpdate) onClientUpdate();
                                        onClose();
                                    } catch (error) {
                                        console.error("Block Error:", error);
                                        alert("Failed to block client.");
                                    }
                                }}
                                className="btn"
                                style={{ flex: 1, backgroundColor: 'var(--danger-color, #ef4444)', color: 'white', border: 'none', padding: '0.75rem', borderRadius: '0.5rem', cursor: 'pointer', fontWeight: 'bold' }}
                            >
                                🚫 Block
                            </button>
                        </div>
                    ) : (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginBottom: '1rem' }}>
                            <button
                                onClick={async () => {
                                    if (!window.confirm(`Are you sure you want to ISOLATE ${client.name}? They will be removed and can reconnect.`)) return;
                                    try {
                                        await isolateClient(client.ip);
                                        if (onClientUpdate) onClientUpdate();
                                        onClose();
                                    } catch (error) {
                                        alert("Failed to isolate client.");
                                    }
                                }}
                                className="btn"
                                style={{ width: '100%', backgroundColor: 'var(--accent-orange, #f59e0b)', color: 'white', border: 'none', padding: '0.75rem', borderRadius: '0.5rem', cursor: 'pointer', fontWeight: 'bold' }}
                            >
                                ⚠️ Isolate (Remove & Allow Retry)
                            </button>

                            <button
                                onClick={async () => {
                                    if (!window.confirm(`Are you sure you want to BLOCK ${client.name}? They will be banned from connecting.`)) return;
                                    try {
                                        await disapproveClient(client.ip);
                                        if (onClientUpdate) onClientUpdate();
                                        onClose();
                                    } catch (error) {
                                        alert("Failed to block client.");
                                    }
                                }}
                                className="btn"
                                style={{ width: '100%', backgroundColor: 'var(--danger-color, #ef4444)', color: 'white', border: 'none', padding: '0.75rem', borderRadius: '0.5rem', cursor: 'pointer', fontWeight: 'bold' }}
                            >
                                🚫 Block (Ban Device)
                            </button>
                        </div>
                    )}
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
