import logging
from typing import Dict, Any, Union, List, Optional, Tuple, cast
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, FSInputFile, BufferedInputFile
from sqlalchemy.orm import Session

from app.config import settings
from app.graph.models import Graph, Node
from app.services.dialogue import DialogueService
from app.services.limit import LimitService
from app.services.report import ReportService
from app.services.state import DialogStateService
from app.services.logging import MessageLogger
from app.bot.keyboards import create_inline_keyboard
from app.graph.loader import is_terminal_node
from app.db.models import User
from app.constants import MessageDirection, MessageType, UserMessages, LogMessages

logger = logging.getLogger(__name__)

class MessageTypeDetector:
    """Utility class for detecting message types and extracting content"""
    
    @staticmethod
    def determine_type(message: Message) -> str:
        """Determine the type of a message."""
        if message.text:
            return MessageType.TEXT
        elif message.photo:
            return MessageType.PHOTO
        elif message.document:
            return MessageType.DOCUMENT
        elif message.voice:
            return MessageType.VOICE
        elif message.video:
            return MessageType.VIDEO
        elif message.audio:
            return MessageType.AUDIO
        elif message.sticker:
            return MessageType.STICKER
        elif message.location:
            return MessageType.LOCATION
        elif message.contact:
            return MessageType.CONTACT
        else:
            return MessageType.UNKNOWN
    
    @staticmethod
    def extract_content(message: Message) -> str:
        """Extract content from a message based on its type."""
        if message.text:
            return message.text
        elif message.caption:
            return message.caption
        elif message.photo:
            return message.photo[-1].file_id
        elif message.document:
            return message.document.file_id
        elif message.voice:
            return message.voice.file_id
        elif message.video:
            return message.video.file_id
        elif message.audio:
            return message.audio.file_id
        elif message.sticker:
            return message.sticker.file_id
        elif message.location:
            return f"lat: {message.location.latitude}, lon: {message.location.longitude}"
        elif message.contact:
            return f"name: {message.contact.first_name}, phone: {message.contact.phone_number}"
        else:
            return "Unsupported message type"

class MessageSender:
    """Responsible for sending messages to users"""
    
    def __init__(self, bot: Bot, dialogue_service: DialogueService, state_service: DialogStateService):
        self.bot = bot
        self.dialogue_service = dialogue_service
        self.state_service = state_service
        self.logger = MessageLogger(dialogue_service)
    
    async def send_node_message(
        self, 
        original_message: Message, 
        user_id: int, 
        node: Node, 
        node_id: Optional[str] = None
    ) -> None:
        """Send a message based on the node type."""
        if not node:
            logger.error(f"Attempted to send null node to user {user_id}")
            await original_message.answer(UserMessages.ERROR_OCCURRED)
            return
            
        try:
            if node.type == "buttons":
                await self._send_buttons_message(original_message, user_id, node, node_id)
            elif node.type == "question":
                await self._send_question_message(original_message, user_id, node, node_id)
            else:
                logger.warning(f"Unknown node type: {node.type} for user {user_id}")
                await original_message.answer(UserMessages.ERROR_OCCURRED)
        except Exception as e:
            logger.error(f"Error sending node message to user {user_id}: {str(e)}", exc_info=True)
            await original_message.answer(UserMessages.ERROR_OCCURRED)
    
    async def _send_buttons_message(
        self, 
        original_message: Message, 
        user_id: int, 
        node: Node, 
        node_id: Optional[str]
    ) -> None:
        """Send a message with buttons."""
        keyboard = create_inline_keyboard(node.buttons) if node.buttons else None
        sent_message = await original_message.answer(node.text, reply_markup=keyboard)
        
        self.logger.log_outgoing_message(
            user_id=user_id,
            telegram_message_id=sent_message.message_id,
            message_type=MessageType.TEXT,
            content=node.text,
            node_id=node_id
        )
    
    async def _send_question_message(
        self, 
        original_message: Message, 
        user_id: int, 
        node: Node, 
        node_id: Optional[str]
    ) -> None:
        """Send a question message."""
        sent_message = await original_message.answer(node.text)
        
        self.logger.log_outgoing_message(
            user_id=user_id,
            telegram_message_id=sent_message.message_id,
            message_type=MessageType.TEXT,
            content=node.text,
            node_id=node_id
        )
        
        logger.info(LogMessages.USER_WAITING_FOR_ANSWER.format(user_id=user_id, node_id=node_id))
        self.state_service.set_awaiting_response(user_id, node_id)

class AdminReporter:
    """Responsible for sending reports to admins"""
    
    def __init__(self, bot: Bot, db: Session):
        self.bot = bot
        self.db = db
        self.report_service = ReportService(db)
    
    async def send_report(self, user_id: int, session_id: int) -> None:
        """Send a report to all admins."""
        logger.info(LogMessages.SENDING_ADMIN_REPORT.format(session_id=session_id))
        
        admin_ids = settings.admin_chat_ids_list
        logger.info(LogMessages.ADMIN_CHAT_IDS.format(admin_ids=admin_ids))
        
        if not admin_ids:
            logger.warning(LogMessages.NO_ADMIN_CHAT_IDS)
            return
        
        user_db = self._get_user_info(user_id)
        if not user_db:
            return
        
        user_info = self._format_user_info(user_db, session_id)
        
        try:
            report_data = self._generate_report(session_id)
            if not report_data:
                return
                
            filename, report_file = report_data
            await self._send_reports_to_admins(admin_ids, user_info, report_file, filename, session_id)
            
        except Exception as e:
            logger.error(LogMessages.REPORT_GENERATION_ERROR.format(error=str(e)), exc_info=True)
    
    def _get_user_info(self, user_id: int) -> Optional[User]:
        """Get user information from database."""
        user_db = self.db.query(User).filter_by(telegram_user_id=user_id).first()
        
        if not user_db:
            logger.error(LogMessages.USER_NOT_FOUND.format(user_id=user_id))
            return None
            
        return user_db
    
    def _format_user_info(self, user: User, session_id: int) -> str:
        """Format user information for the report."""
        return (
            f"📊 Session report for user {user.telegram_user_id} (Session ID: {session_id})\n\n"
            f"👤 User Information:\n"
            f"- ID: {user.telegram_user_id}\n"
            f"- Username: {user.username or 'N/A'}\n"
            f"- Name: {user.first_name or ''} {user.last_name or ''}\n"
            f"- Language: {user.language_code or 'N/A'}\n"
            f"- First interaction: {user.first_start_at.strftime('%Y-%m-%d')}\n\n"
            f"Full conversation report is attached below."
        )
    
    def _generate_report(self, session_id: int) -> Optional[Tuple[str, BufferedInputFile]]:
        """Generate the report file."""
        try:
            filename, report_text = self.report_service.generate_session_report_file(session_id)
            logger.info(LogMessages.GENERATED_REPORT_FILE.format(filename=filename))
            
            if not filename or not report_text:
                logger.error(LogMessages.FAILED_TO_GENERATE_REPORT)
                return None
            
            report_bytes = report_text.encode('utf-8')
            report_file = BufferedInputFile(report_bytes, filename=filename)
            
            return filename, report_file
        except Exception as e:
            logger.error(f"Error generating report: {str(e)}", exc_info=True)
            return None
    
    async def _send_reports_to_admins(
        self, 
        admin_ids: List[int], 
        user_info: str, 
        report_file: BufferedInputFile,
        filename: str,
        session_id: int
    ) -> None:
        """Send reports to all admins."""
        for admin_id in admin_ids:
            try:
                logger.info(LogMessages.SENDING_REPORT_TO_ADMIN.format(admin_id=admin_id))
                
                # First, send a notification message with user info
                await self.bot.send_message(
                    chat_id=admin_id,
                    text=user_info
                )
                
                # Then send the file
                await self.bot.send_document(
                    chat_id=admin_id,
                    document=report_file,
                    caption=f"Complete conversation log - Session ID: {session_id}"
                )
                
                logger.info(LogMessages.REPORT_SENT_TO_ADMIN.format(admin_id=admin_id))
            except Exception as e:
                logger.error(LogMessages.FAILED_TO_SEND_REPORT.format(
                    admin_id=admin_id, error=str(e)
                ))

class CommandHandler:
    """Handles bot commands like /start and /help"""
    
    def __init__(
        self, 
        bot: Bot, 
        db: Session, 
        graph: Graph, 
        limit_service: LimitService,
        dialogue_service: Optional[DialogueService] = None,
        state_service: Optional[DialogStateService] = None
    ):
        self.bot = bot
        self.db = db
        self.graph = graph
        self.limit_service = limit_service
        self.dialogue_service = dialogue_service or DialogueService(db, graph)
        self.state_service = state_service or DialogStateService()
        self.message_sender = MessageSender(bot, self.dialogue_service, self.state_service)
        self.admin_reporter = AdminReporter(bot, db)
        self.logger = MessageLogger(self.dialogue_service)
    
    async def handle_start(self, message: Message) -> None:
        """Handle /start command."""
        user_id = message.from_user.id
        
        # Clear any waiting state
        self.state_service.clear_awaiting_state(user_id)
        
        try:
            # Check daily limit
            if await self._check_daily_limit(message, user_id):
                return
                
            # Start new dialogue - THIS CREATES THE USER FIRST
            result = await self._start_new_dialogue(message, user_id)
            if not result:
                return
                
            node, session = result
            
            # MOVED: Log incoming message AFTER user creation
            self.logger.log_incoming_message(
                user_id=user_id,
                telegram_message_id=message.message_id,
                message_type=MessageType.TEXT,
                content=message.text or "",
                node_id=None
            )
            
            # Send first node message
            await self.message_sender.send_node_message(
                message, user_id, node, self.graph.start_node_id
            )
            
            # Send report if needed
            if node.send_report:
                await self.admin_reporter.send_report(user_id, session.id)
                
        except Exception as e:
            logger.error(f"Error handling start command: {e}", exc_info=True)
            await message.answer(UserMessages.ERROR_OCCURRED)
    
    async def _check_daily_limit(self, message: Message, user_id: int) -> bool:
        """Check if user has exceeded daily limit."""
        if self.limit_service.check_daily_limit(user_id):
            remaining = self.limit_service.get_remaining_runs(user_id)
            await message.answer(UserMessages.DAILY_LIMIT_REACHED.format(
                limit=settings.DAILY_SCENARIO_LIMIT
            ))
            
            # Log this message
            self.logger.log_outgoing_message(
                user_id=user_id,
                telegram_message_id=None,
                message_type=MessageType.TEXT,
                content=f"Daily limit reached message. Limit: {settings.DAILY_SCENARIO_LIMIT}",
                node_id=None
            )
            return True
        return False
    
    async def _start_new_dialogue(self, message: Message, user_id: int) -> Optional[Tuple[Node, Any]]:
        """Start a new dialogue with the user."""
        # Extract user data
        user_data = {
            "telegram_user_id": message.from_user.id,
            "username": message.from_user.username,
            "first_name": message.from_user.first_name,
            "last_name": message.from_user.last_name,
            "language_code": message.from_user.language_code
        }
        
        try:
            # Start new dialogue
            result = self.dialogue_service.start_dialogue(user_data)
            node = result["node"]
            session = result["session"]
            
            return node, session
        except Exception as e:
            logger.error(f"Failed to start dialogue: {str(e)}", exc_info=True)
            await message.answer(UserMessages.ERROR_OCCURRED)
            return None
    
    async def handle_help(self, message: Message) -> None:
        """Handle /help command."""
        user_id = message.from_user.id
        
        # Clear any waiting state
        self.state_service.clear_awaiting_state(user_id)
        
        # Log incoming message
        self.logger.log_incoming_message(
            user_id=user_id,
            telegram_message_id=message.message_id,
            message_type=MessageType.TEXT,
            content=message.text or "",
            node_id=None
        )
        
        try:
            help_text = UserMessages.HELP_TEXT
            sent_message = await message.answer(help_text)
            
            # Log outgoing message
            self.logger.log_outgoing_message(
                user_id=user_id,
                telegram_message_id=sent_message.message_id,
                message_type=MessageType.TEXT,
                content=help_text,
                node_id=None
            )
        except Exception as e:
            logger.error(f"Error handling help command: {e}", exc_info=True)
            await message.answer(UserMessages.ERROR_OCCURRED)

class CallbackHandler:
    """Handles callback queries from inline buttons"""
    
    def __init__(self, bot: Bot, db: Session, graph: Graph, state_service: DialogStateService):
        self.bot = bot
        self.db = db
        self.graph = graph
        self.dialogue_service = DialogueService(db, graph)
        self.state_service = state_service
        self.message_sender = MessageSender(bot, self.dialogue_service, state_service)
        self.admin_reporter = AdminReporter(bot, db)
        self.logger = MessageLogger(self.dialogue_service)
    
    async def handle_callback(self, callback_query: CallbackQuery) -> None:
        """Handle button clicks."""
        if not callback_query.message or not callback_query.from_user:
            logger.error("Received callback query with missing message or user")
            return
            
        user_id = callback_query.from_user.id
        next_node_id = callback_query.data
        
        if not next_node_id:
            logger.error(f"Received callback query with empty data from user {user_id}")
            await callback_query.answer(UserMessages.ERROR_OCCURRED)
            return
        
        # Clear any waiting state
        self.state_service.clear_awaiting_state(user_id)
        
        try:
            # Log incoming callback
            self.logger.log_incoming_message(
                user_id=user_id,
                telegram_message_id=callback_query.message.message_id,
                message_type=MessageType.CALLBACK,
                content=f"Button click: {next_node_id}",
                node_id=None
            )
            
            # Process the button click
            result = self.dialogue_service.process_button_click(user_id, next_node_id)
            node = result["node"]
            is_terminal = result["is_terminal"]
            session = result["session"]
            
            # Send the appropriate message based on node type
            await self.message_sender.send_node_message(callback_query.message, user_id, node, next_node_id)
            
            # Check if this node has send_report flag or is a terminal node
            if node.send_report or is_terminal:
                logger.info(LogMessages.SENDING_REPORT_FOR_NODE.format(
                    node_id=next_node_id, 
                    send_report=node.send_report, 
                    is_terminal=is_terminal
                ))
                await self.admin_reporter.send_report(user_id, session.id)
            
            # Answer the callback query
            await callback_query.answer()
            
        except Exception as e:
            logger.error(f"Error processing callback: {e}", exc_info=True)
            await callback_query.answer(UserMessages.ERROR_OCCURRED)

class MessageProcessor:
    """Processes regular text messages from users"""
    
    def __init__(self, bot: Bot, db: Session, graph: Graph, state_service: DialogStateService):
        self.bot = bot
        self.db = db
        self.graph = graph
        self.dialogue_service = DialogueService(db, graph)
        self.state_service = state_service
        self.message_sender = MessageSender(bot, self.dialogue_service, state_service)
        self.admin_reporter = AdminReporter(bot, db)
        self.logger = MessageLogger(self.dialogue_service)
        self.message_type_detector = MessageTypeDetector()
    
    async def process_message(self, message: Message) -> None:
        """Handle regular messages."""
        if not message.from_user:
            logger.error("Received message without user information")
            return
            
        user_id = message.from_user.id
        
        # Log incoming message
        message_type = self.message_type_detector.determine_type(message)
        content = self.message_type_detector.extract_content(message)
        
        self.logger.log_incoming_message(
            user_id=user_id,
            telegram_message_id=message.message_id,
            message_type=message_type,
            content=content,
            node_id=None
        )
        
        # Check if we're waiting for an answer from this user
        current_node_id = self.state_service.get_awaiting_node(user_id)
        if current_node_id:
            await self._process_answer(message, user_id, current_node_id, content)
        else:
            await self._send_default_response(message, user_id)
    
    async def _process_answer(self, message: Message, user_id: int, current_node_id: str, answer: str) -> None:
        """Process a user's answer to a question."""
        logger.info(LogMessages.USER_WAITING_FOR_ANSWER.format(user_id=user_id, node_id=current_node_id))
        
        # Get the current node
        current_node = self.graph.nodes.get(current_node_id)
        
        if not current_node:
            logger.error(f"Node not found: {current_node_id} for user {user_id}")
            await self._send_default_response(message, user_id)
            return
            
        if current_node.type != "question":
            logger.error(f"Expected question node but got {current_node.type} for user {user_id}")
            await self._send_default_response(message, user_id)
            return
        
        # Process the user's answer to the question
        logger.info(LogMessages.PROCESSING_ANSWER.format(user_id=user_id, node_id=current_node_id))
        
        try:
            # Store the user's answer
            self.dialogue_service.log_user_answer(user_id, current_node_id, answer)
            
            # Move to the next node
            next_node_id = current_node.next_node_id
            if not next_node_id:
                logger.error(f"Question node {current_node_id} has no next_node_id")
                await self._send_default_response(message, user_id)
                return
                
            result = self.dialogue_service.process_question_answer(
                user_id, current_node_id, next_node_id, answer
            )
            
            # Clear waiting state
            self.state_service.clear_awaiting_state(user_id)
            
            # Get the next node
            node = result["node"]
            is_terminal = result["is_terminal"]
            session = result["session"]
            
            # Send the next node message
            await self.message_sender.send_node_message(message, user_id, node, next_node_id)
            
            # Check if this node has send_report flag or is a terminal node
            if node.send_report or is_terminal:
                logger.info(LogMessages.SENDING_REPORT_AFTER_QUESTION.format(
                    node_id=next_node_id, 
                    send_report=node.send_report, 
                    is_terminal=is_terminal
                ))
                await self.admin_reporter.send_report(user_id, session.id)
                
        except Exception as e:
            logger.error(f"Error processing question answer: {e}", exc_info=True)
            await message.answer(UserMessages.ERROR_OCCURRED)
    
    async def _send_default_response(self, message: Message, user_id: int) -> None:
        """Send default response when not waiting for an answer."""
        try:
            response = UserMessages.DEFAULT_RESPONSE
            sent_message = await message.answer(response)
            
            # Log outgoing message
            self.logger.log_outgoing_message(
                user_id=user_id,
                telegram_message_id=sent_message.message_id,
                message_type=MessageType.TEXT,
                content=response,
                node_id=None
            )
        except Exception as e:
            logger.error(f"Error sending default response: {e}", exc_info=True)

class BotHandlers:
    """Main class that registers and coordinates all handlers"""
    
    def __init__(self, bot: Bot, dp: Dispatcher, db: Session, graph: Graph):
        self.bot = bot
        self.dp = dp
        self.db = db
        self.graph = graph
        
        # Create services
        self.dialogue_service = DialogueService(db, graph)
        self.limit_service = LimitService(db)
        self.state_service = DialogStateService()
        
        # Create handlers
        self.command_handler = CommandHandler(bot, db, graph, self.limit_service, self.dialogue_service, self.state_service)
        self.callback_handler = CallbackHandler(bot, db, graph, self.state_service)
        self.message_processor = MessageProcessor(bot, db, graph, self.state_service)
        
        # Log the admin chat IDs at startup
        logger.info(f"Initialized bot with admin chat IDs: {settings.admin_chat_ids_list}")
        
        self._register_handlers()
    
    def _register_handlers(self):
        """Register message and callback handlers."""
        # Command handlers
        self.dp.message.register(self.command_handler.handle_start, CommandStart())
        self.dp.message.register(self.command_handler.handle_help, Command(commands=["help"]))
        
        # Callback query handler for buttons
        self.dp.callback_query.register(self.callback_handler.handle_callback)
        
        # Default message handler
        self.dp.message.register(self.message_processor.process_message)