import PropTypes from 'prop-types';
import { Laptop, Smartphone, Server, Eye } from 'lucide-react';

const getIcon = (type) => {
    switch (type?.toLowerCase()) {
        case 'mobile': return Smartphone;
        case 'server': return Server;
        default: return Laptop;
    }
};

const ClientTable = ({ clients, onView, onBlock }) => {
    return (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
                <thead>
                    <tr style={{ borderBottom: '1px solid var(--border-color)', backgroundColor: 'rgba(0,0,0,0.2)' }}>
                        <th style={{ padding: '1rem', color: 'var(--text-secondary)', fontWeight: 600 }}>Device</th>
                        <th style={{ padding: '1rem', color: 'var(--text-secondary)', fontWeight: 600 }}>IP Address</th>
                        <th style={{ padding: '1rem', color: 'var(--text-secondary)', fontWeight: 600 }}>Status</th>
                        <th style={{ padding: '1rem', color: 'var(--text-secondary)', fontWeight: 600, textAlign: 'right' }}>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    {clients.length === 0 && (
                        <tr>
                            <td colSpan="4" style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>
                                No clients connected.
                            </td>
                        </tr>
                    )}
                    {clients.map((client) => {
                        const Icon = getIcon(client.type);
                        return (
                            <tr key={client.id} style={{ borderBottom: '1px solid var(--border-color)', transition: 'background 0.2s' }}>
                                <td style={{ padding: '1rem', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                                    <Icon size={18} color="var(--accent-blue)" />
                                    <span style={{ fontWeight: 500 }}>{client.name}</span>
                                </td>
                                <td style={{ padding: '1rem', fontFamily: 'monospace', color: 'var(--text-secondary)' }}>{client.ip}</td>
                                <td style={{ padding: '1rem' }}>
                                    <span style={{
                                        padding: '0.25rem 0.5rem',
                                        borderRadius: '999px',
                                        fontSize: '0.75rem',
                                        fontWeight: 600,
                                        backgroundColor: client.status === 'online' ? 'var(--accent-green-dim)' : 'var(--accent-red-dim)',
                                        color: client.status === 'online' ? 'var(--accent-green)' : 'var(--accent-red)'
                                    }}>
                                        {client.status.toUpperCase()}
                                    </span>
                                </td>
                                <td style={{ padding: '1rem', textAlign: 'right' }}>
                                    <button
                                        className="btn"
                                        onClick={() => onView(client)}
                                        style={{
                                            marginRight: '0.5rem',
                                            color: 'var(--accent-blue)',
                                            borderColor: 'var(--border-color)',
                                            backgroundColor: 'transparent'
                                        }}
                                    >
                                        View
                                    </button>
                                </td>
                            </tr>
                        );
                    })}
                </tbody>
            </table>
        </div>
    );
};

ClientTable.propTypes = {
    clients: PropTypes.array.isRequired,
    onView: PropTypes.func.isRequired,
    onBlock: PropTypes.func,
};

export default ClientTable;
