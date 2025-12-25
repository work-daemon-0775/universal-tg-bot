import React, { useState, useRef, useEffect } from 'react';
import { Card, Button, Spinner, Alert, Badge, ButtonGroup, Modal, Form } from 'react-bootstrap';
import axios from 'axios';
import MessageList from './conversation/MessageList';
import ExportDialog from './conversation/ExportDialog';
import StatusControls from './StatusControls';

export default function ConversationHistory({
  messages,
  loading,
  error,
  selectedUser,
  selectedSession,
  onSessionUpdate
}) {
  const [statusLoading, setStatusLoading] = useState(false);
  const [statusError, setStatusError] = useState('');
  const [showExport, setShowExport] = useState(false);
  const messagesEndRef = useRef(null);

  // Format date for display
  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    const date = new Date(dateString);
    return `${date.toLocaleDateString()} ${date.toLocaleTimeString()}`;
  };

  // Scroll to bottom when messages change
  useEffect(() => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages]);

  // Handle session status update
  const handleStatusChange = async (newStatus) => {
    if (!selectedSession) return;
    
    try {
      setStatusLoading(true);
      setStatusError('');
      
      const response = await axios.put(`/api/sessions/${selectedSession.id}/status`, {
        status: newStatus
      });
      
      if (response.data && onSessionUpdate) {
        onSessionUpdate(response.data);
      }
    } catch (err) {
      console.error('Error updating session status:', err);
      setStatusError('Failed to update session status');
    } finally {
      setStatusLoading(false);
    }
  };

  // Get current status
  const getCurrentStatus = () => {
    if (!selectedSession) return 'unknown';
    return selectedSession.is_completed ? 'completed' : 'active';
  };

  return (
    <Card className="h-100 d-flex flex-column">
      <Card.Header>
        <div className="d-flex justify-content-between align-items-center">
          <h5>Conversation History</h5>
          <div>
            {selectedSession && (
              <ButtonGroup>
                <Button 
                  variant="outline-secondary" 
                  size="sm"
                  onClick={() => setShowExport(true)}
                  disabled={!selectedSession || messages.length === 0}
                >
                  Export
                </Button>
              </ButtonGroup>
            )}
          </div>
        </div>
        
        {selectedSession && (
          <div className="mt-2 d-flex justify-content-between align-items-center">
            <div>
              <div><strong>Session ID:</strong> {selectedSession.id}</div>
              <div><strong>Started:</strong> {formatDate(selectedSession.start_time)}</div>
              {selectedSession.is_completed && (
                <div><strong>Ended:</strong> {formatDate(selectedSession.end_time)}</div>
              )}
              <div><strong>Current Node:</strong> {selectedSession.current_node_id}</div>
            </div>
            <div>
              <StatusControls 
                currentStatus={getCurrentStatus()}
                onStatusChange={handleStatusChange}
                isLoading={statusLoading}
              />
              {statusError && (
                <Alert variant="danger" className="mt-2 p-2 small">
                  {statusError}
                </Alert>
              )}
            </div>
          </div>
        )}
      </Card.Header>
      
      <Card.Body className="p-0 flex-grow-1 overflow-auto" style={{ maxHeight: 'calc(100vh - 250px)' }}>
        {loading ? (
          <div className="text-center my-3">
            <Spinner animation="border" role="status">
              <span className="visually-hidden">Loading...</span>
            </Spinner>
          </div>
        ) : error ? (
          <div className="text-danger p-3">{error}</div>
        ) : !selectedSession ? (
          <div className="text-muted p-3">Select a session to view conversation</div>
        ) : messages.length === 0 ? (
          <div className="text-muted p-3">No messages in this conversation</div>
        ) : (
          <div className="p-3">
            <MessageList messages={messages} />
            <div ref={messagesEndRef} />
          </div>
        )}
      </Card.Body>
      
      {/* Export Dialog */}
      <ExportDialog
        show={showExport}
        onHide={() => setShowExport(false)}
        messages={messages}
        selectedUser={selectedUser}
        selectedSession={selectedSession}
      />
    </Card>
  );
}