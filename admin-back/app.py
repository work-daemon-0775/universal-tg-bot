from flask import Flask, request, jsonify, session
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager, create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from datetime import timedelta, datetime
import os
from dotenv import load_dotenv
import logging
from functools import wraps
from sqlalchemy import text

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)

# Configure app from environment variables with safe defaults
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY')
if not app.config['SECRET_KEY']:
    logger.warning("SECRET_KEY not set in environment variables. Using development key.")
    app.config['SECRET_KEY'] = 'dev_key_replace_in_production'

app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY')
if not app.config['JWT_SECRET_KEY']:
    logger.warning("JWT_SECRET_KEY not set in environment variables. Using development key.")
    app.config['JWT_SECRET_KEY'] = 'jwt_dev_key_replace_in_production'

app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=1)
app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'postgresql://postgres:1@postgres:5432/telegram_bot')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
jwt = JWTManager(app)
CORS(app, supports_credentials=True)

# Import models after initializing db to avoid circular imports
from models import Admin, User, Session, Message

# Rate limiting implementation
RATE_LIMIT_WINDOW = 60  # seconds
MAX_REQUESTS = 10  # max requests per window
rate_limit_data = {}  # IP -> {timestamp: count}

def is_rate_limited(ip_address, action_type):
    """Check if the IP is rate limited for a specific action."""
    current_time = datetime.now().timestamp()
    key = f"{ip_address}:{action_type}"
    
    # Clean up old entries
    if key in rate_limit_data:
        rate_limit_data[key] = {ts: count for ts, count in rate_limit_data[key].items() 
                               if current_time - ts < RATE_LIMIT_WINDOW}
    
    # Count requests in current window
    current_window = current_time - (current_time % RATE_LIMIT_WINDOW)
    if key not in rate_limit_data:
        rate_limit_data[key] = {}
    
    if current_window not in rate_limit_data[key]:
        rate_limit_data[key][current_window] = 0
    
    rate_limit_data[key][current_window] += 1
    
    # Check if limit exceeded
    return rate_limit_data[key][current_window] > MAX_REQUESTS

def record_failed_attempt(ip_address, action_type):
    """Record a failed attempt for rate limiting."""
    current_time = datetime.now().timestamp()
    key = f"{ip_address}:{action_type}"
    
    if key not in rate_limit_data:
        rate_limit_data[key] = {}
    
    current_window = current_time - (current_time % RATE_LIMIT_WINDOW)
    if current_window not in rate_limit_data[key]:
        rate_limit_data[key][current_window] = 0
    
    # Failed attempts count more toward rate limiting
    rate_limit_data[key][current_window] += 2

def clear_failed_attempts(ip_address, action_type):
    """Clear failed attempts on successful action."""
    key = f"{ip_address}:{action_type}"
    if key in rate_limit_data:
        del rate_limit_data[key]

# Check if column exists in table
def column_exists(table_name, column_name):
    """Check if a column exists in a table."""
    try:
        sql = text(f"SELECT {column_name} FROM {table_name} LIMIT 0")
        db.session.execute(sql)
        return True
    except Exception:
        return False

# Create tables if they don't exist
@app.before_first_request
def create_tables():
    """Create database tables if they don't exist."""
    try:
        db.create_all()
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")
        raise

# Custom decorator for logging API calls
def log_api_call(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Get request info
        method = request.method
        path = request.path
        ip = request.remote_addr
        user_agent = request.headers.get('User-Agent', 'Unknown')
        
        # Get authenticated user if available
        user = None
        try:
            user = get_jwt_identity()
        except:
            pass
        
        logger.info(f"API Call: {method} {path} | IP: {ip} | User: {user} | Agent: {user_agent}")
        
        # Call the original function
        return f(*args, **kwargs)
    
    return decorated_function

# Routes
@app.route('/api/login', methods=['POST'])
@log_api_call
def login():
    """Handle user login and return JWT tokens."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"message": "No input data provided"}), 400
            
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({"message": "Username and password are required"}), 400
        
        # Limit login attempts
        ip_address = request.remote_addr
        if is_rate_limited(ip_address, 'login'):
            logger.warning(f"Login rate limit exceeded for IP: {ip_address}")
            return jsonify({"message": "Too many login attempts. Please try again later."}), 429
            
        admin = Admin.query.filter_by(username=username).first()
        
        if not admin or not bcrypt.check_password_hash(admin.password, password):
            logger.warning(f"Failed login attempt for username: {username} from IP: {ip_address}")
            record_failed_attempt(ip_address, 'login')
            return jsonify({"message": "Invalid credentials"}), 401
        
        # Generate tokens with appropriate expiration
        access_token = create_access_token(
            identity=username,
            additional_claims={"role": "admin"}
        )
        refresh_token = create_refresh_token(identity=username)
        
        # Log successful login
        logger.info(f"Successful login for user: {username} from IP: {ip_address}")
        
        # Clear failed attempts on successful login
        clear_failed_attempts(ip_address, 'login')
        
        return jsonify(access_token=access_token, refresh_token=refresh_token, username=username), 200
    except Exception as e:
        logger.error(f"Error in login: {e}", exc_info=True)
        return jsonify({"message": "An error occurred during login"}), 500

@app.route('/api/refresh', methods=['POST'])
@jwt_required(refresh=True)
@log_api_call
def refresh():
    """Refresh access token using refresh token."""
    try:
        current_user = get_jwt_identity()
        access_token = create_access_token(
            identity=current_user,
            additional_claims={"role": "admin"}
        )
        logger.info(f"Token refreshed for user: {current_user}")
        return jsonify(access_token=access_token), 200
    except Exception as e:
        logger.error(f"Error refreshing token: {e}", exc_info=True)
        return jsonify({"message": "An error occurred while refreshing token"}), 500

@app.route('/api/users', methods=['GET'])
@jwt_required()
@log_api_call
def get_users():
    """Get list of users with optional filtering."""
    try:
        current_user = get_jwt_identity()
        search_term = request.args.get('search', '')
        search_type = request.args.get('type', 'username')  # 'username' or 'id'
        
        # Add pagination
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 50))
        
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 100:
            per_page = 50
        
        query = User.query
        
        if search_term:
            if search_type == 'username':
                query = query.filter(User.username.ilike(f'%{search_term}%'))
            elif search_type == 'id':
                try:
                    user_id = int(search_term)
                    query = query.filter(User.telegram_user_id == user_id)
                except ValueError:
                    pass
        
        # Get total count for pagination info
        total_count = query.count()
        
        # Apply pagination
        users = query.order_by(User.last_interaction_at.desc()).offset((page - 1) * per_page).limit(per_page).all()
        
        result = [{
            'id': user.id,
            'telegram_user_id': user.telegram_user_id,
            'username': user.username,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'first_start_at': user.first_start_at.isoformat() if user.first_start_at else None,
            'last_interaction_at': user.last_interaction_at.isoformat() if user.last_interaction_at else None
        } for user in users]
        
        pagination_info = {
            'total': total_count,
            'page': page,
            'per_page': per_page,
            'pages': (total_count + per_page - 1) // per_page  # Ceiling division
        }
        
        logger.info(f"User list retrieved by admin: {current_user}, found {len(users)} users (page {page})")
        return jsonify({
            'users': result,
            'pagination': pagination_info
        }), 200
    except Exception as e:
        logger.error(f"Error retrieving users: {e}", exc_info=True)
        return jsonify({"message": "An error occurred while retrieving users"}), 500
    finally:
        # Explicitly close the session to prevent connection leaks
        db.session.close()

@app.route('/api/users/<int:user_id>/sessions', methods=['GET'])
@jwt_required()
@log_api_call
def get_user_sessions(user_id):
    """Get sessions for a specific user with optional filtering."""
    try:
        current_user = get_jwt_identity()
        search_term = request.args.get('search', '')
        search_type = request.args.get('type', 'time')  # 'time' or 'id'
        
        # Add pagination
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 50:
            per_page = 20
        
        # Verify user exists
        user = User.query.get(user_id)
        if not user:
            return jsonify({"message": f"User with ID {user_id} not found"}), 404
        
        query = Session.query.filter_by(user_id=user_id)
        
        if search_term:
            if search_type == 'id':
                try:
                    session_id = int(search_term)
                    query = query.filter(Session.id == session_id)
                except ValueError:
                    pass
            elif search_type == 'time':
                query = query.filter(Session.start_time.ilike(f'%{search_term}%'))
        
        # Get total count for pagination info
        total_count = query.count()
        
        # Apply pagination and ordering
        sessions = query.order_by(Session.start_time.desc()).offset((page - 1) * per_page).limit(per_page).all()
        
        result = [{
            'id': session.id,
            'start_time': session.start_time.isoformat() if session.start_time else None,
            'end_time': session.end_time.isoformat() if session.end_time else None,
            'is_completed': session.is_completed,
            'current_node_id': session.current_node_id
        } for session in sessions]
        
        pagination_info = {
            'total': total_count,
            'page': page,
            'per_page': per_page,
            'pages': (total_count + per_page - 1) // per_page  # Ceiling division
        }
        
        logger.info(f"Sessions retrieved for user {user_id} by admin: {current_user}, found {len(sessions)} sessions (page {page})")
        return jsonify({
            'sessions': result,
            'pagination': pagination_info
        }), 200
    except Exception as e:
        logger.error(f"Error retrieving sessions for user {user_id}: {e}", exc_info=True)
        return jsonify({"message": "An error occurred while retrieving sessions"}), 500
    finally:
        db.session.close()

@app.route('/api/sessions/<int:session_id>/messages', methods=['GET'])
@jwt_required()
@log_api_call
def get_session_messages(session_id):
    """Get messages for a specific session."""
    try:
        current_user = get_jwt_identity()
        
        # Verify session exists
        session = Session.query.get(session_id)
        if not session:
            return jsonify({"message": f"Session with ID {session_id} not found"}), 404
        
        messages = Message.query.filter_by(session_id=session_id).order_by(Message.timestamp).all()
        result = [{
            'id': message.id,
            'direction': message.direction,
            'message_type': message.message_type,
            'content': message.content,
            'node_id': message.node_id,
            'timestamp': message.timestamp.isoformat() if message.timestamp else None
        } for message in messages]
        
        logger.info(f"Messages retrieved for session {session_id} by admin: {current_user}, found {len(messages)} messages")
        return jsonify(result), 200
    except Exception as e:
        logger.error(f"Error retrieving messages for session {session_id}: {e}", exc_info=True)
        return jsonify({"message": "An error occurred while retrieving messages"}), 500
    finally:
        db.session.close()

@app.route('/api/sessions/<int:session_id>/status', methods=['PUT'])
@jwt_required()
@log_api_call
def update_session_status(session_id):
    """Update status of a session."""
    try:
        current_user = get_jwt_identity()
        data = request.get_json()
        
        if not data or 'status' not in data:
            return jsonify({"message": "Status field is required"}), 400
        
        status = data.get('status')
        
        # Validate status value
        if status not in ['completed', 'active']:
            return jsonify({"message": "Invalid status value. Must be 'completed' or 'active'"}), 400
        
        # Verify session exists
        session = Session.query.get(session_id)
        if not session:
            return jsonify({"message": f"Session with ID {session_id} not found"}), 404
        
        # Update session status within a transaction
        try:
            # Update session status
            session.is_completed = (status == 'completed')
            
            # If marking as completed, set end time if not already set
            if status == 'completed' and not session.end_time:
                session.end_time = datetime.now()
            
            db.session.commit()
            
            logger.info(f"Session {session_id} status updated to {status} by admin: {current_user}")
            return jsonify({
                'id': session.id,
                'is_completed': session.is_completed,
                'end_time': session.end_time.isoformat() if session.end_time else None,
                'message': f"Session status updated to {status}"
            }), 200
        except Exception as e:
            db.session.rollback()
            raise e
    except Exception as e:
        logger.error(f"Error updating status for session {session_id}: {e}", exc_info=True)
        return jsonify({"message": "An error occurred while updating session status"}), 500
    finally:
        db.session.close()

@app.route('/api/create-admin', methods=['POST'])
@log_api_call
def create_admin():
    """Create a new admin user."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"message": "No input data provided"}), 400
            
        username = data.get('username')
        password = data.get('password')
        secret_key = data.get('secret_key')
        
        if not username or not password or not secret_key:
            return jsonify({"message": "Username, password and secret key are required"}), 400
        
        # Check password strength
        if len(password) < 8:
            return jsonify({"message": "Password must be at least 8 characters long"}), 400
        
        # Additional password strength checks
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(not c.isalnum() for c in password)
        
        if not (has_upper and has_lower and has_digit and has_special):
            return jsonify({
                "message": "Password must contain uppercase and lowercase letters, digits, and special characters"
            }), 400
        
        # Check if the secret key matches
        admin_creation_key = os.environ.get('ADMIN_CREATION_KEY')
        if not admin_creation_key:
            logger.error("ADMIN_CREATION_KEY not set in environment variables")
            return jsonify({"message": "Server configuration error"}), 500
            
        if secret_key != admin_creation_key:
            logger.warning(f"Invalid admin creation attempt with wrong secret key from IP: {request.remote_addr}")
            return jsonify({"message": "Invalid secret key"}), 401
        
        # Check if admin already exists
        existing_admin = Admin.query.filter_by(username=username).first()
        if existing_admin:
            return jsonify({"message": "Admin already exists"}), 400
        
        # Create new admin within a transaction
        try:
            # Create new admin
            hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
            new_admin = Admin(username=username, password=hashed_password)
            
            db.session.add(new_admin)
            db.session.commit()
            
            logger.info(f"New admin created: {username} from IP: {request.remote_addr}")
            return jsonify({"message": "Admin created successfully"}), 201
        except Exception as e:
            db.session.rollback()
            raise e
    except Exception as e:
        logger.error(f"Error creating admin: {e}", exc_info=True)
        return jsonify({"message": "An error occurred while creating admin"}), 500
    finally:
        db.session.close()

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    logger.warning(f"404 error: {request.path} - IP: {request.remote_addr}")
    return jsonify({"message": "Resource not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"500 error: {str(error)} - Path: {request.path} - IP: {request.remote_addr}")
    db.session.rollback()
    return jsonify({"message": "Internal server error"}), 500

@app.errorhandler(405)
def method_not_allowed(error):
    logger.warning(f"405 error: Method {request.method} not allowed for {request.path} - IP: {request.remote_addr}")
    return jsonify({"message": "Method not allowed"}), 405

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)