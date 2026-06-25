import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { projectsAPI } from '../../services/api';

export default function ProjectsPage() {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({ name: '', description: '', priority: 'medium', deadline: '' });
  const navigate = useNavigate();

  const load = () => {
    projectsAPI.getAll().then(r => setProjects(r.data.projects)).catch(console.error).finally(() => setLoading(false));
  };
  useEffect(load, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    await projectsAPI.create(form);
    setForm({ name: '', description: '', priority: 'medium', deadline: '' });
    setShowModal(false);
    load();
  };

  if (loading) return <div className="loader-container"><div className="loader"></div></div>;

  return (
    <div className="slide-up">
      <div className="page-header">
        <h1>Projects</h1>
        <button className="btn btn-primary" onClick={() => setShowModal(true)}>+ New Project</button>
      </div>
      {projects.length === 0 ? (
        <div className="empty-state"><div className="empty-icon">📁</div><p>No projects yet. Create your first project!</p></div>
      ) : (
        <div className="projects-grid">
          {projects.map(p => {
            const pct = p.task_count > 0 ? Math.round((p.completed_tasks / p.task_count) * 100) : 0;
            return (
              <div key={p.id} className="glass-card project-card" onClick={() => navigate(`/projects/${p.id}`)}>
                <div className="project-card-header">
                  <div>
                    <div className="project-card-title">{p.name}</div>
                    <span className={`badge badge-${p.priority}`}>{p.priority}</span>
                  </div>
                  <span className={`badge badge-${p.status}`}>{p.status}</span>
                </div>
                <div className="project-card-desc">{p.description || 'No description'}</div>
                <div className="project-card-footer">
                  <div className="project-progress">
                    <div className="progress-bar"><div className="progress-fill" style={{width: `${pct}%`}}></div></div>
                    <div className="progress-text">{p.completed_tasks}/{p.task_count} tasks · {pct}%</div>
                  </div>
                  <div style={{display:'flex', alignItems:'center', gap: 8}}>
                    <span style={{fontSize:12, color:'var(--text-muted)'}}>{p.member_count} 👥</span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
      {showModal && (
        <div className="modal-overlay" onClick={(e) => e.target === e.currentTarget && setShowModal(false)}>
          <div className="modal">
            <div className="modal-header">
              <h2 className="modal-title">New Project</h2>
              <button className="modal-close" onClick={() => setShowModal(false)}>×</button>
            </div>
            <form onSubmit={handleCreate}>
              <div className="modal-body">
                <div className="form-group"><label className="form-label">Name</label>
                  <input className="form-input" required value={form.name} onChange={e => setForm({...form, name: e.target.value})} placeholder="Project name" /></div>
                <div className="form-group"><label className="form-label">Description</label>
                  <textarea className="form-textarea" value={form.description} onChange={e => setForm({...form, description: e.target.value})} placeholder="What's this project about?" /></div>
                <div style={{display:'flex', gap: 12}}>
                  <div className="form-group" style={{flex:1}}><label className="form-label">Priority</label>
                    <select className="form-select" value={form.priority} onChange={e => setForm({...form, priority: e.target.value})}>
                      <option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option>
                    </select></div>
                  <div className="form-group" style={{flex:1}}><label className="form-label">Deadline</label>
                    <input className="form-input" type="date" value={form.deadline} onChange={e => setForm({...form, deadline: e.target.value})} /></div>
                </div>
              </div>
              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={() => setShowModal(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Create Project</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
