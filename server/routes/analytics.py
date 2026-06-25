from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from config.database import get_db, dict_from_row, dicts_from_rows

analytics_bp = Blueprint('analytics', __name__, url_prefix='/api/analytics')


@analytics_bp.route('/overview', methods=['GET'])
@jwt_required()
def overview():
    uid = int(get_jwt_identity())
    conn = get_db()

    total_projects = conn.execute("""SELECT COUNT(*) as c FROM projects p
        JOIN project_members pm ON p.id = pm.project_id WHERE pm.user_id = ?""", (uid,)).fetchone()['c']
    total_tasks = conn.execute("""SELECT COUNT(*) as c FROM tasks t
        JOIN projects p ON t.project_id = p.id JOIN project_members pm ON p.id = pm.project_id
        WHERE pm.user_id = ?""", (uid,)).fetchone()['c']
    completed_tasks = conn.execute("""SELECT COUNT(*) as c FROM tasks t
        JOIN projects p ON t.project_id = p.id JOIN project_members pm ON p.id = pm.project_id
        WHERE pm.user_id = ? AND t.status = 'done'""", (uid,)).fetchone()['c']
    team_members = conn.execute('SELECT COUNT(DISTINCT id) as c FROM users').fetchone()['c']
    conn.close()

    rate = round((completed_tasks / total_tasks) * 100) if total_tasks > 0 else 0
    return jsonify({'overview': {
        'totalProjects': total_projects, 'totalTasks': total_tasks,
        'completedTasks': completed_tasks, 'teamMembers': team_members,
        'completionRate': rate
    }}), 200


@analytics_bp.route('/charts', methods=['GET'])
@jwt_required()
def charts():
    uid = int(get_jwt_identity())
    conn = get_db()

    status_dist = dicts_from_rows(conn.execute("""SELECT t.status, COUNT(*) as count FROM tasks t
        JOIN projects p ON t.project_id = p.id JOIN project_members pm ON p.id = pm.project_id
        WHERE pm.user_id = ? GROUP BY t.status""", (uid,)).fetchall())

    priority_dist = dicts_from_rows(conn.execute("""SELECT t.priority, COUNT(*) as count FROM tasks t
        JOIN projects p ON t.project_id = p.id JOIN project_members pm ON p.id = pm.project_id
        WHERE pm.user_id = ? GROUP BY t.priority""", (uid,)).fetchall())

    project_tasks = dicts_from_rows(conn.execute("""SELECT p.name, COUNT(t.id) as count,
        SUM(CASE WHEN t.status = 'done' THEN 1 ELSE 0 END) as completed
        FROM projects p JOIN project_members pm ON p.id = pm.project_id
        LEFT JOIN tasks t ON p.id = t.project_id
        WHERE pm.user_id = ? GROUP BY p.id""", (uid,)).fetchall())

    workload = dicts_from_rows(conn.execute("""SELECT u.name, COUNT(t.id) as count FROM users u
        LEFT JOIN tasks t ON u.id = t.assignee_id AND t.status != 'done'
        GROUP BY u.id ORDER BY count DESC LIMIT 10""").fetchall())

    conn.close()
    return jsonify({'charts': {
        'statusDistribution': status_dist, 'priorityDistribution': priority_dist,
        'projectTasks': project_tasks, 'workload': workload
    }}), 200


@analytics_bp.route('/activities', methods=['GET'])
@jwt_required()
def activities():
    conn = get_db()
    project_id = request.args.get('project_id')
    limit = request.args.get('limit', 50, type=int)

    query = """SELECT a.*, u.name as user_name, u.avatar as user_avatar, p.name as project_name
        FROM activities a JOIN users u ON a.user_id = u.id JOIN projects p ON a.project_id = p.id WHERE 1=1"""
    params = []

    if project_id:
        query += ' AND a.project_id = ?'; params.append(project_id)
    query += ' ORDER BY a.created_at DESC LIMIT ?'; params.append(limit)

    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify({'activities': dicts_from_rows(rows)}), 200
