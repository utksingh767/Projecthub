import json
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from config.database import get_db, dict_from_row, dicts_from_rows

tasks_bp = Blueprint('tasks', __name__, url_prefix='/api/tasks')


@tasks_bp.route('/', methods=['GET'])
@jwt_required()
def list_tasks():
    conn = get_db()
    project_id = request.args.get('project_id')
    status = request.args.get('status')
    priority = request.args.get('priority')
    assignee_id = request.args.get('assignee_id')
    search = request.args.get('search')

    query = """SELECT t.*, u.name as assignee_name, u.avatar as assignee_avatar
        FROM tasks t LEFT JOIN users u ON t.assignee_id = u.id WHERE 1=1"""
    params = []

    if project_id:
        query += ' AND t.project_id = ?'; params.append(project_id)
    if status:
        query += ' AND t.status = ?'; params.append(status)
    if priority:
        query += ' AND t.priority = ?'; params.append(priority)
    if assignee_id:
        query += ' AND t.assignee_id = ?'; params.append(assignee_id)
    if search:
        query += ' AND (t.title LIKE ? OR t.description LIKE ?)'; params.extend([f'%{search}%', f'%{search}%'])

    query += ' ORDER BY t.position ASC, t.created_at DESC'
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify({'tasks': dicts_from_rows(rows)}), 200


@tasks_bp.route('/<int:task_id>', methods=['GET'])
@jwt_required()
def get_task(task_id):
    conn = get_db()
    row = conn.execute("""SELECT t.*, u.name as assignee_name, u.avatar as assignee_avatar
        FROM tasks t LEFT JOIN users u ON t.assignee_id = u.id WHERE t.id = ?""", (task_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({'error': 'Task not found'}), 404

    task = dict_from_row(row)
    comments = dicts_from_rows(conn.execute("""
        SELECT c.*, u.name as user_name, u.avatar as user_avatar
        FROM comments c JOIN users u ON c.user_id = u.id WHERE c.task_id = ? ORDER BY c.created_at ASC
    """, (task_id,)).fetchall())
    conn.close()

    task['comments'] = comments
    return jsonify({'task': task}), 200


@tasks_bp.route('/', methods=['POST'])
@jwt_required()
def create_task():
    uid = int(get_jwt_identity())
    data = request.get_json()
    title = data.get('title', '').strip()
    if not title:
        return jsonify({'error': 'Task title is required'}), 400

    project_id = data.get('project_id')
    if not project_id:
        return jsonify({'error': 'Project ID is required'}), 400

    description = data.get('description', '')
    priority = data.get('priority', 'medium')
    assignee_id = data.get('assignee_id')
    due_date = data.get('due_date')
    status = data.get('status', 'todo')

    conn = get_db()
    max_pos = conn.execute('SELECT MAX(position) as m FROM tasks WHERE project_id = ? AND status = ?',
                           (project_id, status)).fetchone()
    position = (max_pos['m'] or 0) + 1

    cursor = conn.execute(
        'INSERT INTO tasks (title, description, priority, project_id, assignee_id, due_date, status, position) VALUES (?,?,?,?,?,?,?,?)',
        (title, description, priority, project_id, assignee_id, due_date, status, position)
    )
    task_id = cursor.lastrowid

    conn.execute('INSERT INTO activities (action, entity_type, entity_id, user_id, project_id, details) VALUES (?,?,?,?,?,?)',
                 ('created', 'task', task_id, uid, project_id, json.dumps({'title': title})))
    conn.commit()

    task = dict_from_row(conn.execute("""SELECT t.*, u.name as assignee_name, u.avatar as assignee_avatar
        FROM tasks t LEFT JOIN users u ON t.assignee_id = u.id WHERE t.id = ?""", (task_id,)).fetchone())
    conn.close()
    return jsonify({'task': task}), 201


@tasks_bp.route('/<int:task_id>', methods=['PUT'])
@jwt_required()
def update_task(task_id):
    uid = int(get_jwt_identity())
    data = request.get_json()
    conn = get_db()

    row = conn.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({'error': 'Task not found'}), 404

    task = dict_from_row(row)
    old_status = task['status']

    title = data.get('title', task['title'])
    description = data.get('description', task['description'])
    new_status = data.get('status', task['status'])
    priority = data.get('priority', task['priority'])
    assignee_id = data.get('assignee_id', task['assignee_id'])
    due_date = data.get('due_date', task['due_date'])
    position = data.get('position', task['position'])

    conn.execute("""UPDATE tasks SET title=?, description=?, status=?, priority=?, assignee_id=?,
        due_date=?, position=?, updated_at=CURRENT_TIMESTAMP WHERE id=?""",
        (title, description, new_status, priority, assignee_id, due_date, position, task_id))

    action = 'moved' if new_status != old_status else 'updated'
    details = {'title': title, 'from': old_status, 'to': new_status} if action == 'moved' else {'title': title}

    conn.execute('INSERT INTO activities (action, entity_type, entity_id, user_id, project_id, details) VALUES (?,?,?,?,?,?)',
                 (action, 'task', task_id, uid, task['project_id'], json.dumps(details)))
    conn.commit()

    updated = dict_from_row(conn.execute("""SELECT t.*, u.name as assignee_name, u.avatar as assignee_avatar
        FROM tasks t LEFT JOIN users u ON t.assignee_id = u.id WHERE t.id = ?""", (task_id,)).fetchone())
    conn.close()
    return jsonify({'task': updated}), 200


@tasks_bp.route('/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_task(task_id):
    uid = int(get_jwt_identity())
    conn = get_db()
    row = conn.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({'error': 'Task not found'}), 404

    task = dict_from_row(row)
    conn.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
    conn.execute('INSERT INTO activities (action, entity_type, entity_id, user_id, project_id, details) VALUES (?,?,?,?,?,?)',
                 ('deleted', 'task', task_id, uid, task['project_id'], json.dumps({'title': task['title']})))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Task deleted'}), 200


@tasks_bp.route('/<int:task_id>/comments', methods=['POST'])
@jwt_required()
def add_comment(task_id):
    uid = int(get_jwt_identity())
    data = request.get_json()
    content = data.get('content', '').strip()
    if not content:
        return jsonify({'error': 'Comment content is required'}), 400

    conn = get_db()
    row = conn.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({'error': 'Task not found'}), 404

    task = dict_from_row(row)
    cursor = conn.execute('INSERT INTO comments (content, task_id, user_id) VALUES (?,?,?)',
                          (content, task_id, uid))
    comment_id = cursor.lastrowid

    conn.execute('INSERT INTO activities (action, entity_type, entity_id, user_id, project_id, details) VALUES (?,?,?,?,?,?)',
                 ('commented', 'task', task_id, uid, task['project_id'],
                  json.dumps({'title': task['title'], 'comment': content[:100]})))
    conn.commit()

    comment = dict_from_row(conn.execute("""SELECT c.*, u.name as user_name, u.avatar as user_avatar
        FROM comments c JOIN users u ON c.user_id = u.id WHERE c.id = ?""", (comment_id,)).fetchone())
    conn.close()
    return jsonify({'comment': comment}), 201
