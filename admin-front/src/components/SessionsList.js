import React, { useState } from 'react';
import { Card, Form, Button, ListGroup, Spinner, Badge, Pagination } from 'react-bootstrap';

export default function SessionsList({
  sessions,
  loading,
  error,
  onSessionSelect,
  selectedSession,
  onSearch,
  selectedUser,
  pagination,
  onPageChange
}) {
  const [searchTerm, setSearchTerm] = useState('');
  const [searchType, setSearchType] = useState('time'); // 'time' or 'id'

  // Format date for display
  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    const date = new Date(dateString);
    return `${date.toLocaleDateString()} ${date.toLocaleTimeString()}`;
  };

  // Get status info for display
  const getStatusInfo = (isCompleted) => {
    return isCompleted 
      ? { text: 'Completed', variant: 'success' }
      : { text: 'Active', variant: 'primary' };
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    onSearch(searchTerm, searchType);
  };

  // Generate pagination items
  const renderPaginationItems = () => {
    const items = [];
    const { page, pages } = pagination || { page: 1, pages: 1 };
    
    // Always show first page
    items.push(
      <Pagination.Item 
        key={1} 
        active={page === 1}
        onClick={() => onPageChange(1)}
      >
        1
      </Pagination.Item>
    );

    // If many pages, add ellipsis after first page
    if (page > 3) {
      items.push(<Pagination.Ellipsis key="ellipsis1" disabled />);
    }

    // Show pages around current page
    for (let i = Math.max(2, page - 1); i <= Math.min(pages - 1, page + 1); i++) {
      items.push(
        <Pagination.Item 
          key={i} 
          active={page === i}
          onClick={() => onPageChange(i)}
        >
          {i}
        </Pagination.Item>
      );
    }

    // If many pages, add ellipsis before last page
    if (page < pages - 2) {
      items.push(<Pagination.Ellipsis key="ellipsis2" disabled />);
    }

    // Always show last page if more than one page
    if (pages > 1) {
      items.push(
        <Pagination.Item 
          key={pages} 
          active={page === pages}
          onClick={() => onPageChange(pages)}
        >
          {pages}
        </Pagination.Item>
      );
    }

    return items;
  };

  return (
    <Card className="h-100">
      <Card.Header>
        <h5>Sessions {selectedUser ? `for ${selectedUser.username || selectedUser.telegram_user_id}` : ''}</h5>
        {selectedUser && (
          <Form onSubmit={handleSubmit}>
            <Form.Group className="mb-2">
              <Form.Control
                type="text"
                placeholder="Search sessions..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                disabled={!selectedUser}
              />
            </Form.Group>
            <div className="d-flex justify-content-between">
              <Form.Group className="mb-2">
                <Form.Select
                  value={searchType}
                  onChange={(e) => setSearchType(e.target.value)}
                  disabled={!selectedUser}
                >
                  <option value="time">By Date</option>
                  <option value="id">By ID</option>
                </Form.Select>
              </Form.Group>
              <Button 
                variant="primary" 
                type="submit" 
                className="mb-2"
                disabled={!selectedUser}
              >
                Search
              </Button>
            </div>
          </Form>
        )}
      </Card.Header>
      <Card.Body className="p-0 overflow-auto" style={{ maxHeight: 'calc(100vh - 250px)' }}>
        {loading ? (
          <div className="text-center my-3">
            <Spinner animation="border" role="status">
              <span className="visually-hidden">Loading...</span>
            </Spinner>
          </div>
        ) : error ? (
          <div className="text-danger p-3">{error}</div>
        ) : !selectedUser ? (
          <div className="text-muted p-3">Select a user to view sessions</div>
        ) : sessions.length === 0 ? (
          <div className="text-muted p-3">No sessions found</div>
        ) : (
          <ListGroup variant="flush">
            {sessions.map(session => {
              const statusInfo = getStatusInfo(session.is_completed);
              return (
                <ListGroup.Item
                  key={session.id}
                  action
                  active={selectedSession && selectedSession.id === session.id}
                  onClick={() => onSessionSelect(session)}
                  className="d-flex justify-content-between align-items-start"
                >
                  <div className="w-100">
                    <div className="d-flex justify-content-between">
                      <div className="fw-bold">Session #{session.id}</div>
                      <Badge bg={statusInfo.variant} pill>
                        {statusInfo.text}
                      </Badge>
                    </div>
                    <div className="text-muted small mt-1">
                      <div>Started: {formatDate(session.start_time)}</div>
                      <div>
                        {session.is_completed 
                          ? `Ended: ${formatDate(session.end_time)}`
                          : 'In progress'}
                      </div>
                      <div className="text-truncate">
                        <small>Node: {session.current_node_id}</small>
                      </div>
                    </div>
                  </div>
                </ListGroup.Item>
              );
            })}
          </ListGroup>
        )}
      </Card.Body>
      {selectedUser && pagination && pagination.pages > 1 && (
        <Card.Footer>
          <Pagination size="sm" className="mb-0 justify-content-center">
            <Pagination.Prev 
              disabled={pagination.page === 1}
              onClick={() => onPageChange(pagination.page - 1)}
            />
            {renderPaginationItems()}
            <Pagination.Next 
              disabled={pagination.page === pagination.pages}
              onClick={() => onPageChange(pagination.page + 1)}
            />
          </Pagination>
          <div className="text-center text-muted small mt-1">
            Showing page {pagination.page} of {pagination.pages}
          </div>
        </Card.Footer>
      )}
    </Card>
  );
}