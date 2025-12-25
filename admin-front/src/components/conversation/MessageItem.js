import React from 'react';
import { Badge } from 'react-bootstrap';

/**
 * Component for displaying a single message in the conversation
 */
export default function MessageItem({ message }) {
  // Determine message direction for styling
  const isIncoming = message.direction === 'incoming';
  
  // Format timestamp
  const formatTime = (timestamp) => {
    if (!timestamp) return '';
    const date = new Date(timestamp);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };
  
  // Get appropriate badge color based on message type
  const getBadgeVariant = (type) => {
    switch (type) {
      case 'text':
        return 'primary';
      case 'photo':
        return 'info';
      case 'document':
        return 'secondary';
      case 'callback':
        return 'warning';
      case 'answer':
        return 'success';
      default:
        return 'light';
    }
  };
  
  // Format content based on message type
  const renderContent = () => {
    switch (message.message_type) {
      case 'photo':
        return <div><em>📷 [Photo]</em><br/>{message.content}</div>;
      case 'document':
        return <div><em>📄 [Document]</em><br/>{message.content}</div>;
      case 'voice':
        return <div><em>🎤 [Voice message]</em><br/>{message.content}</div>;
      case 'video':
        return <div><em>🎬 [Video]</em><br/>{message.content}</div>;
      case 'sticker':
        return <div><em>😊 [Sticker]</em><br/>{message.content}</div>;
      case 'location':
        return <div><em>📍 [Location]</em><br/>{message.content}</div>;
      case 'callback':
        return <div><em>🔘 [Button click]</em><br/>{message.content}</div>;
      default:
        return message.content;
    }
  };
  
  return (
    <div className={`message-item ${isIncoming ? 'message-incoming' : 'message-outgoing'}`}>
      <div className={`message-bubble ${isIncoming ? 'bubble-incoming' : 'bubble-outgoing'}`}>
        <div className="message-header">
          <Badge bg={isIncoming ? 'secondary' : 'primary'} className="me-2">
            {isIncoming ? 'USER' : 'BOT'}
          </Badge>
          <Badge bg={getBadgeVariant(message.message_type)} className="me-2">
            {message.message_type}
          </Badge>
          {message.node_id && (
            <Badge bg="info" className="me-2">
              Node: {message.node_id}
            </Badge>
          )}
          <span className="message-time">{formatTime(message.timestamp)}</span>
        </div>
        <div className="message-content">
          {renderContent()}
        </div>
      </div>
      <style jsx>{`
        .message-item {
          margin-bottom: 12px;
          display: flex;
          flex-direction: column;
        }
        .message-incoming {
          align-items: flex-start;
        }
        .message-outgoing {
          align-items: flex-end;
        }
        .message-bubble {
          max-width: 80%;
          padding: 8px 12px;
          border-radius: 8px;
          box-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
        }
        .bubble-incoming {
          background-color: #f1f0f0;
        }
        .bubble-outgoing {
          background-color: #e3f2fd;
        }
        .message-header {
          font-size: 0.8rem;
          margin-bottom: 4px;
          display: flex;
          align-items: center;
          flex-wrap: wrap;
        }
        .message-time {
          color: #666;
          font-size: 0.75rem;
        }
        .message-content {
          word-break: break-word;
        }
      `}</style>
    </div>
  );
}