from typing import Optional, Dict, Any, List
from datetime import datetime
from sqlalchemy.orm import Session

from app.db.repositories import UserRepository, SessionRepository, MessageRepository
from app.graph.models import Graph, Node
from app.graph.loader import is_terminal_node


class DialogueService:
    def __init__(self, db: Session, graph: Graph):
        self.db = db
        self.graph = graph
        self.user_repo = UserRepository()
        self.session_repo = SessionRepository()
        self.message_repo = MessageRepository()
    
    def start_dialogue(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Start a new dialogue with a user."""
        # Create or update user
        user = self.user_repo.create_or_update(self.db, user_data)
        
        # Create a new session
        session = self.session_repo.create_session(
            self.db, user.id, self.graph.start_node_id
        )
        
        # Get the start node
        node = self.graph.nodes[self.graph.start_node_id]
        
        return {
            "user": user,
            "session": session,
            "node": node
        }
    
    def process_button_click(self, user_id: int, next_node_id: str) -> Dict[str, Any]:
        """Process a button click and move to the next node."""
        user = self.user_repo.get_by_telegram_id(self.db, user_id)
        if not user:
            raise ValueError(f"User with telegram_id {user_id} not found")
        
        session = self.session_repo.get_active_session(self.db, user.id)
        if not session:
            raise ValueError(f"No active session for user {user_id}")
        
        # Update the session with the new node
        session = self.session_repo.update_session_node(self.db, session.id, next_node_id)
        
        # Get the new node
        node = self.graph.nodes.get(next_node_id)
        if not node:
            raise ValueError(f"Node with id {next_node_id} not found")
        
        # Check if this is a terminal node
        if is_terminal_node(self.graph, next_node_id):
            session = self.session_repo.complete_session(self.db, session.id)
        
        return {
            "user": user,
            "session": session,
            "node": node,
            "is_terminal": is_terminal_node(self.graph, next_node_id)
        }
    
    def process_question_answer(self, user_id: int, current_node_id: str, next_node_id: str, answer: str) -> Dict[str, Any]:
        """Process a user's answer to a question and move to the next node."""
        user = self.user_repo.get_by_telegram_id(self.db, user_id)
        if not user:
            raise ValueError(f"User with telegram_id {user_id} not found")
        
        session = self.session_repo.get_active_session(self.db, user.id)
        if not session:
            raise ValueError(f"No active session for user {user_id}")
        
        # Update the session with the new node
        session = self.session_repo.update_session_node(self.db, session.id, next_node_id)
        
        # Get the new node
        node = self.graph.nodes.get(next_node_id)
        if not node:
            raise ValueError(f"Node with id {next_node_id} not found")
        
        # Check if this is a terminal node
        if is_terminal_node(self.graph, next_node_id):
            session = self.session_repo.complete_session(self.db, session.id)
        
        return {
            "user": user,
            "session": session,
            "node": node,
            "is_terminal": is_terminal_node(self.graph, next_node_id)
        }
    
    def log_message(
        self,
        user_id: int,
        direction: str,
        telegram_message_id: Optional[int],
        message_type: str,
        content: str,
        node_id: Optional[str] = None
    ) -> None:
        """Log a message in the database."""
        user = self.user_repo.get_by_telegram_id(self.db, user_id)
        if not user:
            raise ValueError(f"User with telegram_id {user_id} not found")
        
        session = self.session_repo.get_active_session(self.db, user.id)
        session_id = session.id if session else None
        
        self.message_repo.create_message(
            self.db,
            user.id,
            session_id,
            direction,
            telegram_message_id,
            message_type,
            content,
            node_id
        )
        
        # Update last interaction time
        user.last_interaction_at = datetime.now()
        self.db.commit()
    
    def log_user_answer(self, user_id: int, node_id: str, answer: str) -> None:
        """Log a user's answer to a question."""
        user = self.user_repo.get_by_telegram_id(self.db, user_id)
        if not user:
            raise ValueError(f"User with telegram_id {user_id} not found")
        
        session = self.session_repo.get_active_session(self.db, user.id)
        if not session:
            raise ValueError(f"No active session for user {user_id}")
        
        # Log the answer as a message
        self.message_repo.create_message(
            self.db,
            user.id,
            session.id,
            "incoming",
            None,  # No telegram_message_id for answers
            "answer",
            answer,
            node_id
        )
        
        # Update last interaction time
        user.last_interaction_at = datetime.now()
        self.db.commit()
    
    def get_session_messages(self, session_id: int) -> List[Any]:
        """Get all messages for a session."""
        return self.message_repo.get_session_messages(self.db, session_id)