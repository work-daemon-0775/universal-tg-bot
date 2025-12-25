import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { Container } from 'react-bootstrap';
import Login from './components/Login';
import Dashboard from './components/Dashboard';
import { useAuth } from './contexts/AuthContext';
import './App.css';

function App() {
  const { currentUser } = useAuth();

  return (
    <Container fluid className="app-container p-0">
      <Routes>
        <Route path="/login" element={!currentUser ? <Login /> : <Navigate to="/" />} />
        <Route path="/" element={currentUser ? <Dashboard /> : <Navigate to="/login" />} />
      </Routes>
    </Container>
  );
}

export default App;