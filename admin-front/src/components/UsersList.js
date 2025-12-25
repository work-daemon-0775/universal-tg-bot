import React from 'react';
import { Card, Form, Button, ListGroup, Spinner, Pagination } from 'react-bootstrap';

export default function UsersList({ 
  users, 
  loading, 
  error, 
  onUserSelect, 
  selectedUser,
  searchTerm,
  setSearchTerm,
  searchType,
  setSearchType,
  onSearch,
  pagination,
  onPageChange
}) {
  const handleSubmit = (e) => {
    e.preventDefault();
    onSearch();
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
        <h5>Users</h5>
        <Form onSubmit={handleSubmit}>
          <Form.Group className="mb-2">
            <Form.Control
              type="text"
              placeholder="Search users..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </Form.Group>
          <div className="d-flex justify-content-between">
            <Form.Group className="mb-2">
              <Form.Select
                value={searchType}
                onChange={(e) => setSearchType(e.target.value)}
              >
                <option value="username">By Username</option>
                <option value="id">By ID</option>
              </Form.Select>
            </Form.Group>
            <Button variant="primary" type="submit" className="mb-2">
              Search
            </Button>
          </div>
        </Form>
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
        ) : users.length === 0 ? (
          <div className="text-muted p-3">No users found</div>
        ) : (
          <ListGroup variant="flush">
            {users.map(user => (
              <ListGroup.Item
                key={user.id}
                action
                active={selectedUser && selectedUser.id === user.id}
                onClick={() => onUserSelect(user)}
                className="d-flex justify-content-between align-items-center"
              >
                <div>
                  <div className="fw-bold">
                    {user.username || `User ${user.telegram_user_id}`}
                  </div>
                  <div className="text-muted small">
                    ID: {user.telegram_user_id}
                  </div>
                  <div className="text-muted small">
                    {user.first_name} {user.last_name}
                  </div>
                </div>
                <div className="text-end small text-muted">
                  Last active:<br />
                  {new Date(user.last_interaction_at).toLocaleDateString()}
                </div>
              </ListGroup.Item>
            ))}
          </ListGroup>
        )}
      </Card.Body>
      {pagination && pagination.pages > 1 && (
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