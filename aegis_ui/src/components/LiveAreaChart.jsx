import PropTypes from 'prop-types';
import {
    AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer
} from 'recharts';

const LiveAreaChart = ({ data }) => {
    return (
        <div style={{ width: '100%', height: '400px' }}>
            <ResponsiveContainer>
                <AreaChart
                    data={data}
                    margin={{ top: 10, right: 30, left: 0, bottom: 0 }}
                >
                    <defs>
                        <linearGradient id="colorClients" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="var(--accent-blue)" stopOpacity={0.4} />
                            <stop offset="95%" stopColor="var(--accent-blue)" stopOpacity={0} />
                        </linearGradient>
                        <linearGradient id="colorThreats" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="var(--accent-red)" stopOpacity={0.4} />
                            <stop offset="95%" stopColor="var(--accent-red)" stopOpacity={0} />
                        </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" vertical={false} />
                    <XAxis
                        dataKey="time"
                        stroke="var(--text-secondary)"
                        tick={{ fontSize: 12 }}
                        tickMargin={10}
                    />
                    <YAxis
                        stroke="var(--text-secondary)"
                        tick={{ fontSize: 12 }}
                    />
                    <Tooltip
                        contentStyle={{ backgroundColor: 'var(--bg-secondary)', borderColor: 'var(--border-color)', color: 'var(--text-primary)' }}
                        itemStyle={{ color: 'var(--text-primary)' }}
                    />
                    <Area
                        type="monotone"
                        dataKey="clients"
                        stroke="var(--accent-blue)"
                        fillOpacity={1}
                        fill="url(#colorClients)"
                        strokeWidth={2}
                    />
                    <Area
                        type="monotone"
                        dataKey="threats"
                        stroke="var(--accent-red)"
                        fillOpacity={1}
                        fill="url(#colorThreats)"
                        strokeWidth={2}
                    />
                </AreaChart>
            </ResponsiveContainer>
        </div>
    );
};

LiveAreaChart.propTypes = {
    data: PropTypes.array.isRequired,
};

export default LiveAreaChart;
