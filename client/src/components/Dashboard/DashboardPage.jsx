import { useState, useEffect } from 'react';
import { analyticsAPI } from '../../services/api';
import { Chart as ChartJS, ArcElement, Tooltip, Legend, CategoryScale, LinearScale, BarElement, PointElement, LineElement, Filler } from 'chart.js';
import { Doughnut, Bar, Line } from 'react-chartjs-2';

ChartJS.register(ArcElement, Tooltip, Legend, CategoryScale, LinearScale, BarElement, PointElement, LineElement, Filler);

const STATUS_LABELS = { todo: 'To Do', in_progress: 'In Progress', review: 'Review', done: 'Done' };
const STATUS_COLORS = ['#94a3b8', '#3b82f6', '#8b5cf6', '#10b981'];
const PRIORITY_COLORS = ['#10b981', '#f59e0b', '#f97316', '#f43f5e'];

export default function DashboardPage() {
  const [overview, setOverview] = useState(null);
  const [charts, setCharts] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([analyticsAPI.getOverview(), analyticsAPI.getCharts()])
      .then(([ov, ch]) => { setOverview(ov.data.overview); setCharts(ch.data.charts); })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="loader-container"><div className="loader"></div></div>;

  const metrics = [
    { icon: '📁', value: overview?.totalProjects || 0, label: 'Total Projects', color: 'var(--accent-blue)' },
    { icon: '✅', value: overview?.completedTasks || 0, label: 'Completed Tasks', color: 'var(--accent-emerald)' },
    { icon: '📋', value: overview?.totalTasks || 0, label: 'Total Tasks', color: 'var(--accent-violet)' },
    { icon: '👥', value: overview?.teamMembers || 0, label: 'Team Members', color: 'var(--accent-cyan)' },
  ];

  const statusData = {
    labels: charts?.statusDistribution?.map(s => STATUS_LABELS[s.status] || s.status) || [],
    datasets: [{ data: charts?.statusDistribution?.map(s => s.count) || [], backgroundColor: STATUS_COLORS, borderWidth: 0 }]
  };

  const projectData = {
    labels: charts?.projectTasks?.map(p => p.name) || [],
    datasets: [
      { label: 'Total', data: charts?.projectTasks?.map(p => p.count) || [], backgroundColor: 'rgba(59,130,246,0.6)', borderRadius: 6 },
      { label: 'Completed', data: charts?.projectTasks?.map(p => p.completed) || [], backgroundColor: 'rgba(16,185,129,0.6)', borderRadius: 6 },
    ]
  };

  const workloadData = {
    labels: charts?.workload?.map(w => w.name) || [],
    datasets: [{ label: 'Active Tasks', data: charts?.workload?.map(w => w.count) || [],
      borderColor: '#8b5cf6', backgroundColor: 'rgba(139,92,246,0.1)', fill: true, tension: 0.4, pointRadius: 4 }]
  };

  const chartOpts = { responsive: true, maintainAspectRatio: false, plugins: { legend: { labels: { color: '#94a3b8', font: { size: 12 } } } },
    scales: { x: { ticks: { color: '#64748b' }, grid: { color: 'rgba(255,255,255,0.05)' } }, y: { ticks: { color: '#64748b' }, grid: { color: 'rgba(255,255,255,0.05)' } } }
  };

  return (
    <div className="slide-up">
      <div className="page-header"><h1>Dashboard</h1>
        <div className="badge badge-active" style={{fontSize:13, padding:'6px 14px'}}>
          {overview?.completionRate || 0}% Overall Completion
        </div>
      </div>

      <div className="metrics-grid">
        {metrics.map((m, i) => (
          <div className="metric-card" key={i}>
            <div className="metric-icon">{m.icon}</div>
            <div className="metric-value" style={{color: m.color}}>{m.value}</div>
            <div className="metric-label">{m.label}</div>
          </div>
        ))}
      </div>

      <div className="charts-grid">
        <div className="glass-card chart-card">
          <h3>Task Status Distribution</h3>
          <div style={{height: 260, display:'flex', justifyContent:'center'}}>
            <Doughnut data={statusData} options={{...chartOpts, cutout: '65%', scales: undefined}} />
          </div>
        </div>
        <div className="glass-card chart-card">
          <h3>Tasks Per Project</h3>
          <div style={{height: 260}}><Bar data={projectData} options={chartOpts} /></div>
        </div>
        <div className="glass-card chart-card" style={{gridColumn: 'span 2'}}>
          <h3>Team Workload</h3>
          <div style={{height: 260}}><Line data={workloadData} options={chartOpts} /></div>
        </div>
      </div>
    </div>
  );
}
