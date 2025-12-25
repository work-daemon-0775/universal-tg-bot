class MessageDirection:
    INCOMING = "incoming"
    OUTGOING = "outgoing"

class MessageType:
    TEXT = "text"
    PHOTO = "photo"
    DOCUMENT = "document"
    VOICE = "voice"
    VIDEO = "video"
    AUDIO = "audio"
    STICKER = "sticker"
    LOCATION = "location"
    CONTACT = "contact"
    CALLBACK = "callback"
    UNKNOWN = "unknown"

class UserMessages:
    DAILY_LIMIT_REACHED = "You've reached your daily limit of {limit} conversations. Please try again tomorrow."
    ERROR_OCCURRED = "An error occurred. Please try again."
    DEFAULT_RESPONSE = "Please use the buttons below to navigate through the conversation, or use /start to begin a new one."
    HELP_TEXT = """
This bot guides you through an interactive dialogue.

Use the buttons below messages to navigate through the conversation, 
or type your answers to questions when prompted.

Commands:
/start - Start a new conversation
/help - Show this help message
"""

class LogMessages:
    USER_WAITING_FOR_ANSWER = "User {user_id} is waiting for answer on node {node_id}"
    PROCESSING_ANSWER = "Processing answer from user {user_id} for question node {node_id}"
    SENDING_ADMIN_REPORT = "Sending admin report for session ID: {session_id}"
    ADMIN_CHAT_IDS = "Admin chat IDs: {admin_ids}"
    NO_ADMIN_CHAT_IDS = "No admin chat IDs configured. Skipping admin notifications."
    USER_NOT_FOUND = "User with telegram_id {user_id} not found in database"
    GENERATED_REPORT_FILE = "Generated report file: {filename}"
    FAILED_TO_GENERATE_REPORT = "Failed to generate report file"
    SENDING_REPORT_TO_ADMIN = "Attempting to send report to admin: {admin_id}"
    REPORT_SENT_TO_ADMIN = "Report successfully sent to admin: {admin_id}"
    FAILED_TO_SEND_REPORT = "Failed to send report to admin {admin_id}: {error}"
    REPORT_GENERATION_ERROR = "Error generating report: {error}"
    SENDING_REPORT_FOR_NODE = "Sending report for node {node_id} (send_report: {send_report}, is_terminal: {is_terminal})"
    SENDING_REPORT_AFTER_QUESTION = "Sending report for node {node_id} after question (send_report: {send_report}, is_terminal: {is_terminal})"