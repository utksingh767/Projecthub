import json
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from config.database import get_db, dict_from_row, dicts_from_rows

projects_bp = Blueprint('projects', __name__, url_prefix='/api/projects')


@projects_bp.route('/', methods=['GET'])
@jwt_required()
def list_projects():
    uid = int(get_jwt_identity())
    conn = get_db()
    rows = conn.execute("""
        SELECT p.*, u.name as owner_name, u.avatar as owner_avatar,
            (SELECT COUNT(*) FROM tasks WHERE project_id = p.id) as task_count,
            (SELECT COUNT(*) FROM tasks WHERE project_id = p.id AND status = 'done') as completed_tasks,
            (SELECT COUNT(*) FROM project_members WHERE project_id = p.id) as member_count
        FROM projects p
        JOIN users u ON p.owner_id = u.id
        JOIN project_members pm ON p.id = pm.project_id
        WHERE pm.user_id = ?
        ORDER BY p.created_at DESC
    """, (uid,)).fetchall()
    conn.close()
    return jsonify({'projects': dicts_from_rows(rows)}), 200


@projects_bp.route('/<int:project_id>', methods=['GET'])
@jwt_required()
def get_project(project_id):
    conn = get_db()
    row = conn.execute("""
        SELECT p.*, u.name as owner_name, u.avatar as owner_avatar
        FROM projects p JOIN users u ON p.owner_id = u.id WHERE p.id = ?
    """, (project_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({'error': 'Project not found'}), 404

    project = dict_from_row(row)

    members = dicts_from_rows(conn.execute("""
        SELECT u.id, u.name, u.email, u.avatar, pm.role
        FROM project_members pm JOIN users u ON pm.user_id = u.id WHERE pm.project_id = ?
    """, (project_id,)).fetchall())

    stats = dict_from_row(conn.execute("""
        SELECT COUNT(*) as total,
            SUM(CASE WHEN status = 'todo' THEN 1 ELSE 0 END) as todo,
            SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END) as in_progress,
            SUM(CASE WHEN status = 'review' THEN 1 ELSE 0 END) as review,
            SUM(CASE WHEN status = 'done' THEN 1 ELSE 0 END) as done
        FROM tasks WHERE project_id = ?
    """, (project_id,)).fetchone())

    conn.close()
    project['members'] = members
    project['stats'] = stats
    return jsonify({'project': project}), 200


@projects_bp.route('/', methods=['POST'])
@jwt_required()
def create_project():
    uid = int(get_jwt_identity())
    data = request.get_json()
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': 'Project name is required'}), 400

    description = data.get('description', '')
    priority = data.get('priority', 'medium')
    deadline = data.get('deadline')

    conn = get_db()
    cursor = conn.execute(
        'INSERT INTO projects (name, description, priority, owner_id, deadline) VALUES (?, ?, ?, ?, ?)',
        (name, description, priority, uid, deadline)
    )
    project_id = cursor.lastrowid

    conn.execute('INSERT INTO project_members (project_id, user_id, role) VALUES (?, ?, ?)',
                 (project_id, uid, 'owner'))
    conn.execute('INSERT INTO activities (action, entity_type, entity_id, user_id, project_id, details) VALUES (?, ?, ?, ?, ?, ?)',
                 ('created', 'project', project_id, uid, project_id, json.dumps({'name': name})))
    conn.commit()

    project = dict_from_row(conn.execute('SELECT * FROM projects WHERE id = ?', (project_id,)).fetchone())
    conn.close()
    return jsonify({'project': project}), 201


@projects_bp.route('/<int:project_id>', methods=['PUT'])
@jwt_required()
def update_project(project_id):
    uid = int(get_jwt_identity())
    data = request.get_json()
    conn = get_db()

    row = conn.execute('SELECT * FROM projects WHERE id = ?', (project_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({'error': 'Project not found'}), 404

    project = dict_from_row(row)
    name = data.get('name', project['name'])
    description = data.get('description', project['description'])
    status = data.get('status', project['status'])
    priority = data.get('priority', project['priority'])
    deadline = data.get('deadline', project['deadline'])

    conn.execute('UPDATE projects SET name=?, description=?, status=?, priority=?, deadline=? WHERE id=?',
                 (name, description, status, priority, deadline, project_id))
    conn.execute('INSERT INTO activities (action, entity_type, entity_id, user_id, project_id, details) VALUES (?,?,?,?,?,?)',
                 ('updated', 'project', project_id, uid, project_id, json.dumps({'name': name})))
    conn.commit()

    updated = dict_from_row(conn.execute('SELECT * FROM projects WHERE id = ?', (project_id,)).fetchone())
    conn.close()
    return jsonify({'project': updated}), 200


@projects_bp.route('/<int:project_id>', methods=['DELETE'])
@jwt_required()
def delete_project(project_id):
    conn = get_db()
    row = conn.execute('SELECT * FROM projects WHERE id = ?', (project_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({'error': 'Project not found'}), 404
    conn.execute('DELETE FROM projects WHERE id = ?', (project_id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Project deleted successfully'}), 200


@projects_bp.route('/<int:project_id>/members', methods=['POST'])
@jwt_required()
def add_member(project_id):
    data = request.get_json()
    user_id = data.get('userId')
    conn = get_db()

    existing = conn.execute('SELECT * FROM project_members WHERE project_id = ? AND user_id = ?',
                            (project_id, user_id)).fetchone()
    if existing:
        conn.close()
        return jsonify({'error': 'User is already a member'}), 409

    conn.execute('INSERT INTO project_members (project_id, user_id, role) VALUES (?, ?, ?)',
                 (project_id, user_id, 'member'))
    conn.commit()

    members = dicts_from_rows(conn.execute("""
        SELECT u.id, u.name, u.email, u.avatar, pm.role
        FROM project_members pm JOIN users u ON pm.user_id = u.id WHERE pm.project_id = ?
    """, (project_id,)).fetchall())
    conn.close()
    return jsonify({'members': members}), 200
