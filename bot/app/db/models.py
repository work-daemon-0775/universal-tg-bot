from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Boolean, BigInteger, 
    ForeignKey, DateTime, Text, func
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    telegram_user_id = Column(BigInteger, unique=True, nullable=False)
    username = Column(String(255))
    first_name = Column(String(255))
    last_name = Column(String(255))
    language_code = Column(String(10))
    first_start_at = Column(DateTime(timezone=True), nullable=False)
    last_interaction_at = Column(DateTime(timezone=True), nullable=False)
    
    sessions = relationship("Session", back_populates="user")
    messages = relationship("Message", back_populates="user")


class Session(Base):
    __tablename__ = "sessions"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True))
    current_node_id = Column(String(255), nullable=False)
    is_completed = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    
    user = relationship("User", back_populates="sessions")
    messages = relationship("Message", back_populates="session")


class Message(Base):
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    session_id = Column(Integer, ForeignKey("sessions.id"))
    direction = Column(String(10), nullable=False)  # 'incoming' or 'outgoing'
    telegram_message_id = Column(BigInteger)
    message_type = Column(String(50), nullable=False)
    content = Column(Text)
    node_id = Column(String(255))
    timestamp = Column(DateTime(timezone=True), nullable=False)
    
    user = relationship("User", back_populates="messages")
    session = relationship("Session", back_populates="messages")