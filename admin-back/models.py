from app import db
from datetime import datetime

class Admin(db.Model):
    __tablename__ = 'admins'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)

# These models mirror the existing bot database models to ensure compatibility
class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    telegram_user_id = db.Column(db.BigInteger, unique=True, nullable=False)
    username = db.Column(db.String(255))
    first_name = db.Column(db.String(255))
    last_name = db.Column(db.String(255))
    language_code = db.Column(db.String(10))
    first_start_at = db.Column(db.DateTime, nullable=False)
    last_interaction_at = db.Column(db.DateTime, nullable=False)
    
    sessions = db.relationship('Session', backref='user', lazy=True)
    messages = db.relationship('Message', backref='user', lazy=True)

class Session(db.Model):
    __tablename__ = 'sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime)
    current_node_id = db.Column(db.String(255), nullable=False)
    is_completed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    messages = db.relationship('Message', backref='session', lazy=True)

class Message(db.Model):
    __tablename__ = 'messages'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    session_id = db.Column(db.Integer, db.ForeignKey('sessions.id'))
    direction = db.Column(db.String(10), nullable=False)  # 'incoming' or 'outgoing'
    telegram_message_id = db.Column(db.BigInteger)
    message_type = db.Column(db.String(50), nullable=False)  # 'text', 'photo', etc.
    content = db.Column(db.Text)
    node_id = db.Column(db.String(255))
    timestamp = db.Column(db.DateTime, nullable=False)