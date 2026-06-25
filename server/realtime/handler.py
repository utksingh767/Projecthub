from flask_socketio import join_room, leave_room, emit

# Track online users: { sid: { userId, userName } }
online_users = {}


def setup_socket_handlers(socketio):
    """Register all Socket.IO event handlers."""

    @socketio.on('connect')
    def handle_connect():
        from flask import request
        print(f"🔌 Socket connected: {request.sid}")

    @socketio.on('disconnect')
    def handle_disconnect():
        from flask import request
        sid = request.sid
        if sid in online_users:
            del online_users[sid]
        emit('users:online', list(online_users.values()), broadcast=True)
        print(f"🔌 Socket disconnected: {sid}")

    @socketio.on('user:join')
    def handle_user_join(data):
        from flask import request
        online_users[request.sid] = data
        emit('users:online', list(online_users.values()), broadcast=True)

    @socketio.on('project:join')
    def handle_project_join(project_id):
        join_room(f"project:{project_id}")

    @socketio.on('project:leave')
    def handle_project_leave(project_id):
        leave_room(f"project:{project_id}")

    @socketio.on('task:moved')
    def handle_task_moved(data):
        emit('task:updated', data, room=f"project:{data['projectId']}", include_self=False)

    @socketio.on('task:created')
    def handle_task_created(data):
        emit('task:new', data, room=f"project:{data['projectId']}", include_self=False)

    @socketio.on('task:deleted')
    def handle_task_deleted(data):
        emit('task:removed', data, room=f"project:{data['projectId']}", include_self=False)

    @socketio.on('comment:added')
    def handle_comment_added(data):
        emit('comment:new', data, room=f"project:{data['projectId']}", include_self=False)

    @socketio.on('project:updated')
    def handle_project_updated(data):
        emit('project:changed', data, room=f"project:{data['projectId']}", include_self=False)

    @socketio.on('activity:new')
    def handle_activity_new(data):
        emit('activity:created', data, room=f"project:{data['projectId']}", include_self=False)
