import React, { useState, useEffect, useCallback } from 'react';
import { Container, Row, Col, Nav, Navbar, Button, Alert } from 'react-bootstrap';
import { useAuth } from '../contexts/AuthContext';
import UsersList from './UsersList';
import SessionsList from './SessionsList';
import ConversationHistory from './ConversationHistory';
import axios from 'axios';

// Constants
const DEFAULT_PAGE_SIZE = 50;
const DEFAULT_SESSION_PAGE_SIZE = 20;

export default function Dashboard() {
  const { currentUser, logout } = useAuth();
  
  // State for selected entities
  const [selectedUser, setSelectedUser] = useState(null);
  const [selectedSession, setSelectedSession] = useState(null);
  
  // State for data
  const [users, setUsers] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [messages, setMessages] = useState([]);
  
  // State for UI
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [successMessage, setSuccessMessage] = useState('');
  
  // State for search and pagination
  const [searchTerm, setSearchTerm] = useState('');
  const [searchType, setSearchType] = useState('username'); // 'username' or 'id'
  const [usersPagination, setUsersPagination] = useState({
    page: 1,
    perPage: DEFAULT_PAGE_SIZE,
    total: 0,
    pages: 0
  });
  const [sessionsPagination, setSessionsPagination] = useState({
    page: 1,
    perPage: DEFAULT_SESSION_PAGE_SIZE,
    total: 0,
    pages: 0
  });

  // Load users on component mount
  useEffect(() => {
    fetchUsers();
  }, []);

  // Load sessions when a user is selected or sessions pagination changes
  useEffect(() => {
    if (selectedUser) {
      fetchSessions(selectedUser.id, '', 'time', sessionsPagination.page);
    } else {
      setSessions([]);
      setSelectedSession(null);
    }
  }, [selectedUser, sessionsPagination.page]);

  // Load messages when a session is selected
  useEffect(() => {
    if (selectedSession) {
      fetchMessages(selectedSession.id);
    } else {
      setMessages([]);
    }
  }, [selectedSession]);

  // Clear success message after 5 seconds
  useEffect(() => {
    if (successMessage) {
      const timer = setTimeout(() => {
        setSuccessMessage('');
      }, 5000);
      return () => clearTimeout(timer);
    }
  }, [successMessage]);

  // Memoized fetch functions to prevent unnecessary re-renders
  const fetchUsers = useCallback(async (search = '', type = 'username', page = 1) => {
    try {
      setLoading(true);
      setError('');
      const response = await axios.get(
        `/api/users?search=${search}&type=${type}&page=${page}&per_page=${usersPagination.perPage}`
      );
      
      if (response.data.users && Array.isArray(response.data.users)) {
        setUsers(response.data.users);
        setUsersPagination({
          ...usersPagination,
          page: response.data.pagination.page,
          total: response.data.pagination.total,
          pages: response.data.pagination.pages
        });
      } else {
        // Handle case where API response format changed
        setUsers(Array.isArray(response.data) ? response.data : []);
        console.warn('API response format may have changed');
      }
    } catch (error) {
      setError('Failed to fetch users');
      console.error('Error fetching users:', error);
    } finally {
      setLoading(false);
    }
  }, [usersPagination.perPage]);

  const fetchSessions = useCallback(async (userId, search = '', type = 'time', page = 1) => {
    if (!userId) return;
    
    try {
      setLoading(true);
      setError('');
      const response = await axios.get(
        `/api/users/${userId}/sessions?search=${search}&type=${type}&page=${page}&per_page=${sessionsPagination.perPage}`
      );
      
      if (response.data.sessions && Array.isArray(response.data.sessions)) {
        setSessions(response.data.sessions);
        setSessionsPagination({
          ...sessionsPagination,
          page: response.data.pagination.page,
          total: response.data.pagination.total,
          pages: response.data.pagination.pages
        });
      } else {
        // Handle case where API response format changed
        setSessions(Array.isArray(response.data) ? response.data : []);
        console.warn('API response format may have changed');
      }
    } catch (error) {
      setError('Failed to fetch sessions');
      console.error('Error fetching sessions:', error);
    } finally {
      setLoading(false);
    }
  }, [sessionsPagination.perPage]);

  const fetchMessages = useCallback(async (sessionId) => {
    if (!sessionId) return;
    
    try {
      setLoading(true);
      setError('');
      const response = await axios.get(`/api/sessions/${sessionId}/messages`);
      setMessages(Array.isArray(response.data) ? response.data : []);
    } catch (error) {
      setError('Failed to fetch messages');
      console.error('Error fetching messages:', error);
    } finally {
      setLoading(false);
    }
  }, []);

  // Event handlers
  const handleSearch = () => {
    fetchUsers(searchTerm, searchType, 1);
    // Reset to first page when searching
    setUsersPagination({...usersPagination, page: 1});
  };

  const handleSessionSearch = (search, type) => {
    if (selectedUser) {
      fetchSessions(selectedUser.id, search, type, 1);
      // Reset to first page when searching
      setSessionsPagination({...sessionsPagination, page: 1});
    }
  };

  const handleUserSelect = (user) => {
    setSelectedUser(user);
    setSelectedSession(null);
    // Reset sessions pagination when selecting a new user
    setSessionsPagination({...sessionsPagination, page: 1});
  };

  const handleSessionSelect = (session) => {
    setSelectedSession(session);
  };

  const handleSessionUpdate = (updatedSession) => {
    // Update the session in the sessions list
    const updatedSessions = sessions.map(session => 
      session.id === updatedSession.id ? updatedSession : session
    );
    setSessions(updatedSessions);
    setSelectedSession(updatedSession);
    
    // Show success message
    setSuccessMessage(`Session ${updatedSession.id} status updated successfully`);
  };

  const handleUserPageChange = (newPage) => {
    if (newPage !== usersPagination.page) {
      setUsersPagination({...usersPagination, page: newPage});
      fetchUsers(searchTerm, searchType, newPage);
    }
  };

  const handleSessionPageChange = (newPage) => {
    if (newPage !== sessionsPagination.page && selectedUser) {
      setSessionsPagination({...sessionsPagination, page: newPage});
      // fetchSessions will be called by the useEffect
    }
  };

  const handleLogout = () => {
    logout();
  };

  return (
    <Container fluid className="dashboard-container">
      <Navbar bg="dark" variant="dark" expand="lg" className="mb-3">
        <Container>
          <Navbar.Brand>Telegram Bot Admin</Navbar.Brand>
          <Navbar.Toggle />
          <Navbar.Collapse className="justify-content-end">
            <Navbar.Text className="me-3">
              Signed in as: <strong>{currentUser.username}</strong>
            </Navbar.Text>
            <Button variant="outline-light" onClick={handleLogout}>Logout</Button>
          </Navbar.Collapse>
        </Container>
      </Navbar>

      {/* Success message */}
      {successMessage && (
        <Container>
          <Alert variant="success" onClose={() => setSuccessMessage('')} dismissible>
            {successMessage}
          </Alert>
        </Container>
      )}

      {/* Error message */}
      {error && (
        <Container>
          <Alert variant="danger" onClose={() => setError('')} dismissible>
            {error}
          </Alert>
        </Container>
      )}

      <Container fluid>
        <Row>
          {/* Users List - Left Column */}
          <Col md={3} className="border-end">
            <UsersList 
              users={users} 
              loading={loading} 
              error={error}
              onUserSelect={handleUserSelect}
              selectedUser={selectedUser}
              searchTerm={searchTerm}
              setSearchTerm={setSearchTerm}
              searchType={searchType}
              setSearchType={setSearchType}
              onSearch={handleSearch}
              pagination={usersPagination}
              onPageChange={handleUserPageChange}
            />
          </Col>

          {/* Sessions List - Middle Column */}
          <Col md={3} className="border-end">
            <SessionsList 
              sessions={sessions}
              loading={loading}
              error={error}
              onSessionSelect={handleSessionSelect}
              selectedSession={selectedSession}
              onSearch={handleSessionSearch}
              selectedUser={selectedUser}
              pagination={sessionsPagination}
              onPageChange={handleSessionPageChange}
            />
          </Col>

          {/* Conversation History - Right Column */}
          <Col md={6}>
            <ConversationHistory 
              messages={messages}
              loading={loading}
              error={error}
              selectedUser={selectedUser}
              selectedSession={selectedSession}
              onSessionUpdate={handleSessionUpdate}
            />
          </Col>
        </Row>
      </Container>
    </Container>
  );
}