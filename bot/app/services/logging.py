from typing import Optional
from app.services.dialogue import DialogueService
from app.constants import MessageDirection, MessageType

class MessageLogger:
    """Service for logging messages to the database"""
    
    def __init__(self, dialogue_service: DialogueService):
        self.dialogue_service = dialogue_service
    
    def log_incoming_message(
        self,
        user_id: int,
        telegram_message_id: Optional[int],
        message_type: str,
        content: str,
        node_id: Optional[str] = None
    ) -> None:
        """Log an incoming message."""
        self.dialogue_service.log_message(
            user_id,
            MessageDirection.INCOMING,
            telegram_message_id,
            message_type,
            content,
            node_id
        )
    
    def log_outgoing_message(
        self,
        user_id: int,
        telegram_message_id: Optional[int],
        message_type: str,
        content: str,
        node_id: Optional[str] = None
    ) -> None:
        """Log an outgoing message."""
        self.dialogue_service.log_message(
            user_id,
            MessageDirection.OUTGOING,
            telegram_message_id,
            message_type,
            content,
            node_id
        )