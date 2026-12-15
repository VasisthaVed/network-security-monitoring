#!/usr/bin/env python3
"""
Database Management Utility Script
Provides comprehensive database management operations including:
- Schema validation and creation
- Migration management
- Health checks and monitoring
- Backup and restore operations
- Data seeding and cleanup
"""
import sys
import os
import logging
import asyncio
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import subprocess
import json

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent.parent))

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('db_manager.log')
    ]
)
logger = logging.getLogger(__name__)

from sqlalchemy import text, inspect
from sqlalchemy.exc import SQLAlchemyError
from alembic.config import Config
from alembic import command
from alembic.script import ScriptDirectory
from alembic.runtime.migration import MigrationContext

from app.db.session import (
    engine, SessionLocal, check_database_health, 
    check_database_connectivity, wait_for_database,
    get_connection_stats
)
from app.models import Base
from app.utils.config import settings


class DatabaseManager:
    """Comprehensive database management operations."""
    
    def __init__(self):
        self.script_dir = Path(__file__).parent.parent
        self.alembic_cfg = Config(str(self.script_dir / "alembic.ini"))
        self.alembic_cfg.set_main_option("script_location", str(self.script_dir / "alembic"))
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform comprehensive database health check."""
        logger.info("Performing database health check...")
        
        try:
            health_info = await check_database_health()
            connection_stats = get_connection_stats()
            
            result = {
                "timestamp": datetime.utcnow().isoformat(),
                "health": health_info,
                "connection_stats": connection_stats,
                "overall_status": health_info.get("status", "unknown")
            }
            
            logger.info(f"Health check completed - Status: {result['overall_status']}")
            return result
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "health": {"status": "error", "error": str(e)},
                "connection_stats": {},
                "overall_status": "error"
            }
    
    def validate_schema(self) -> Dict[str, Any]:
        """Validate database schema against expected structure."""
        logger.info("Validating database schema...")
        
        try:
            inspector = inspect(engine)
            existing_tables = inspector.get_table_names()
            
            # Expected tables from our models
            expected_tables = []
            for table in Base.metadata.tables.values():
                expected_tables.append(table.name)
            
            missing_tables = set(expected_tables) - set(existing_tables)
            extra_tables = set(existing_tables) - set(expected_tables)
            
            validation_result = {
                "status": "valid" if not missing_tables else "invalid",
                "expected_tables": expected_tables,
                "existing_tables": existing_tables,
                "missing_tables": list(missing_tables),
                "extra_tables": list(extra_tables),
                "table_details": {}
            }
            
            # Validate each expected table structure
            for table_name in expected_tables:
                if table_name in existing_tables:
                    columns = inspector.get_columns(table_name)
                    indexes = inspector.get_indexes(table_name)
                    
                    validation_result["table_details"][table_name] = {
                        "columns": len(columns),
                        "indexes": len(indexes),
                        "column_names": [col["name"] for col in columns]
                    }
            
            if missing_tables:
                logger.warning(f"Missing tables: {missing_tables}")
            if extra_tables:
                logger.info(f"Extra tables found: {extra_tables}")
            
            logger.info(f"Schema validation completed - Status: {validation_result['status']}")
            return validation_result
            
        except Exception as e:
            logger.error(f"Schema validation failed: {e}")
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def get_migration_status(self) -> Dict[str, Any]:
        """Get current migration status and available migrations."""
        logger.info("Checking migration status...")
        
        try:
            # Get current revision
            with engine.connect() as connection:
                context = MigrationContext.configure(connection)
                current_rev = context.get_current_revision()
            
            # Get available migrations
            script = ScriptDirectory.from_config(self.alembic_cfg)
            revisions = list(script.walk_revisions())
            
            migration_info = {
                "current_revision": current_rev,
                "total_migrations": len(revisions),
                "migrations": [],
                "pending_migrations": [],
                "status": "up_to_date"
            }
            
            # Process migration history
            for rev in revisions:
                migration_info["migrations"].append({
                    "revision": rev.revision,
                    "down_revision": rev.down_revision,
                    "description": rev.doc,
                    "is_current": rev.revision == current_rev
                })
            
            # Check for pending migrations
            head_rev = script.get_current_head()
            if current_rev != head_rev:
                migration_info["status"] = "pending_migrations"
                migration_info["head_revision"] = head_rev
            
            logger.info(f"Migration status: {migration_info['status']}")
            return migration_info
            
        except Exception as e:
            logger.error(f"Failed to get migration status: {e}")
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def create_migration(self, message: str, autogenerate: bool = True) -> bool:
        """Create a new migration."""
        logger.info(f"Creating migration: {message}")
        
        try:
            if autogenerate:
                command.revision(self.alembic_cfg, autogenerate=True, message=message)
            else:
                command.revision(self.alembic_cfg, message=message)
            
            logger.info("Migration created successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create migration: {e}")
            return False
    
    def run_migrations(self, target: str = "head") -> bool:
        """Run migrations to specified target."""
        logger.info(f"Running migrations to: {target}")
        
        try:
            command.upgrade(self.alembic_cfg, target)
            logger.info("Migrations completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Migration failed: {e}")
            return False
    
    def rollback_migration(self, target: str) -> bool:
        """Rollback migrations to specified target."""
        logger.info(f"Rolling back migrations to: {target}")
        
        try:
            command.downgrade(self.alembic_cfg, target)
            logger.info("Rollback completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Rollback failed: {e}")
            return False
    
    def create_backup(self, backup_path: Optional[str] = None) -> str:
        """Create database backup using pg_dump."""
        if not backup_path:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            backup_path = f"backup_{settings.POSTGRES_DB}_{timestamp}.sql"
        
        logger.info(f"Creating database backup: {backup_path}")
        
        try:
            # Build pg_dump command
            cmd = [
                "pg_dump",
                "-h", settings.POSTGRES_SERVER,
                "-p", str(settings.POSTGRES_PORT),
                "-U", settings.POSTGRES_USER,
                "-d", settings.POSTGRES_DB,
                "-f", backup_path,
                "--verbose",
                "--no-password"
            ]
            
            # Set password via environment variable
            env = os.environ.copy()
            env["PGPASSWORD"] = settings.POSTGRES_PASSWORD.get_secret_value()
            
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info(f"Backup created successfully: {backup_path}")
                return backup_path
            else:
                logger.error(f"Backup failed: {result.stderr}")
                return ""
                
        except Exception as e:
            logger.error(f"Backup creation failed: {e}")
            return ""
    
    def restore_backup(self, backup_path: str) -> bool:
        """Restore database from backup using psql."""
        logger.info(f"Restoring database from backup: {backup_path}")
        
        try:
            if not os.path.exists(backup_path):
                logger.error(f"Backup file not found: {backup_path}")
                return False
            
            # Build psql command
            cmd = [
                "psql",
                "-h", settings.POSTGRES_SERVER,
                "-p", str(settings.POSTGRES_PORT),
                "-U", settings.POSTGRES_USER,
                "-d", settings.POSTGRES_DB,
                "-f", backup_path,
                "--no-password"
            ]
            
            # Set password via environment variable
            env = os.environ.copy()
            env["PGPASSWORD"] = settings.POSTGRES_PASSWORD.get_secret_value()
            
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info("Database restored successfully")
                return True
            else:
                logger.error(f"Restore failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Restore failed: {e}")
            return False
    
    def reset_database(self, confirm: bool = False) -> bool:
        """Reset database by dropping and recreating all tables."""
        if not confirm:
            logger.error("Database reset requires explicit confirmation")
            return False
        
        logger.warning("Resetting database - ALL DATA WILL BE LOST!")
        
        try:
            # Drop all tables
            Base.metadata.drop_all(bind=engine)
            logger.info("All tables dropped")
            
            # Recreate tables
            Base.metadata.create_all(bind=engine)
            logger.info("Tables recreated")
            
            # Reset Alembic version table
            with engine.connect() as conn:
                conn.execute(text("DROP TABLE IF EXISTS alembic_version"))
                conn.commit()
            
            logger.info("Database reset completed")
            return True
            
        except Exception as e:
            logger.error(f"Database reset failed: {e}")
            return False


async def main():
    """Main CLI interface for database management."""
    parser = argparse.ArgumentParser(description="Database Management Utility")
    parser.add_argument("command", choices=[
        "health", "validate", "migrations", "create-migration", 
        "migrate", "rollback", "backup", "restore", "reset"
    ], help="Command to execute")
    
    parser.add_argument("--message", "-m", help="Migration message")
    parser.add_argument("--target", "-t", default="head", help="Migration target")
    parser.add_argument("--file", "-f", help="Backup/restore file path")
    parser.add_argument("--confirm", action="store_true", help="Confirm destructive operations")
    parser.add_argument("--json", action="store_true", help="Output in JSON format")
    
    args = parser.parse_args()
    
    db_manager = DatabaseManager()
    
    try:
        if args.command == "health":
            result = await db_manager.health_check()
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                print(f"Database Health Status: {result['overall_status']}")
                if result['health'].get('errors'):
                    print("Errors:", result['health']['errors'])
                if result['health'].get('warnings'):
                    print("Warnings:", result['health']['warnings'])
        
        elif args.command == "validate":
            result = db_manager.validate_schema()
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                print(f"Schema Validation: {result['status']}")
                if result.get('missing_tables'):
                    print(f"Missing tables: {result['missing_tables']}")
        
        elif args.command == "migrations":
            result = db_manager.get_migration_status()
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                print(f"Migration Status: {result['status']}")
                print(f"Current Revision: {result['current_revision']}")
                print(f"Total Migrations: {result['total_migrations']}")
        
        elif args.command == "create-migration":
            if not args.message:
                print("Error: Migration message is required")
                sys.exit(1)
            success = db_manager.create_migration(args.message)
            print("Migration created successfully" if success else "Migration creation failed")
        
        elif args.command == "migrate":
            success = db_manager.run_migrations(args.target)
            print("Migrations completed successfully" if success else "Migration failed")
        
        elif args.command == "rollback":
            success = db_manager.rollback_migration(args.target)
            print("Rollback completed successfully" if success else "Rollback failed")
        
        elif args.command == "backup":
            backup_path = db_manager.create_backup(args.file)
            if backup_path:
                print(f"Backup created: {backup_path}")
            else:
                print("Backup failed")
        
        elif args.command == "restore":
            if not args.file:
                print("Error: Backup file path is required")
                sys.exit(1)
            success = db_manager.restore_backup(args.file)
            print("Restore completed successfully" if success else "Restore failed")
        
        elif args.command == "reset":
            success = db_manager.reset_database(args.confirm)
            print("Database reset completed" if success else "Database reset failed")
    
    except Exception as e:
        logger.error(f"Command execution failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())