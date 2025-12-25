import React, { createContext, useContext, useState, useEffect } from 'react';
import axios from 'axios';
import * as jwt_decode from 'jwt-decode'; // Updated import statement

const AuthContext = createContext();

export function useAuth() {
  return useContext(AuthContext);
}

export function AuthProvider({ children }) {
  const [currentUser, setCurrentUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Check if token exists and is valid on app load
  useEffect(() => {
    const token = localStorage.getItem('accessToken');
    if (token) {
      try {
        const decoded = jwt_decode.default(token); // Use jwt_decode.default
        // Check if token is expired
        if (decoded.exp * 1000 < Date.now()) {
          // Token expired, try to refresh
          refreshToken();
        } else {
          // Token valid, set user
          setCurrentUser({ username: decoded.sub });
        }
      } catch (e) {
        // Invalid token
        localStorage.removeItem('accessToken');
        localStorage.removeItem('refreshToken');
      }
    }
    setLoading(false);
  }, []);

  // Set up axios interceptor for token refresh
  useEffect(() => {
    const interceptor = axios.interceptors.response.use(
      response => response,
      async error => {
        const originalRequest = error.config;
        if (error.response.status === 401 && !originalRequest._retry) {
          originalRequest._retry = true;
          try {
            await refreshToken();
            originalRequest.headers['Authorization'] = `Bearer ${localStorage.getItem('accessToken')}`;
            return axios(originalRequest);
          } catch (e) {
            // Refresh failed, logout
            logout();
            return Promise.reject(error);
          }
        }
        return Promise.reject(error);
      }
    );

    return () => {
      axios.interceptors.response.eject(interceptor);
    };
  }, []);

  // Configure axios defaults
  axios.defaults.baseURL = process.env.REACT_APP_API_URL || 'http://localhost:5000';
  
  // Update authorization header when user changes
  useEffect(() => {
    const token = localStorage.getItem('accessToken');
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
    } else {
      delete axios.defaults.headers.common['Authorization'];
    }
  }, [currentUser]);

  async function login(username, password) {
    try {
      setError('');
      const response = await axios.post('/api/login', { username, password });
      
      localStorage.setItem('accessToken', response.data.access_token);
      localStorage.setItem('refreshToken', response.data.refresh_token);
      
      setCurrentUser({ username: response.data.username });
      return true;
    } catch (e) {
      setError(e.response?.data?.message || 'Failed to login');
      return false;
    }
  }

  async function refreshToken() {
    try {
      const refreshToken = localStorage.getItem('refreshToken');
      if (!refreshToken) throw new Error('No refresh token');
      
      const response = await axios.post('/api/refresh', {}, {
        headers: { 'Authorization': `Bearer ${refreshToken}` }
      });
      
      localStorage.setItem('accessToken', response.data.access_token);
      
      const decoded = jwt_decode.default(response.data.access_token); // Use jwt_decode.default
      setCurrentUser({ username: decoded.sub });
      
      return true;
    } catch (e) {
      logout();
      return false;
    }
  }

  function logout() {
    localStorage.removeItem('accessToken');
    localStorage.removeItem('refreshToken');
    setCurrentUser(null);
  }

  const value = {
    currentUser,
    login,
    logout,
    error,
    refreshToken
  };

  return (
    <AuthContext.Provider value={value}>
      {!loading && children}
    </AuthContext.Provider>
  );
}