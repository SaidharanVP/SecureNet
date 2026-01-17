import PropTypes from 'prop-types';
import {
    BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer
} from 'recharts';

const NetworkUsageChart = ({ data }) => {
    return (
        <div style={{ width: '100%', height: '400px' }}>
            <ResponsiveContainer>
                <BarChart
                    data={data}
                    margin={{ top: 20, right: 30, left: 20, bottom: 5 }}
                >
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" vertical={false} />
                    <XAxis
                        dataKey="name"
                        stroke="var(--text-secondary)"
                        tick={{ fontSize: 12 }}
                    />
                    <YAxis
                        stroke="var(--text-secondary)"
                        tick={{ fontSize: 12 }}
                        label={{ value: 'MB/s', angle: -90, position: 'insideLeft', fill: 'var(--text-secondary)' }}
                    />
                    <Tooltip
                        cursor={{ fill: 'rgba(255,255,255,0.05)' }}
                        contentStyle={{ backgroundColor: 'var(--bg-secondary)', borderColor: 'var(--border-color)', color: 'var(--text-primary)' }}
                        itemStyle={{ color: 'var(--text-primary)' }}
                    />
                    <Legend wrapperStyle={{ color: 'var(--text-secondary)' }} />
                    <Bar dataKey="download" name="Download" fill="var(--accent-blue)" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="upload" name="Upload" fill="var(--accent-green)" radius={[4, 4, 0, 0]} />
                </BarChart>
            </ResponsiveContainer>
        </div>
    );
};

NetworkUsageChart.propTypes = {
    data: PropTypes.array.isRequired,
};

export default NetworkUsageChart;
