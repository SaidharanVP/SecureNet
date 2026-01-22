import PropTypes from 'prop-types';
import { Trash2, AlertTriangle, Globe } from 'lucide-react';

const PolicyList = ({ policies, onDelete }) => {
    return (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            <div style={{ padding: '1rem', borderBottom: '1px solid var(--border-color)', backgroundColor: 'rgba(0,0,0,0.1)' }}>
                <h3 style={{ fontSize: '1rem', fontWeight: 600 }}>Active Rules</h3>
            </div>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
                <thead>
                    <tr style={{ borderBottom: '1px solid var(--border-color)', backgroundColor: 'rgba(0,0,0,0.2)' }}>
                        <th style={{ padding: '1rem', color: 'var(--text-secondary)', fontWeight: 600 }}>Target</th>
                        <th style={{ padding: '1rem', color: 'var(--text-secondary)', fontWeight: 600 }}>Type</th>
                        <th style={{ padding: '1rem', color: 'var(--text-secondary)', fontWeight: 600 }}>Scope</th>
                        <th style={{ padding: '1rem', color: 'var(--text-secondary)', fontWeight: 600 }}>Date Added</th>
                        <th style={{ padding: '1rem', color: 'var(--text-secondary)', fontWeight: 600 }}>Remarks</th>
                        <th style={{ padding: '1rem', color: 'var(--text-secondary)', fontWeight: 600, textAlign: 'right' }}>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    {policies.length === 0 && (
                        <tr>
                            <td colSpan="6" style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>
                                No active policies.
                            </td>
                        </tr>
                    )}
                    {policies.map((policy) => (
                        <tr key={policy.id} style={{ borderBottom: '1px solid var(--border-color)' }}>
                            <td style={{ padding: '1rem', fontWeight: 500 }}>{policy.target}</td>
                            <td style={{ padding: '1rem' }}>
                                <span style={{
                                    display: 'inline-flex',
                                    alignItems: 'center',
                                    gap: '0.4rem',
                                    padding: '0.25rem 0.6rem',
                                    borderRadius: '0.25rem',
                                    fontSize: '0.75rem',
                                    fontWeight: 600,
                                    backgroundColor: 'var(--bg-primary)',
                                    border: '1px solid var(--border-color)',
                                    color: 'var(--text-primary)'
                                }}>
                                    {policy.type === 'DOMAIN' ? <Globe size={12} /> : <AlertTriangle size={12} />}
                                    {policy.type}
                                </span>
                            </td>
                            <td style={{ padding: '1rem', fontSize: '0.85rem' }}>
                                <span style={{
                                    padding: '0.25rem 0.5rem',
                                    borderRadius: '999px',
                                    backgroundColor: policy.scope === 'GLOBAL' ? 'var(--accent-blue-dim)' : 'rgba(255,255,255,0.1)',
                                    color: policy.scope === 'GLOBAL' ? 'var(--accent-blue)' : 'var(--text-secondary)'
                                }}>
                                    {policy.scope || 'GLOBAL'}
                                </span>
                            </td>
                            <td style={{ padding: '1rem', color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
                                {policy.date_added || new Date().toLocaleDateString()}
                            </td>
                            <td style={{ padding: '1rem', fontSize: '0.85rem', fontWeight: 500 }}>
                                <span style={{
                                    color: policy.remarks && policy.remarks.includes('Swarm') ? 'var(--accent-red)' : 'var(--text-secondary)'
                                }}>
                                    {policy.remarks || '-'}
                                </span>
                            </td>
                            <td style={{ padding: '1rem', textAlign: 'right' }}>
                                <button
                                    onClick={() => onDelete(policy.id)}
                                    style={{
                                        background: 'transparent',
                                        border: 'none',
                                        color: 'var(--accent-red)',
                                        cursor: 'pointer',
                                        padding: '0.5rem',
                                        borderRadius: '0.25rem'
                                    }}
                                    title="Delete Rule"
                                >
                                    <Trash2 size={18} />
                                </button>
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
};

PolicyList.propTypes = {
    policies: PropTypes.array.isRequired,
    onDelete: PropTypes.func.isRequired,
};

export default PolicyList;
