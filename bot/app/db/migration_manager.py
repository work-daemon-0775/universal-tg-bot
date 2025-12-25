import os
import logging
import re
from sqlalchemy import text, inspect
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

logger = logging.getLogger(__name__)

class MigrationManager:
    """Handles database migrations using versioned SQL scripts."""
    
    def __init__(self, engine):
        """Initialize the migration manager.
        
        Args:
            engine: SQLAlchemy engine instance
        """
        self.engine = engine
        self.migrations_dir = os.path.join(os.path.dirname(__file__), "migrations")
    
    def run_migrations(self):
        """Run all pending migration scripts in the migrations directory."""
        logger.info("Running database migrations...")
        
        try:
            # Check if migrations directory exists
            if not os.path.exists(self.migrations_dir):
                logger.warning(f"Migrations directory not found: {self.migrations_dir}")
                return
            
            # Ensure schema_migrations table exists
            self._ensure_migration_table()
            
            # Get applied migrations
            applied_migrations = self._get_applied_migrations()
            logger.info(f"Found {len(applied_migrations)} previously applied migrations")
            
            # Get all migration files
            migration_files = [f for f in os.listdir(self.migrations_dir) if f.endswith('.sql')]
            # Sort by version number (extract from filename)
            migration_files.sort(key=lambda f: self._extract_version(f))
            
            if not migration_files:
                logger.warning("No migration files found")
                return
            
            # Execute each pending migration file
            for migration_file in migration_files:
                version = self._extract_version(migration_file)
                if version in applied_migrations:
                    logger.info(f"Skipping already applied migration: {migration_file}")
                    continue
                
                self._execute_migration_file(migration_file, version)
                
            logger.info("All migrations completed successfully")
            
        except Exception as e:
            logger.error(f"Error running migrations: {e}")
            raise
    
    def _ensure_migration_table(self):
        """Ensure the schema_migrations table exists."""
        with self.engine.begin() as conn:
            # Check if schema_migrations table exists
            inspector = inspect(self.engine)
            if 'schema_migrations' not in inspector.get_table_names():
                logger.info("Creating schema_migrations table")
                conn.execute(text("""
                    CREATE TABLE schema_migrations (
                        version VARCHAR(50) PRIMARY KEY,
                        applied_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
                    )
                """))
    
    def _get_applied_migrations(self):
        """Get list of already applied migrations."""
        with self.engine.begin() as conn:
            result = conn.execute(text("SELECT version FROM schema_migrations"))
            return {row[0] for row in result}
    
    def _extract_version(self, filename):
        """Extract version number from filename.
        
        Args:
            filename: Migration filename (e.g. '001_initial_schema.sql')
            
        Returns:
            Version string (e.g. '001_initial_schema')
        """
        match = re.match(r'^(\d+_[^.]+)', filename)
        if match:
            return match.group(1)
        return filename.rsplit('.', 1)[0]  # Fallback: remove extension
    
    def _execute_migration_file(self, filename, version):
        """Execute a single migration file.
        
        Args:
            filename: Name of the migration file
            version: Migration version
        """
        file_path = os.path.join(self.migrations_dir, filename)
        logger.info(f"Executing migration: {filename}")
        
        try:
            # Read the SQL script
            with open(file_path, 'r') as f:
                sql_script = f.read()
            
            # Execute the script in a transaction
            with self.engine.begin() as conn:
                conn.execute(text(sql_script))
                
                # Record the migration if it's not already recorded
                # This is important for the initial migration which might create and populate
                # the schema_migrations table itself
                try:
                    conn.execute(
                        text("INSERT INTO schema_migrations (version) VALUES (:version)"),
                        {"version": version}
                    )
                except IntegrityError:
                    # The migration might have already recorded itself
                    # This is normal for the initial migration
                    logger.info(f"Migration {version} already recorded in schema_migrations table")
                
            logger.info(f"Migration {filename} executed successfully")
            
        except IntegrityError as e:
            # Check if this is just a duplicate key in schema_migrations
            if "duplicate key value violates unique constraint" in str(e) and "schema_migrations_pkey" in str(e):
                logger.info(f"Migration {version} appears to be already applied")
            else:
                logger.error(f"Database integrity error executing migration {filename}: {e}")
                raise
        except SQLAlchemyError as e:
            logger.error(f"Database error executing migration {filename}: {e}")
            raise
        except Exception as e:
            logger.error(f"Error executing migration {filename}: {e}")
            raise