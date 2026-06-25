import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useSocket } from '../../context/SocketContext';

export default function Sidebar() {
  const { user, logout } = useAuth();
  const { onlineUsers } = useSocket();
  const navigate = useNavigate();

  const handleLogout = () => { logout(); navigate('/'); };

  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <div className="sidebar-logo">
          <div className="logo-icon">⚡</div>
          ProjectHub
        </div>
      </div>
      <nav className="sidebar-nav">
        <NavLink to="/dashboard" className={({isActive}) => `nav-item ${isActive ? 'active' : ''}`}>
          <span className="nav-icon">📊</span> Dashboard
        </NavLink>
        <NavLink to="/projects" className={({isActive}) => `nav-item ${isActive ? 'active' : ''}`}>
          <span className="nav-icon">📁</span> Projects
        </NavLink>
        <NavLink to="/activity" className={({isActive}) => `nav-item ${isActive ? 'active' : ''}`}>
          <span className="nav-icon">🔔</span> Activity
        </NavLink>

        <div className="nav-section">Team ({onlineUsers.length} online)</div>
        {onlineUsers.slice(0, 5).map((u, i) => (
          <div key={i} className="nav-item" style={{ cursor: 'default', gap: 10 }}>
            <div className="online-dot"></div>
            <span style={{ fontSize: 13 }}>{u.userName}</span>
          </div>
        ))}
      </nav>
      <div className="sidebar-footer">
        <div className="avatar">{user?.avatar || '?'}</div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: 14, fontWeight: 500, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{user?.name}</div>
          <div style={{ fontSize: 12, color: 'var(--text-muted)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{user?.email}</div>
        </div>
        <button className="btn-icon" onClick={handleLogout} title="Logout">🚪</button>
      </div>
    </aside>
  );
}
