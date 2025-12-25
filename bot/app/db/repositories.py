from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from app.db.models import User, Session as DBSession, Message
from app.config import settings


class UserRepository:
    @staticmethod
    def get_by_telegram_id(db: Session, telegram_user_id: int) -> Optional[User]:
        return db.query(User).filter(User.telegram_user_id == telegram_user_id).first()
    
    @staticmethod
    def create_or_update(db: Session, user_data: Dict[str, Any]) -> User:
        user = UserRepository.get_by_telegram_id(db, user_data["telegram_user_id"])
        
        if user:
            # Update existing user
            user.username = user_data.get("username")
            user.first_name = user_data.get("first_name")
            user.last_name = user_data.get("last_name")
            user.language_code = user_data.get("language_code")
            user.last_interaction_at = datetime.now()
        else:
            # Create new user
            user = User(
                telegram_user_id=user_data["telegram_user_id"],
                username=user_data.get("username"),
                first_name=user_data.get("first_name"),
                last_name=user_data.get("last_name"),
                language_code=user_data.get("language_code"),
                first_start_at=datetime.now(),
                last_interaction_at=datetime.now()
            )
            db.add(user)
        
        db.commit()
        db.refresh(user)
        return user


class SessionRepository:
    @staticmethod
    def get_active_session(db: Session, user_id: int) -> Optional[DBSession]:
        return (
            db.query(DBSession)
            .filter(
                DBSession.user_id == user_id,
                DBSession.is_completed == False
            )
            .order_by(DBSession.start_time.desc())
            .first()
        )
    
    @staticmethod
    def create_session(db: Session, user_id: int, start_node_id: str) -> DBSession:
        session = DBSession(
            user_id=user_id,
            start_time=datetime.now(),
            current_node_id=start_node_id,
            is_completed=False,
            created_at=datetime.now()
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        return session
    
    @staticmethod
    def update_session_node(db: Session, session_id: int, node_id: str) -> DBSession:
        session = db.query(DBSession).filter(DBSession.id == session_id).first()
        if session:
            session.current_node_id = node_id
            db.commit()
            db.refresh(session)
        return session
    
    @staticmethod
    def complete_session(db: Session, session_id: int) -> DBSession:
        session = db.query(DBSession).filter(DBSession.id == session_id).first()
        if session:
            session.is_completed = True
            session.end_time = datetime.now()
            db.commit()
            db.refresh(session)
        return session
    
    @staticmethod
    def count_completed_sessions_today(db: Session, user_id: int) -> int:
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        tomorrow = today + timedelta(days=1)
        
        return (
            db.query(func.count(DBSession.id))
            .filter(
                DBSession.user_id == user_id,
                DBSession.is_completed == True,
                DBSession.end_time >= today,
                DBSession.end_time < tomorrow
            )
            .scalar() or 0
        )


class MessageRepository:
    @staticmethod
    def create_message(
        db: Session, 
        user_id: int,
        session_id: Optional[int],
        direction: str,
        telegram_message_id: Optional[int],
        message_type: str,
        content: str,
        node_id: Optional[str] = None
    ) -> Message:
        message = Message(
            user_id=user_id,
            session_id=session_id,
            direction=direction,
            telegram_message_id=telegram_message_id,
            message_type=message_type,
            content=content,
            node_id=node_id,
            timestamp=datetime.now()
        )
        db.add(message)
        db.commit()
        db.refresh(message)
        return message
    
    @staticmethod
    def get_session_messages(db: Session, session_id: int) -> List[Message]:
        return (
            db.query(Message)
            .filter(Message.session_id == session_id)
            .order_by(Message.timestamp)
            .all()
        )