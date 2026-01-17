import PropTypes from 'prop-types';

const StatCard = ({ title, value, icon: Icon, color }) => {
    return (
        <div className="card" style={{ display: 'flex', alignItems: 'center', gap: '1.5rem', borderLeft: `4px solid ${color}` }}>
            <div style={{
                padding: '0.75rem',
                borderRadius: '0.5rem',
                backgroundColor: `${color}20`,
                color: color,
                display: 'flex', alignItems: 'center', justifyContent: 'center'
            }}>
                {Icon && <Icon size={32} />}
            </div>
            <div>
                <h3 style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>{title}</h3>
                <p style={{ fontSize: '1.5rem', fontWeight: 'bold', lineHeight: 1.2 }}>{value}</p>
            </div>
        </div>
    );
};

StatCard.propTypes = {
    title: PropTypes.string.isRequired,
    value: PropTypes.oneOfType([PropTypes.string, PropTypes.number]).isRequired,
    icon: PropTypes.elementType,
    color: PropTypes.string,
};

StatCard.defaultProps = {
    color: 'var(--accent-blue)',
};

export default StatCard;
