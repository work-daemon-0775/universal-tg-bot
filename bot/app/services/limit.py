from sqlalchemy.orm import Session
from app.db.repositories import UserRepository, SessionRepository
from app.config import settings


class LimitService:
    def __init__(self, db: Session):
        self.db = db
        self.user_repo = UserRepository()
        self.session_repo = SessionRepository()
    
    def check_daily_limit(self, telegram_user_id: int) -> bool:
        """Check if the user has exceeded their daily scenario limit."""
        user = self.user_repo.get_by_telegram_id(self.db, telegram_user_id)
        if not user:
            return False  # User doesn't exist yet, so no limit exceeded
        
        completed_sessions = self.session_repo.count_completed_sessions_today(self.db, user.id)
        return completed_sessions >= settings.DAILY_SCENARIO_LIMIT
    
    def get_remaining_runs(self, telegram_user_id: int) -> int:
        """Get the number of remaining runs for the user today."""
        user = self.user_repo.get_by_telegram_id(self.db, telegram_user_id)
        if not user:
            return settings.DAILY_SCENARIO_LIMIT
        
        completed_sessions = self.session_repo.count_completed_sessions_today(self.db, user.id)
        return max(0, settings.DAILY_SCENARIO_LIMIT - completed_sessions)