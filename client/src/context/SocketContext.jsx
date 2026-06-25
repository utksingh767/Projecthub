import { createContext, useContext, useEffect, useRef, useState } from 'react';
import { io } from 'socket.io-client';
import { useAuth } from './AuthContext';

const SocketContext = createContext(null);

export function SocketProvider({ children }) {
  const { user } = useAuth();
  const socketRef = useRef(null);
  const [onlineUsers, setOnlineUsers] = useState([]);

  useEffect(() => {
    if (!user) return;
    const socket = io('http://localhost:5000', { transports: ['polling'] });
    socketRef.current = socket;

    socket.on('connect', () => {
      socket.emit('user:join', { userId: user.id, userName: user.name });
    });
    socket.on('users:online', (users) => setOnlineUsers(users));

    return () => { socket.disconnect(); socketRef.current = null; };
  }, [user]);

  const joinProject = (projectId) => socketRef.current?.emit('project:join', projectId);
  const leaveProject = (projectId) => socketRef.current?.emit('project:leave', projectId);
  const emitTaskMoved = (data) => socketRef.current?.emit('task:moved', data);
  const emitTaskCreated = (data) => socketRef.current?.emit('task:created', data);
  const emitTaskDeleted = (data) => socketRef.current?.emit('task:deleted', data);

  return (
    <SocketContext.Provider value={{
      socket: socketRef.current, onlineUsers, joinProject, leaveProject,
      emitTaskMoved, emitTaskCreated, emitTaskDeleted
    }}>
      {children}
    </SocketContext.Provider>
  );
}

export const useSocket = () => useContext(SocketContext);
