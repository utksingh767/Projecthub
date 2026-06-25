import { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { projectsAPI, tasksAPI, authAPI } from '../../services/api';
import { useSocket } from '../../context/SocketContext';

const COLUMNS = [
  { id: 'todo', title: 'To Do', icon: '📋', color: '#94a3b8' },
  { id: 'in_progress', title: 'In Progress', icon: '🔄', color: '#3b82f6' },
  { id: 'review', title: 'Review', icon: '👀', color: '#8b5cf6' },
  { id: 'done', title: 'Done', icon: '✅', color: '#10b981' },
];

export default function BoardPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { joinProject, leaveProject, emitTaskMoved, emitTaskCreated, socket } = useSocket();
  const [project, setProject] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showTaskModal, setShowTaskModal] = useState(false);
  const [selectedTask, setSelectedTask] = useState(null);
  const [taskForm, setTaskForm] = useState({ title: '', description: '', priority: 'medium', assignee_id: '', due_date: '', status: 'todo' });
  const [draggedTask, setDraggedTask] = useState(null);
  const [newComment, setNewComment] = useState('');

  const loadData = useCallback(() => {
    Promise.all([
      projectsAPI.getOne(id),
      tasksAPI.getAll({ project_id: id }),
      authAPI.getUsers(),
    ]).then(([pRes, tRes, uRes]) => {
      setProject(pRes.data.project);
      setTasks(tRes.data.tasks);
      setUsers(uRes.data.users);
    }).catch(console.error).finally(() => setLoading(false));
  }, [id]);

  useEffect(() => { loadData(); joinProject?.(id); return () => leaveProject?.(id); }, [id, loadData, joinProject, leaveProject]);

  useEffect(() => {
    if (!socket) return;
    const onUpdated = () => loadData();
    socket.on('task:updated', onUpdated);
    socket.on('task:new', onUpdated);
    socket.on('task:removed', onUpdated);
    return () => { socket.off('task:updated', onUpdated); socket.off('task:new', onUpdated); socket.off('task:removed', onUpdated); };
  }, [socket, loadData]);

  const handleDragStart = (e, task) => { setDraggedTask(task); e.dataTransfer.effectAllowed = 'move'; };
  const handleDragOver = (e) => { e.preventDefault(); e.currentTarget.classList.add('over'); };
  const handleDragLeave = (e) => { e.currentTarget.classList.remove('over'); };
  const handleDrop = async (e, newStatus) => {
    e.preventDefault(); e.currentTarget.classList.remove('over');
    if (!draggedTask || draggedTask.status === newStatus) return;
    setTasks(prev => prev.map(t => t.id === draggedTask.id ? {...t, status: newStatus} : t));
    await tasksAPI.update(draggedTask.id, { status: newStatus });
    emitTaskMoved?.({ projectId: id, taskId: draggedTask.id, status: newStatus });
    setDraggedTask(null);
    loadData();
  };

  const handleCreateTask = async (e) => {
    e.preventDefault();
    const res = await tasksAPI.create({ ...taskForm, project_id: id, assignee_id: taskForm.assignee_id || null });
    emitTaskCreated?.({ projectId: id, task: res.data.task });
    setTaskForm({ title: '', description: '', priority: 'medium', assignee_id: '', due_date: '', status: 'todo' });
    setShowTaskModal(false);
    loadData();
  };

  const openTaskDetail = async (task) => {
    const res = await tasksAPI.getOne(task.id);
    setSelectedTask(res.data.task);
  };

  const handleAddComment = async (e) => {
    e.preventDefault();
    if (!newComment.trim()) return;
    await tasksAPI.addComment(selectedTask.id, newComment);
    setNewComment('');
    const res = await tasksAPI.getOne(selectedTask.id);
    setSelectedTask(res.data.task);
  };

  if (loading) return <div className="loader-container"><div className="loader"></div></div>;
  if (!project) return <div className="empty-state"><p>Project not found</p></div>;

  const getColumnTasks = (status) => tasks.filter(t => t.status === status);

  return (
    <div className="slide-up">
      <div className="page-header">
        <div>
          <button className="btn btn-secondary btn-sm" onClick={() => navigate('/projects')} style={{marginBottom: 8}}>← Back</button>
          <h1>{project.name}</h1>
          <p style={{fontSize: 14, color: 'var(--text-secondary)', marginTop: 4}}>{project.description}</p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowTaskModal(true)}>+ Add Task</button>
      </div>

      <div className="kanban-board">
        {COLUMNS.map(col => (
          <div key={col.id} className="kanban-column">
            <div className="column-header">
              <div className="column-title">
                <span>{col.icon}</span> {col.title}
                <span className="column-count">{getColumnTasks(col.id).length}</span>
              </div>
            </div>
            <div className="column-tasks" onDragOver={handleDragOver} onDragLeave={handleDragLeave}
              onDrop={(e) => handleDrop(e, col.id)}>
              {getColumnTasks(col.id).map(task => (
                <div key={task.id} className={`task-card ${draggedTask?.id === task.id ? 'dragging' : ''}`}
                  draggable onDragStart={(e) => handleDragStart(e, task)} onClick={() => openTaskDetail(task)}>
                  <div className="task-card-labels">
                    <span className={`badge badge-${task.priority}`}>{task.priority}</span>
                  </div>
                  <div className="task-card-title">{task.title}</div>
                  <div className="task-card-meta">
                    {task.due_date && (
                      <span className={`task-card-due ${new Date(task.due_date) < new Date() ? 'overdue' : ''}`}>
                        📅 {new Date(task.due_date).toLocaleDateString()}
                      </span>
                    )}
                    {task.assignee_avatar && <div className="avatar sm">{task.assignee_avatar}</div>}
                  </div>
                </div>
              ))}
              {getColumnTasks(col.id).length === 0 && <div className="drop-zone" onDragOver={handleDragOver} onDragLeave={handleDragLeave} onDrop={(e) => handleDrop(e, col.id)}>
                <p style={{textAlign:'center', padding: 16, color:'var(--text-muted)', fontSize: 13}}>Drop tasks here</p>
              </div>}
            </div>
          </div>
        ))}
      </div>

      {/* Create Task Modal */}
      {showTaskModal && (
        <div className="modal-overlay" onClick={e => e.target === e.currentTarget && setShowTaskModal(false)}>
          <div className="modal">
            <div className="modal-header"><h2 className="modal-title">New Task</h2><button className="modal-close" onClick={() => setShowTaskModal(false)}>×</button></div>
            <form onSubmit={handleCreateTask}>
              <div className="modal-body">
                <div className="form-group"><label className="form-label">Title</label>
                  <input className="form-input" required value={taskForm.title} onChange={e => setTaskForm({...taskForm, title: e.target.value})} /></div>
                <div className="form-group"><label className="form-label">Description</label>
                  <textarea className="form-textarea" value={taskForm.description} onChange={e => setTaskForm({...taskForm, description: e.target.value})} /></div>
                <div style={{display:'flex', gap:12}}>
                  <div className="form-group" style={{flex:1}}><label className="form-label">Priority</label>
                    <select className="form-select" value={taskForm.priority} onChange={e => setTaskForm({...taskForm, priority: e.target.value})}>
                      <option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option>
                    </select></div>
                  <div className="form-group" style={{flex:1}}><label className="form-label">Status</label>
                    <select className="form-select" value={taskForm.status} onChange={e => setTaskForm({...taskForm, status: e.target.value})}>
                      {COLUMNS.map(c => <option key={c.id} value={c.id}>{c.title}</option>)}
                    </select></div>
                </div>
                <div style={{display:'flex', gap:12}}>
                  <div className="form-group" style={{flex:1}}><label className="form-label">Assignee</label>
                    <select className="form-select" value={taskForm.assignee_id} onChange={e => setTaskForm({...taskForm, assignee_id: e.target.value})}>
                      <option value="">Unassigned</option>
                      {users.map(u => <option key={u.id} value={u.id}>{u.name}</option>)}
                    </select></div>
                  <div className="form-group" style={{flex:1}}><label className="form-label">Due Date</label>
                    <input className="form-input" type="date" value={taskForm.due_date} onChange={e => setTaskForm({...taskForm, due_date: e.target.value})} /></div>
                </div>
              </div>
              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={() => setShowTaskModal(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Create Task</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Task Detail Modal */}
      {selectedTask && (
        <div className="modal-overlay" onClick={e => e.target === e.currentTarget && setSelectedTask(null)}>
          <div className="modal" style={{maxWidth: 560}}>
            <div className="modal-header"><h2 className="modal-title">{selectedTask.title}</h2><button className="modal-close" onClick={() => setSelectedTask(null)}>×</button></div>
            <div className="modal-body">
              <div style={{display:'flex', gap:8, flexWrap:'wrap'}}>
                <span className={`badge badge-${selectedTask.priority}`}>{selectedTask.priority}</span>
                <span className={`badge badge-${selectedTask.status}`}>{selectedTask.status.replace('_',' ')}</span>
              </div>
              {selectedTask.description && <p style={{fontSize:14, color:'var(--text-secondary)'}}>{selectedTask.description}</p>}
              <div style={{display:'flex', gap:16, fontSize:13, color:'var(--text-muted)'}}>
                {selectedTask.assignee_name && <span>👤 {selectedTask.assignee_name}</span>}
                {selectedTask.due_date && <span>📅 {new Date(selectedTask.due_date).toLocaleDateString()}</span>}
              </div>
              <hr style={{border:'none', borderTop:'1px solid var(--border-glass)', margin:'8px 0'}} />
              <h4 style={{fontSize:15, marginBottom:8}}>Comments ({selectedTask.comments?.length || 0})</h4>
              {selectedTask.comments?.map(c => (
                <div key={c.id} className="comment-item">
                  <div className="avatar sm">{c.user_avatar}</div>
                  <div className="comment-content">
                    <div className="comment-header">
                      <span className="comment-author">{c.user_name}</span>
                      <span className="comment-time">{new Date(c.created_at).toLocaleString()}</span>
                    </div>
                    <div className="comment-text">{c.content}</div>
                  </div>
                </div>
              ))}
              <form className="comment-form" onSubmit={handleAddComment}>
                <input className="form-input" placeholder="Add a comment..." value={newComment} onChange={e => setNewComment(e.target.value)} />
                <button type="submit" className="btn btn-primary btn-sm">Send</button>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
