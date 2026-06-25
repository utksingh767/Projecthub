import sqlite3
import os
from flask_bcrypt import generate_password_hash
import json

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'devflow.db')


def get_db():
    """Get a database connection with row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def dict_from_row(row):
    """Convert a sqlite3.Row to a dict."""
    if row is None:
        return None
    return dict(row)


def dicts_from_rows(rows):
    """Convert a list of sqlite3.Row to list of dicts."""
    return [dict(row) for row in rows]


def init_db():
    """Create all tables and seed demo data."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            avatar TEXT DEFAULT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'active' CHECK(status IN ('active', 'completed', 'archived')),
            priority TEXT DEFAULT 'medium' CHECK(priority IN ('low', 'medium', 'high', 'critical')),
            owner_id INTEGER NOT NULL,
            deadline DATETIME,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS project_members (
            project_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            role TEXT DEFAULT 'member' CHECK(role IN ('owner', 'member')),
            PRIMARY KEY (project_id, user_id),
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'todo' CHECK(status IN ('todo', 'in_progress', 'review', 'done')),
            priority TEXT DEFAULT 'medium' CHECK(priority IN ('low', 'medium', 'high', 'critical')),
            project_id INTEGER NOT NULL,
            assignee_id INTEGER,
            due_date DATETIME,
            position INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
            FOREIGN KEY (assignee_id) REFERENCES users(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            task_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            entity_type TEXT NOT NULL CHECK(entity_type IN ('project', 'task', 'comment')),
            entity_id INTEGER,
            user_id INTEGER NOT NULL,
            project_id INTEGER NOT NULL,
            details TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_tasks_project ON tasks(project_id);
        CREATE INDEX IF NOT EXISTS idx_tasks_assignee ON tasks(assignee_id);
        CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
        CREATE INDEX IF NOT EXISTS idx_activities_project ON activities(project_id);
        CREATE INDEX IF NOT EXISTS idx_comments_task ON comments(task_id);
    """)

    # Check if we need seed data
    count = cursor.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    if count == 0:
        _seed_demo_data(cursor)

    conn.commit()
    conn.close()
    print("✅ Database initialized successfully")


def _seed_demo_data(cursor):
    """Insert demo users, projects, tasks, comments, and activities."""
    pw = generate_password_hash('password123').decode('utf-8')

    users = [
        ('Alex Johnson', 'alex@devflow.com', pw, 'AJ'),
        ('Sarah Chen', 'sarah@devflow.com', pw, 'SC'),
        ('Mike Rivera', 'mike@devflow.com', pw, 'MR'),
    ]
    user_ids = []
    for u in users:
        cursor.execute('INSERT INTO users (name, email, password, avatar) VALUES (?,?,?,?)', u)
        user_ids.append(cursor.lastrowid)

    projects = [
        ('E-Commerce Platform', 'Building a modern e-commerce platform with React and Python. Features include product catalog, shopping cart, payment integration, and order management.', 'active', 'high', user_ids[0], '2026-08-15'),
        ('Mobile Banking App', 'Redesigning the mobile banking experience with focus on security, UX, and real-time transaction updates.', 'active', 'critical', user_ids[1], '2026-07-30'),
        ('AI Chatbot Integration', 'Integrating an AI-powered chatbot for customer support with NLP capabilities.', 'active', 'medium', user_ids[0], '2026-09-01'),
    ]
    proj_ids = []
    for p in projects:
        cursor.execute('INSERT INTO projects (name, description, status, priority, owner_id, deadline) VALUES (?,?,?,?,?,?)', p)
        proj_ids.append(cursor.lastrowid)

    # Project members
    members = [
        (proj_ids[0], user_ids[0], 'owner'), (proj_ids[0], user_ids[1], 'member'), (proj_ids[0], user_ids[2], 'member'),
        (proj_ids[1], user_ids[1], 'owner'), (proj_ids[1], user_ids[0], 'member'),
        (proj_ids[2], user_ids[0], 'owner'), (proj_ids[2], user_ids[2], 'member'),
    ]
    for m in members:
        cursor.execute('INSERT INTO project_members (project_id, user_id, role) VALUES (?,?,?)', m)

    # Tasks
    tasks = [
        ('Design product listing page', 'Create responsive product grid with filtering and sorting', 'done', 'high', proj_ids[0], user_ids[1], '2026-07-01', 0),
        ('Implement shopping cart', 'Add to cart, update quantity, remove items functionality', 'review', 'high', proj_ids[0], user_ids[0], '2026-07-10', 0),
        ('Payment gateway integration', 'Integrate Stripe for secure payment processing', 'in_progress', 'critical', proj_ids[0], user_ids[0], '2026-07-20', 0),
        ('User authentication flow', 'Login, register, forgot password, email verification', 'done', 'high', proj_ids[0], user_ids[2], '2026-06-25', 1),
        ('Order tracking system', 'Real-time order status updates and notifications', 'todo', 'medium', proj_ids[0], user_ids[2], '2026-08-01', 0),
        ('Admin dashboard', 'Product management, order management, analytics for admins', 'todo', 'medium', proj_ids[0], user_ids[1], '2026-08-10', 1),
        ('Biometric authentication', 'Fingerprint and Face ID integration for secure login', 'in_progress', 'critical', proj_ids[1], user_ids[1], '2026-07-05', 0),
        ('Transaction history UI', 'Searchable, filterable transaction list with charts', 'review', 'high', proj_ids[1], user_ids[0], '2026-07-08', 0),
        ('Fund transfer module', 'Internal and external fund transfers with validation', 'todo', 'high', proj_ids[1], user_ids[1], '2026-07-15', 0),
        ('Push notifications', 'Real-time alerts for transactions and account activity', 'todo', 'medium', proj_ids[1], user_ids[0], '2026-07-20', 1),
        ('NLP model training', 'Train custom NLP model on customer support data', 'in_progress', 'high', proj_ids[2], user_ids[0], '2026-07-25', 0),
        ('Chat widget UI', 'Floating chat widget with smooth animations', 'todo', 'medium', proj_ids[2], user_ids[2], '2026-08-05', 0),
        ('Conversation history storage', 'Store and retrieve past conversations for context', 'todo', 'medium', proj_ids[2], user_ids[2], '2026-08-15', 1),
    ]
    for t in tasks:
        cursor.execute('INSERT INTO tasks (title, description, status, priority, project_id, assignee_id, due_date, position) VALUES (?,?,?,?,?,?,?,?)', t)

    # Activities
    activities = [
        ('created', 'project', proj_ids[0], user_ids[0], proj_ids[0], json.dumps({'name': 'E-Commerce Platform'})),
        ('created', 'task', 1, user_ids[0], proj_ids[0], json.dumps({'title': 'Design product listing page'})),
        ('moved', 'task', 1, user_ids[1], proj_ids[0], json.dumps({'from': 'todo', 'to': 'done', 'title': 'Design product listing page'})),
        ('created', 'project', proj_ids[1], user_ids[1], proj_ids[1], json.dumps({'name': 'Mobile Banking App'})),
        ('assigned', 'task', 3, user_ids[0], proj_ids[0], json.dumps({'title': 'Payment gateway integration', 'assignee': 'Alex Johnson'})),
        ('commented', 'task', 2, user_ids[2], proj_ids[0], json.dumps({'title': 'Implement shopping cart', 'comment': 'Cart logic looks good'})),
    ]
    for a in activities:
        cursor.execute('INSERT INTO activities (action, entity_type, entity_id, user_id, project_id, details) VALUES (?,?,?,?,?,?)', a)

    # Comments
    comments = [
        ('The product grid looks great! Can we add lazy loading for images?', 1, user_ids[0]),
        ('Already implemented, check the latest commit.', 1, user_ids[1]),
        ('Cart logic is working well. Need to handle edge case for out-of-stock items.', 2, user_ids[2]),
        ('Good catch, I will add inventory validation before adding to cart.', 2, user_ids[0]),
    ]
    for c in comments:
        cursor.execute('INSERT INTO comments (content, task_id, user_id) VALUES (?,?,?)', c)

    print("🌱 Demo data seeded successfully")
