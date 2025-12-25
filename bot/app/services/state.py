from typing import Dict, Optional
import time
import logging

logger = logging.getLogger(__name__)

class DialogStateService:
    """Service for managing user dialog states"""
    
    # Singleton pattern
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DialogStateService, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance
    
    def _initialize(self):
        """Initialize the state service"""
        # Dictionary to track which users are waiting for question answers
        # Format: {user_id: {"node_id": current_node_id, "timestamp": time.time()}}
        self._awaiting_response = {}
        
        # Time in seconds after which a state is considered stale (30 minutes)
        self._state_timeout = 30 * 60
    
    def set_awaiting_response(self, user_id: int, node_id: str):
        """Set that a user is waiting for a response to a specific node"""
        self._awaiting_response[user_id] = {
            "node_id": node_id,
            "timestamp": time.time()
        }
        
        # Clean up old states periodically
        if len(self._awaiting_response) % 10 == 0:  # Every 10 new states
            self._cleanup_old_states()
    
    def get_awaiting_node(self, user_id: int) -> Optional[str]:
        """Get the node ID that a user is waiting to respond to, if any"""
        if user_id in self._awaiting_response:
            return self._awaiting_response[user_id]["node_id"]
        return None
    
    def clear_awaiting_state(self, user_id: int):
        """Clear the awaiting state for a user"""
        if user_id in self._awaiting_response:
            del self._awaiting_response[user_id]
    
    def _cleanup_old_states(self):
        """Remove stale states to prevent memory leaks"""
        current_time = time.time()
        stale_users = []
        
        for user_id, state in self._awaiting_response.items():
            if current_time - state["timestamp"] > self._state_timeout:
                stale_users.append(user_id)
        
        for user_id in stale_users:
            logger.info(f"Cleaning up stale state for user {user_id}")
            del self._awaiting_response[user_id]