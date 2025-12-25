import React, { useState, useEffect } from 'react';
import { Modal, Button, Form, Spinner } from 'react-bootstrap';
import { jsPDF } from 'jspdf';
import 'jspdf-autotable';
import '@fontsource/roboto/400.css'; // Импортируем шрифт Roboto с весом 400
import '@fontsource/roboto/700.css'; // Для жирного текста

/**
 * Dialog for exporting conversation data
 */
export default function ExportDialog({ 
  show, 
  onHide, 
  messages, 
  selectedUser, 
  selectedSession 
}) {
  const [format, setFormat] = useState('pdf'); // PDF по умолчанию
  const [includeMetadata, setIncludeMetadata] = useState(true);
  const [exporting, setExporting] = useState(false);
  
  // Format date for display and filenames
  const formatDate = (dateString) => {
    if (!dateString) return 'unknown-date';
    const date = new Date(dateString);
    return date.toISOString().split('T')[0];
  };
  
  // Generate filename for export
  const getFilename = () => {
    if (!selectedUser || !selectedSession) return 'conversation-export';
    
    const userId = selectedUser.telegram_user_id || 'unknown';
    const username = selectedUser.username || 'user';
    const sessionId = selectedSession.id;
    const date = formatDate(selectedSession.start_time);
    
    return `${username}-${userId}-session-${sessionId}-${date}`;
  };
  
  // Generate export content
  const generateExport = () => {
    if (!messages || messages.length === 0) return '';
    
    let content = '';
    
    // Add metadata header if requested
    if (includeMetadata) {
      content += `CONVERSATION EXPORT\n`;
      content += `===================\n\n`;
      
      if (selectedUser) {
        content += `USER INFORMATION:\n`;
        content += `- ID: ${selectedUser.telegram_user_id || 'Unknown'}\n`;
        content += `- Username: ${selectedUser.username || 'N/A'}\n`;
        content += `- Name: ${selectedUser.first_name || ''} ${selectedUser.last_name || ''}\n\n`;
      }
      
      if (selectedSession) {
        content += `SESSION INFORMATION:\n`;
        content += `- Session ID: ${selectedSession.id}\n`;
        content += `- Started: ${selectedSession.start_time || 'Unknown'}\n`;
        content += `- Status: ${selectedSession.is_completed ? 'Completed' : 'Active'}\n`;
        if (selectedSession.is_completed && selectedSession.end_time) {
          content += `- Ended: ${selectedSession.end_time}\n`;
        }
        content += `- Current node: ${selectedSession.current_node_id || 'Unknown'}\n\n`;
      }
      
      content += `MESSAGES:\n`;
      content += `===================\n\n`;
    }
    
    // Add messages
    messages.forEach((message, index) => {
      const timestamp = message.timestamp ? new Date(message.timestamp).toLocaleString() : 'Unknown time';
      const direction = message.direction === 'incoming' ? 'USER' : 'BOT';
      
      if (format === 'text') {
        content += `[${timestamp}] ${direction}: ${message.content}\n`;
        
        // Add extra metadata if requested
        if (includeMetadata && message.node_id) {
          content += `    (Node: ${message.node_id}, Type: ${message.message_type})\n`;
        }
        
        content += '\n';
      } else if (format === 'json') {
        // For JSON format, we'll build the structure later
        // This is just a placeholder
      }
    });
    
    // For JSON format, convert the entire structure
    if (format === 'json') {
      const jsonData = {
        metadata: includeMetadata ? {
          user: selectedUser ? {
            id: selectedUser.telegram_user_id,
            username: selectedUser.username,
            firstName: selectedUser.first_name,
            lastName: selectedUser.last_name
          } : null,
          session: selectedSession ? {
            id: selectedSession.id,
            startTime: selectedSession.start_time,
            endTime: selectedSession.end_time,
            isCompleted: selectedSession.is_completed,
            currentNodeId: selectedSession.current_node_id
          } : null
        } : null,
        messages: messages.map(msg => ({
          timestamp: msg.timestamp,
          direction: msg.direction,
          type: msg.message_type,
          content: msg.content,
          nodeId: includeMetadata ? msg.node_id : undefined
        }))
      };
      
      content = JSON.stringify(jsonData, null, 2);
    }
    
    return content;
  };

  // Generate PDF content
  const generatePDF = () => {
    try {
      // Создаем новый PDF документ
      const doc = new jsPDF({
        orientation: 'portrait',
        unit: 'mm',
        format: 'a4',
        putOnlyUsedFonts: true,
        compress: true
      });
      
      // Используем стандартный шрифт для PDF
      // jsPDF по умолчанию использует Helvetica, который поддерживает базовые латинские символы
      
      // Add title
      doc.addFont('/fonts/Roboto.ttf', 'DejaVuSans', 'normal');
      doc.setFont('DejaVuSans')
      doc.setFontSize(16);
      doc.text('Conversation Export', 20, 20);
      doc.setFontSize(12);
      
      let yPosition = 30;
      
      // Add metadata if requested
      if (includeMetadata) {
        // User information
        if (selectedUser) {
          doc.setFontSize(14);
          doc.text('User Information', 20, yPosition);
          yPosition += 8;
          doc.setFontSize(12);
          
          doc.text(`ID: ${selectedUser.telegram_user_id || 'Unknown'}`, 20, yPosition);
          yPosition += 6;
          
          doc.text(`Username: ${selectedUser.username || 'N/A'}`, 20, yPosition);
          yPosition += 6;
          
          const userName = `${selectedUser.first_name || ''} ${selectedUser.last_name || ''}`.trim();
          doc.text(`Name: ${userName || 'N/A'}`, 20, yPosition);
          yPosition += 10;
        }
        
        // Session information
        if (selectedSession) {
          doc.setFontSize(14);
          doc.text('Session Information', 20, yPosition);
          yPosition += 8;
          doc.setFontSize(12);
          
          doc.text(`Session ID: ${selectedSession.id}`, 20, yPosition);
          yPosition += 6;
          
          const startDate = selectedSession.start_time 
            ? new Date(selectedSession.start_time).toLocaleString() 
            : 'Unknown';
          doc.text(`Started: ${startDate}`, 20, yPosition);
          yPosition += 6;
          
          doc.text(`Status: ${selectedSession.is_completed ? 'Completed' : 'Active'}`, 20, yPosition);
          yPosition += 6;
          
          if (selectedSession.is_completed && selectedSession.end_time) {
            const endDate = new Date(selectedSession.end_time).toLocaleString();
            doc.text(`Ended: ${endDate}`, 20, yPosition);
            yPosition += 6;
          }
          
          doc.text(`Current node: ${selectedSession.current_node_id || 'Unknown'}`, 20, yPosition);
          yPosition += 10;
        }
      }
      
      // Add messages table
      doc.setFontSize(14);
      doc.text('Messages', 20, yPosition);
      yPosition += 8;
      
      // Prepare table data
      const tableData = messages.map(message => {
        const timestamp = message.timestamp 
          ? new Date(message.timestamp).toLocaleString() 
          : 'Unknown time';
        const direction = message.direction === 'incoming' ? 'USER' : 'BOT';
        
        const row = [
          timestamp,
          direction,
          message.content  // Используем оригинальный контент
        ];
        
        // Add extra columns if metadata is included
        if (includeMetadata) {
          row.push(message.message_type || 'N/A');
          row.push(message.node_id || 'N/A');
        }
        
        return row;
      });
      
      // Define table columns
      let columns = ['Timestamp', 'Direction', 'Content'];
      if (includeMetadata) {
        columns.push('Type');
        columns.push('Node ID');
      }
      
      // Create the table
      doc.autoTable({
        startY: yPosition,
        head: [columns],
        body: tableData,
        theme: 'striped',
        headStyles: { 
          fillColor: [66, 139, 202],
          fontStyle: 'bold'
        },
        margin: { top: 10 },
        styles: { 
          overflow: 'linebreak',
          fontSize: 9,
          font: 'DejaVuSans'
        },
        columnStyles: {
          0: { cellWidth: 40 },
          1: { cellWidth: 20 },
          2: { cellWidth: includeMetadata ? 60 : 130 }
        }
      });
      
      // Сохраняем PDF
      doc.save(`${getFilename()}.pdf`);
      
      return true;
    } catch (error) {
      console.error('Error generating PDF:', error);
      throw error;
    }
  };
  
  // Handle export button click
  const handleExport = () => {
    setExporting(true);
    
    try {
      const filename = getFilename();
      
      if (format === 'pdf') {
        try {
          // Generate PDF
          const success = generatePDF();
          
          // Завершаем экспорт после небольшой задержки
          setTimeout(() => {
            setExporting(false);
            if (success) onHide();
          }, 500);
        } catch (pdfError) {
          console.error('PDF generation error:', pdfError);
          alert('Error generating PDF. Trying alternative export method...');
          
          // Fallback to text export if PDF fails
          const content = generateExport();
          const blob = new Blob([content], { type: 'text/plain' });
          const url = URL.createObjectURL(blob);
          const link = document.createElement('a');
          link.href = url;
          link.download = `${filename}.txt`;
          document.body.appendChild(link);
          link.click();
          
          setTimeout(() => {
            URL.revokeObjectURL(url);
            document.body.removeChild(link);
            setExporting(false);
            onHide();
          }, 100);
        }
      } else {
        // Generate text or JSON
        const content = generateExport();
        const extension = format === 'json' ? 'json' : 'txt';
        const mimeType = format === 'json' ? 'application/json' : 'text/plain';
        
        // Create a blob and download link
        const blob = new Blob([content], { type: mimeType });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        
        link.href = url;
        link.download = `${filename}.${extension}`;
        document.body.appendChild(link);
        link.click();
        
        // Clean up
        setTimeout(() => {
          URL.revokeObjectURL(url);
          document.body.removeChild(link);
          setExporting(false);
          onHide();
        }, 100);
      }
    } catch (error) {
      console.error('Export error:', error);
      setExporting(false);
      alert('An error occurred during export. Please try another format.');
    }
  };
  
  // Get file extension based on format
  const getFileExtension = () => {
    switch (format) {
      case 'json': return 'json';
      case 'pdf': return 'pdf';
      default: return 'txt';
    }
  };
  
  return (
    <Modal show={show} onHide={onHide} centered>
      <Modal.Header closeButton>
        <Modal.Title>Export Conversation</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <Form>
          <Form.Group className="mb-3">
            <Form.Label>Export Format</Form.Label>
            <Form.Select 
              value={format} 
              onChange={(e) => setFormat(e.target.value)}
            >
              <option value="pdf">PDF Document</option>
              <option value="text">Plain Text</option>
              <option value="json">JSON</option>
            </Form.Select>
          </Form.Group>
          
          <Form.Group className="mb-3">
            <Form.Check 
              type="checkbox"
              id="include-metadata"
              label="Include detailed metadata"
              checked={includeMetadata}
              onChange={(e) => setIncludeMetadata(e.target.checked)}
            />
            <Form.Text className="text-muted">
              Includes node IDs, message types, and other technical information
            </Form.Text>
          </Form.Group>
          
          <div className="text-muted mb-3 small">
            <p>This will export {messages.length} messages from the conversation.</p>
            <p className="mb-0">Filename: <code>{getFilename()}.{getFileExtension()}</code></p>
          </div>
        </Form>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="secondary" onClick={onHide} disabled={exporting}>
          Cancel
        </Button>
        <Button 
          variant="primary" 
          onClick={handleExport} 
          disabled={exporting || messages.length === 0}
        >
          {exporting ? (
            <>
              <Spinner animation="border" size="sm" className="me-2" />
              Exporting...
            </>
          ) : (
            'Export'
          )}
        </Button>
      </Modal.Footer>
    </Modal>
  );
}