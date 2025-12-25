import os
import logging
import asyncio
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode

from app.config import settings
from app.db import init_db, MigrationManager, engine
from app.db.connection import SessionLocal
from app.graph.loader import load_graph
from app.bot.handlers import BotHandlers

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    # Initialize database connection
    logger.info("Initializing database connection...")
    if not init_db():
        logger.error("Failed to initialize database connection")
        raise SystemExit("Cannot continue without database connection")
    
    # Run database migrations
    logger.info("Running database migrations...")
    migration_manager = MigrationManager(engine)
    try:
        migration_manager.run_migrations()
        logger.info("Database migrations completed successfully")
    except Exception as e:
        logger.error(f"Failed to run database migrations: {e}")
        raise SystemExit("Cannot continue without proper database setup")
    
    # Create database session
    db = SessionLocal()
    
    try:
        # Load dialogue graph
        graph_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "graph.yaml")
        if not os.path.exists(graph_path):
            logger.error(f"Graph file not found: {graph_path}")
            raise SystemExit(f"Cannot continue without graph file: {graph_path}")
        
        try:
            graph = load_graph(graph_path)
            logger.info(f"Loaded graph with {len(graph.nodes)} nodes")
        except Exception as e:
            logger.error(f"Failed to load graph: {e}")
            raise SystemExit("Cannot continue with invalid graph configuration")
        
        # Initialize bot and dispatcher
        bot = Bot(token=settings.TELEGRAM_BOT_TOKEN, parse_mode=ParseMode.HTML)
        dp = Dispatcher()
        
        # Initialize handlers
        handlers = BotHandlers(bot, dp, db, graph)
        
        # Start polling
        logger.info("Starting bot...")
        await dp.start_polling(bot)
        
    except Exception as e:
        logger.error(f"Error starting bot: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())