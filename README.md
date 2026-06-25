# ProjectHub — Real-time Project Collaboration & Task Management Platform

A production-grade full-stack application built with **Python (Flask)** and **React** that demonstrates mastery of modern web development, real-time systems, authentication, database design, and premium UI/UX.

## 🚀 Live Demo Credentials

```
Email: alex@devflow.com
Password: password123
```

## ✨ Features

- **JWT Authentication** — Secure login/register with bcrypt password hashing
- **Project Management** — Create, edit, delete projects with team member assignment
- **Kanban Board** — Drag-and-drop task cards across To Do → In Progress → Review → Done
- **Real-time Collaboration** — Live updates via Socket.IO when team members move/edit tasks
- **Analytics Dashboard** — Chart.js visualizations (doughnut, bar, line charts)
- **Activity Feed** — Chronological log of all project activities
- **Task Comments** — Threaded discussions on individual tasks
- **Online Presence** — See who's currently online in the sidebar
- **Premium UI** — Glassmorphism, dark mode, smooth animations, responsive design

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | React 18, Vite, React Router, Chart.js, Axios |
| **Backend** | Python, Flask, Flask-SocketIO, Flask-JWT-Extended |
| **Database** | SQLite (via Python sqlite3) |
| **Real-time** | Socket.IO (Flask-SocketIO + socket.io-client) |
| **Auth** | JWT + bcrypt |
| **Styling** | Vanilla CSS (custom design system) |

## 📁 Project Structure

```
├── client/                    # React + Vite Frontend
│   ├── src/
│   │   ├── components/
│   │   │   ├── Auth/          # Login & Register pages
│   │   │   ├── Board/         # Kanban board with drag-and-drop
│   │   │   ├── Dashboard/     # Analytics with Chart.js
│   │   │   ├── Layout/        # Sidebar, AppLayout
│   │   │   ├── Projects/      # Project cards & CRUD
│   │   │   └── Activity/      # Activity timeline feed
│   │   ├── context/           # Auth, Socket contexts
│   │   ├── services/          # API service layer (Axios)
│   │   └── App.jsx            # Root with routing
│   └── package.json
│
├── server/                    # Python Flask Backend
│   ├── config/
│   │   └── database.py        # SQLite schema + seed data
│   ├── routes/
│   │   ├── auth.py            # /api/auth/* endpoints
│   │   ├── projects.py        # /api/projects/* CRUD
│   │   ├── tasks.py           # /api/tasks/* CRUD + comments
│   │   └── analytics.py       # /api/analytics/* charts
│   ├── realtime/
│   │   └── handler.py         # Socket.IO event handlers
│   ├── app.py                 # Flask app entry point
│   └── requirements.txt
│
└── README.md
```

## 🗄️ Database Schema

- **users** — id, name, email, password (hashed), avatar
- **projects** — id, name, description, status, priority, owner_id, deadline
- **project_members** — project_id, user_id, role (junction table)
- **tasks** — id, title, description, status, priority, project_id, assignee_id, due_date, position
- **comments** — id, content, task_id, user_id
- **activities** — id, action, entity_type, entity_id, user_id, project_id, details (JSON)

## 🔌 API Endpoints

### Authentication
- `POST /api/auth/register` — Create account
- `POST /api/auth/login` — Login & get JWT
- `GET /api/auth/me` — Current user profile
- `GET /api/auth/users` — List all users

### Projects
- `GET /api/projects/` — List user's projects
- `GET /api/projects/:id` — Project details + members + stats
- `POST /api/projects/` — Create project
- `PUT /api/projects/:id` — Update project
- `DELETE /api/projects/:id` — Delete project
- `POST /api/projects/:id/members` — Add team member

### Tasks
- `GET /api/tasks/?project_id=X` — List tasks (with filters)
- `GET /api/tasks/:id` — Task details + comments
- `POST /api/tasks/` — Create task
- `PUT /api/tasks/:id` — Update/move task
- `DELETE /api/tasks/:id` — Delete task
- `POST /api/tasks/:id/comments` — Add comment

### Analytics
- `GET /api/analytics/overview` — Key metrics
- `GET /api/analytics/charts` — Chart data
- `GET /api/analytics/activities` — Activity feed

## ⚡ Getting Started

### Prerequisites
- Python 3.10+
- Node.js 18+

### Backend Setup
```bash
cd server
pip install -r requirements.txt
python app.py
```
Server runs on http://localhost:5000

### Frontend Setup
```bash
cd client
npm install
npm run dev
```
Frontend runs on http://localhost:5173

## 📸 Screenshots

### Login Page
Premium glassmorphism login with animated background orbs

### Dashboard
Metric cards + doughnut chart + bar chart + line chart

### Projects
Card grid with progress bars, priority badges, member counts

### Kanban Board
Drag-and-drop task management with 4 columns

### Activity Feed
Real-time activity timeline with action icons
