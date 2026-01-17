import { useState } from 'react';
import PropTypes from 'prop-types';
import { Plus } from 'lucide-react';

const PolicyForm = ({ onAdd, clients }) => {
    const [target, setTarget] = useState('');
    const [type, setType] = useState('DOMAIN');
    const [scope, setScope] = useState('GLOBAL'); // 'GLOBAL' or clientIP

    const handleSubmit = (e) => {
        e.preventDefault();
        if (!target.trim()) return;

        // scope is either 'GLOBAL' or the IP of the client
        onAdd({ target, type, scope });
        setTarget('');
        setScope('GLOBAL');
    };

    return (
        <div className="card" style={{ marginBottom: '1.5rem' }}>
            <h3 style={{ fontSize: '1.125rem', fontWeight: 600, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                Add Blocking Rule
            </h3>
            <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '1rem', alignItems: 'end', flexWrap: 'wrap' }}>
                <div style={{ flex: 1, minWidth: '200px' }}>
                    <label style={{ display: 'block', fontSize: '0.875rem', color: 'var(--text-secondary)', marginBottom: '0.5rem' }}>
                        Target (Domain or IP)
                    </label>
                    <input
                        type="text"
                        value={target}
                        onChange={(e) => setTarget(e.target.value)}
                        placeholder="e.g., malicious-site.com or 192.168.1.100"
                        style={{
                            width: '100%',
                            padding: '0.625rem',
                            backgroundColor: 'var(--bg-primary)',
                            border: '1px solid var(--border-color)',
                            borderRadius: '0.375rem',
                            color: 'var(--text-primary)',
                            outline: 'none'
                        }}
                    />
                </div>

                <div style={{ width: '150px' }}>
                    <label style={{ display: 'block', fontSize: '0.875rem', color: 'var(--text-secondary)', marginBottom: '0.5rem' }}>
                        Type
                    </label>
                    <select
                        value={type}
                        onChange={(e) => setType(e.target.value)}
                        style={{
                            width: '100%',
                            padding: '0.625rem',
                            backgroundColor: 'var(--bg-primary)',
                            border: '1px solid var(--border-color)',
                            borderRadius: '0.375rem',
                            color: 'var(--text-primary)',
                            outline: 'none',
                            appearance: 'none'
                        }}
                    >
                        <option value="DOMAIN">DOMAIN</option>
                        <option value="IP">IP ADDRESS</option>
                    </select>
                </div>

                <div style={{ width: '200px' }}>
                    <label style={{ display: 'block', fontSize: '0.875rem', color: 'var(--text-secondary)', marginBottom: '0.5rem' }}>
                        Apply To
                    </label>
                    <select
                        value={scope}
                        onChange={(e) => setScope(e.target.value)}
                        style={{
                            width: '100%',
                            padding: '0.625rem',
                            backgroundColor: 'var(--bg-primary)',
                            border: '1px solid var(--border-color)',
                            borderRadius: '0.375rem',
                            color: 'var(--text-primary)',
                            outline: 'none',
                            appearance: 'none'
                        }}
                    >
                        <option value="GLOBAL">Global (All Clients)</option>
                        {clients && clients.map(client => (
                            <option key={client.ip} value={client.ip}>
                                {client.name} ({client.ip})
                            </option>
                        ))}
                    </select>
                </div>

                <button
                    type="submit"
                    className="btn btn-primary"
                    style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', height: '42px' }}
                >
                    <Plus size={18} />
                    Push Command
                </button>
            </form>
        </div>
    );
};

PolicyForm.propTypes = {
    onAdd: PropTypes.func.isRequired,
    clients: PropTypes.array,
};

export default PolicyForm;
