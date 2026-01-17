import { LayoutDashboard, Users, Shield, Radio, Activity } from 'lucide-react';
import PropTypes from 'prop-types';

const Sidebar = ({ activeTab, onTabChange }) => {
    const menuItems = [
        { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
        { id: 'clients', label: 'Client Manager', icon: Users },
        { id: 'policies', label: 'Policy Engine', icon: Shield },
    ];

    return (
        <aside style={{
            width: 'var(--sidebar-width)',
            backgroundColor: 'var(--bg-secondary)',
            borderRight: '1px solid var(--border-color)',
            display: 'flex',
            flexDirection: 'column',
            padding: '1.5rem'
        }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '3rem', paddingLeft: '0.5rem' }}>
                <div style={{
                    width: '32px', height: '32px',
                    background: 'linear-gradient(135deg, var(--accent-blue), #2563eb)',
                    borderRadius: '8px',
                    display: 'flex', alignItems: 'center', justifyContent: 'center'
                }}>
                    <Activity size={20} color="white" />
                </div>
                <h1 style={{ fontSize: '1.25rem', fontWeight: 'bold', letterSpacing: '0.5px' }}>AEGIS<span style={{ color: 'var(--accent-blue)' }}>.CMD</span></h1>
            </div>

            <nav style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                {menuItems.map((item) => {
                    const Icon = item.icon;
                    const isActive = activeTab === item.id;

                    return (
                        <button
                            key={item.id}
                            onClick={() => onTabChange(item.id)}
                            style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '0.75rem',
                                padding: '0.75rem 1rem',
                                backgroundColor: isActive ? 'var(--accent-blue-dim)' : 'transparent',
                                border: '1px solid',
                                borderColor: isActive ? 'rgba(59, 130, 246, 0.2)' : 'transparent',
                                borderRadius: '0.5rem',
                                color: isActive ? 'var(--accent-blue)' : 'var(--text-secondary)',
                                cursor: 'pointer',
                                textAlign: 'left',
                                fontSize: '0.95rem',
                                fontWeight: isActive ? 600 : 500,
                                transition: 'all 0.2s',
                            }}
                        >
                            <Icon size={18} />
                            {item.label}
                            {isActive && (
                                <div style={{
                                    marginLeft: 'auto',
                                    width: '6px',
                                    height: '6px',
                                    borderRadius: '50%',
                                    backgroundColor: 'var(--accent-blue)',
                                    boxShadow: '0 0 8px var(--accent-blue)'
                                }} />
                            )}
                        </button>
                    );
                })}
            </nav>

            <div style={{ marginTop: 'auto', paddingTop: '2rem', borderTop: '1px solid var(--border-color)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', color: 'var(--text-muted)', fontSize: '0.875rem' }}>
                    <div style={{ width: '8px', height: '8px', backgroundColor: 'var(--accent-green)', borderRadius: '50%', boxShadow: '0 0 8px var(--accent-green)' }}></div>
                    System Online
                </div>
            </div>
        </aside>
    );
};

Sidebar.propTypes = {
    activeTab: PropTypes.string.isRequired,
    onTabChange: PropTypes.func.isRequired,
};

export default Sidebar;
