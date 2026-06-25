import { useState, useEffect } from 'react';
import { analyticsAPI } from '../../services/api';

const ICONS = { created: '✨', moved: '↗️', updated: '✏️', deleted: '🗑️', commented: '💬', assigned: '👤' };

export default function ActivityPage() {
  const [activities, setActivities] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    analyticsAPI.getActivities({ limit: 50 })
      .then(r => setActivities(r.data.activities))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="loader-container"><div className="loader"></div></div>;

  const parseDetails = (d) => { try { return JSON.parse(d); } catch { return {}; } };

  const getDescription = (a) => {
    const d = parseDetails(a.details);
    switch (a.action) {
      case 'created': return <><strong>{a.user_name}</strong> created {a.entity_type} <strong>{d.name || d.title}</strong></>;
      case 'moved': return <><strong>{a.user_name}</strong> moved <strong>{d.title}</strong> from {d.from?.replace('_',' ')} to {d.to?.replace('_',' ')}</>;
      case 'updated': return <><strong>{a.user_name}</strong> updated {a.entity_type} <strong>{d.name || d.title}</strong></>;
      case 'deleted': return <><strong>{a.user_name}</strong> deleted task <strong>{d.title}</strong></>;
      case 'commented': return <><strong>{a.user_name}</strong> commented on <strong>{d.title}</strong></>;
      case 'assigned': return <><strong>{a.user_name}</strong> assigned <strong>{d.title}</strong> to {d.assignee}</>;
      default: return <><strong>{a.user_name}</strong> {a.action} {a.entity_type}</>;
    }
  };

  const timeAgo = (date) => {
    const s = Math.floor((new Date() - new Date(date)) / 1000);
    if (s < 60) return 'just now';
    if (s < 3600) return `${Math.floor(s/60)}m ago`;
    if (s < 86400) return `${Math.floor(s/3600)}h ago`;
    return `${Math.floor(s/86400)}d ago`;
  };

  return (
    <div className="slide-up">
      <div className="page-header"><h1>Activity Feed</h1></div>
      {activities.length === 0 ? (
        <div className="empty-state"><div className="empty-icon">🔔</div><p>No activity yet</p></div>
      ) : (
        <div className="glass-card" style={{padding: '8px 16px'}}>
          <div className="activity-list">
            {activities.map(a => (
              <div key={a.id} className="activity-item">
                <div className={`activity-icon ${a.action}`}>{ICONS[a.action] || '📌'}</div>
                <div className="activity-text">{getDescription(a)}
                  <div style={{fontSize:12, color:'var(--text-muted)', marginTop:2}}>{a.project_name}</div>
                </div>
                <span className="activity-time">{timeAgo(a.created_at)}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
