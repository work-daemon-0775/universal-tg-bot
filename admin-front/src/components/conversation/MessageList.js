import React from 'react';
import MessageItem from './MessageItem';

/**
 * Component for displaying a list of messages in a conversation
 */
export default function MessageList({ messages }) {
  // Group messages by date for better visual organization
  const groupMessagesByDate = () => {
    const groups = {};
    
    messages.forEach(message => {
      if (!message.timestamp) return;
      
      const date = new Date(message.timestamp);
      const dateKey = date.toDateString(); // Group by day
      
      if (!groups[dateKey]) {
        groups[dateKey] = {
          date: date,
          messages: []
        };
      }
      
      groups[dateKey].messages.push(message);
    });
    
    // Convert to array and sort by date
    return Object.values(groups).sort((a, b) => a.date - b.date);
  };
  
  const messageGroups = groupMessagesByDate();
  
  return (
    <div className="message-list">
      {messageGroups.map((group, groupIndex) => (
        <div key={`group-${groupIndex}`} className="message-group">
          <div className="message-date-divider">
            <span>{group.date.toLocaleDateString()}</span>
          </div>
          
          {group.messages.map((message, index) => (
            <MessageItem key={`message-${message.id || index}`} message={message} />
          ))}
        </div>
      ))}
    </div>
  );
}