from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from flask_bcrypt import generate_password_hash, check_password_hash
from config.database import get_db, dict_from_row, dicts_from_rows

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not name:
        return jsonify({'error': 'Name is required'}), 400
    if not email:
        return jsonify({'error': 'Valid email is required'}), 400
    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400

    conn = get_db()
    existing = conn.execute('SELECT id FROM users WHERE email = ?', (email,)).fetchone()
    if existing:
        conn.close()
        return jsonify({'error': 'Email already registered'}), 409

    hashed = generate_password_hash(password).decode('utf-8')
    avatar = ''.join(w[0] for w in name.split() if w).upper()[:2]

    cursor = conn.execute(
        'INSERT INTO users (name, email, password, avatar) VALUES (?, ?, ?, ?)',
        (name, email, hashed, avatar)
    )
    user_id = cursor.lastrowid
    conn.commit()
    conn.close()

    user = {'id': user_id, 'name': name, 'email': email, 'avatar': avatar}
    token = create_access_token(identity=str(user_id))
    return jsonify({'user': user, 'token': token}), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not email or not password:
        return jsonify({'error': 'Email and password are required'}), 400

    conn = get_db()
    row = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
    conn.close()

    if not row:
        return jsonify({'error': 'Invalid email or password'}), 401

    user = dict_from_row(row)
    if not check_password_hash(user['password'], password):
        return jsonify({'error': 'Invalid email or password'}), 401

    token = create_access_token(identity=str(user['id']))
    del user['password']
    return jsonify({'user': user, 'token': token}), 200


@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_me():
    user_id = int(get_jwt_identity())
    conn = get_db()
    row = conn.execute(
        'SELECT id, name, email, avatar, created_at FROM users WHERE id = ?',
        (user_id,)
    ).fetchone()
    conn.close()

    if not row:
        return jsonify({'error': 'User not found'}), 404
    return jsonify({'user': dict_from_row(row)}), 200


@auth_bp.route('/users', methods=['GET'])
@jwt_required()
def list_users():
    conn = get_db()
    rows = conn.execute('SELECT id, name, email, avatar FROM users').fetchall()
    conn.close()
    return jsonify({'users': dicts_from_rows(rows)}), 200
