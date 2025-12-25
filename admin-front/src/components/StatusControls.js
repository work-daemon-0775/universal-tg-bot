import React from 'react';
import { Button, ButtonGroup, Spinner } from 'react-bootstrap';

/**
 * Component for controlling session status
 * 
 * @param {Object} props - Component props
 * @param {string} props.currentStatus - Current status ('active', 'completed', or 'unknown')
 * @param {Function} props.onStatusChange - Function to call when status changes
 * @param {boolean} props.isLoading - Whether a status change is in progress
 */
export default function StatusControls({ currentStatus = 'unknown', onStatusChange, isLoading = false }) {
  return (
    <div className="status-controls">
      <div className="mb-1 text-center">
        <small className="text-muted">Session Status</small>
      </div>
      <ButtonGroup>
        <Button
          variant={currentStatus === 'active' ? 'primary' : 'outline-primary'}
          size="sm"
          onClick={() => onStatusChange('active')}
          disabled={isLoading || currentStatus === 'active'}
        >
          {isLoading && currentStatus !== 'active' ? (
            <Spinner animation="border" size="sm" className="me-1" />
          ) : null}
          Active
        </Button>
        <Button
          variant={currentStatus === 'completed' ? 'success' : 'outline-success'}
          size="sm"
          onClick={() => onStatusChange('completed')}
          disabled={isLoading || currentStatus === 'completed'}
        >
          {isLoading && currentStatus !== 'completed' ? (
            <Spinner animation="border" size="sm" className="me-1" />
          ) : null}
          Completed
        </Button>
      </ButtonGroup>
    </div>
  );
}