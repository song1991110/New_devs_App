import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import NullPool
import logging
from ..config import settings

logger = logging.getLogger(__name__)

class DatabasePool:
    def __init__(self):
        self.engine = None
        self.session_factory = None
        
    async def initialize(self):
        """Initialize database connection pool"""
        try:
            # Prefer an explicit database_url from settings. If it's a regular
            # sqlalchemy/postgres URL (postgresql://...), convert it to the
            # asyncpg dialect (postgresql+asyncpg://...). If the legacy
            # supabase_* settings are present, fall back to building from them.
            raw_db_url = getattr(settings, 'database_url', None)
            if raw_db_url:
                if raw_db_url.startswith('postgresql+asyncpg://'):
                    database_url = raw_db_url
                elif raw_db_url.startswith('postgresql://'):
                    database_url = raw_db_url.replace('postgresql://', 'postgresql+asyncpg://', 1)
                else:
                    # Unknown scheme; try to use as-is
                    database_url = raw_db_url
            else:
                # Legacy fallback to individual supabase_* settings
                database_url = f"postgresql+asyncpg://{settings.supabase_db_user}:{settings.supabase_db_password}@{settings.supabase_db_host}:{settings.supabase_db_port}/{settings.supabase_db_name}"
            
            # Use NullPool for asyncio engines to avoid synchronous QueuePool
            # which is incompatible with async engines.
            self.engine = create_async_engine(
                database_url,
                poolclass=NullPool,
                pool_pre_ping=True,  # Validate connections
                pool_recycle=3600,  # Recycle connections every hour
                echo=False  # Set to True for SQL debugging
            )
            
            self.session_factory = async_sessionmaker(
                bind=self.engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            logger.info("✅ Database connection pool initialized")
            
        except Exception as e:
            logger.error(f"❌ Database pool initialization failed: {e}")
            self.engine = None
            self.session_factory = None
    
    async def close(self):
        """Close database connections"""
        if self.engine:
            await self.engine.dispose()
    
    def get_session(self) -> AsyncSession:
        """Return an AsyncSession instance (async context manager).

        Note: this is a synchronous method that returns the AsyncSession
        object produced by the async_sessionmaker. Callers should use:

            async with db_pool.get_session() as session:
                ...

        """
        if not self.session_factory:
            raise Exception("Database pool not initialized")
        return self.session_factory()

# Global database pool instance
db_pool = DatabasePool()

async def get_db_session() -> AsyncSession:
    """Dependency to get database session"""
    async with db_pool.get_session() as session:
        yield session
