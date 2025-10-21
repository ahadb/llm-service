"""Database setup with psycopg2 connection pool."""

from contextlib import contextmanager
from typing import Generator
import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor

from app.config import settings


class Database:
    """Database connection pool manager."""
    
    def __init__(self):
        """Initialize connection pool."""
        self.connection_pool = None
        self._initialize_pool()
    
    def _initialize_pool(self):
        """Create the connection pool."""
        try:
            self.connection_pool = psycopg2.pool.ThreadedConnectionPool(
                minconn=1,
                maxconn=20,
                dsn=settings.database_url
            )
            print("Database connection pool created successfully")
        except Exception as e:
            print(f"Error creating connection pool: {e}")
            raise
    
    def get_connection(self):
        """Get a connection from the pool."""
        if self.connection_pool:
            return self.connection_pool.getconn()
        raise Exception("Connection pool not initialized")
    
    def return_connection(self, connection):
        """Return a connection to the pool."""
        if self.connection_pool:
            self.connection_pool.putconn(connection)
    
    def close_all_connections(self):
        """Close all connections in the pool."""
        if self.connection_pool:
            self.connection_pool.closeall()


# Global database instance
db = Database()


@contextmanager
def get_db() -> Generator:
    """
    Dependency for getting database connections.
    
    Yields a connection with RealDictCursor for dict-like row access.
    Automatically commits on success or rolls back on error.
    """
    connection = db.get_connection()
    try:
        yield connection
        connection.commit()
    except Exception as e:
        connection.rollback()
        raise e
    finally:
        db.return_connection(connection)


def execute_query(connection, query: str, params: tuple = None, fetch: bool = True):
    """
    Execute a SQL query.
    
    Args:
        connection: Database connection
        query: SQL query string
        params: Query parameters (optional)
        fetch: Whether to fetch results (default: True)
        
    Returns:
        Query results as list of dicts (if fetch=True), or None
    """
    with connection.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(query, params)
        if fetch:
            return cursor.fetchall()
        return None


def execute_one(connection, query: str, params: tuple = None):
    """
    Execute a SQL query and fetch one result.
    
    Args:
        connection: Database connection
        query: SQL query string
        params: Query parameters (optional)
        
    Returns:
        Single row as dict, or None if no results
    """
    with connection.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(query, params)
        return cursor.fetchone()
