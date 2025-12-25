from typing import List, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
import html

from app.db.models import User, Session as DBSession, Message
from app.db.repositories import MessageRepository


class ReportService:
    def __init__(self, db: Session):
        self.db = db
        self.message_repo = MessageRepository()
    
    def generate_session_report(self, session_id: int) -> str:
        """Generate a report for a completed session."""
        # Get the session
        session = self.db.query(DBSession).filter(DBSession.id == session_id).first()
        if not session:
            return "Session not found"
        
        # Get the user
        user = self.db.query(User).filter(User.id == session.user_id).first()
        if not user:
            return "User not found"
        
        # Get all messages for this session
        messages = self.message_repo.get_session_messages(self.db, session_id)
        
        # Format the report
        report = self._format_report(user, session, messages)
        return report
    
    def _format_report(self, user: User, session: DBSession, messages: List[Message]) -> str:
        """Format the session report as plain text."""
        # User info
        report = [
            "📊 Session Report",
            "",
            "User Information:",
            f"- Telegram ID: {user.telegram_user_id}",
            f"- Username: {user.username or 'N/A'}",
            f"- First Name: {user.first_name or 'N/A'}",
            f"- Last Name: {user.last_name or 'N/A'}",
            f"- Language Code: {user.language_code or 'N/A'}",
            f"- First Start: {user.first_start_at.strftime('%Y-%m-%d %H:%M:%S')}",
            f"- Last Interaction: {user.last_interaction_at.strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "Session Details:",
            f"- Session ID: {session.id}",
            f"- Start Time: {session.start_time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"- End Time: {session.end_time.strftime('%Y-%m-%d %H:%M:%S') if session.end_time else 'N/A'}",
            f"- Duration: {str(session.end_time - session.start_time) if session.end_time else 'N/A'}",
            f"- Final Node: {session.current_node_id}",
            "",
            "Conversation:",
            ""
        ]
        
        # Add messages
        for i, msg in enumerate(messages, 1):
            direction = "👤 User" if msg.direction == "incoming" else "🤖 Bot"
            timestamp = msg.timestamp.strftime("%H:%M:%S")
            
            if msg.message_type == "text":
                content = msg.content
            else:
                content = f"[{msg.message_type.upper()}]"
            
            # Add node information for outgoing messages
            node_info = f" (Node: {msg.node_id})" if msg.node_id and msg.direction == "outgoing" else ""
            
            report.append(f"{i}. {direction} ({timestamp}){node_info}: {content}")
        
        return "\n".join(report)
    
    def generate_session_report_file(self, session_id: int) -> tuple:
        """Generate a report file for a completed session."""
        # Get the session
        session = self.db.query(DBSession).filter(DBSession.id == session_id).first()
        if not session:
            return None, "Session not found"
        
        # Get the user
        user = self.db.query(User).filter(User.id == session.user_id).first()
        if not user:
            return None, "User not found"
        
        # Get all messages for this session
        messages = self.message_repo.get_session_messages(self.db, session_id)
        
        # Format the report
        report_text = self._format_report(user, session, messages)
        
        # Generate a filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        username = user.username or str(user.telegram_user_id)
        filename = f"session_report_{username}_{session_id}_{timestamp}.txt"
        
        return filename, report_text