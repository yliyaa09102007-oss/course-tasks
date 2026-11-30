"""Module for managing PostgreSQL connection and generic query execution."""

from typing import Any

import psycopg2
from psycopg2.extensions import connection as PgConnection 
from psycopg2.extras import RealDictCursor, execute_values 


class DataBaseManager:
    """Handles database connection, transactions, and generic query execution."""
 
    def __init__(self, db_config: dict[str, Any]) -> None:
        """Initializes the db manager with connection params. 

        Args:
            db_config: Dictionary that contains host, port, db name, user and password.
        """
        self.db_config = db_config
        self.conn: PgConnection | None = None 

    def __enter__(self) -> "DataBaseManager":
        """Opens a db connection when entering the context manager."""
        self.conn = psycopg2.connect(**self.db_config)
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Closes a db connection when exiting the context manager.

        Args:
            exc_type: Class of an exception if something failed inside 'with ...', or None.
            exc_val: Exception instance containing error message, or None. 
            exc_tb: Traceback information about where the exception happened. 
        """
        if self.conn:
            if exc_type is not None:
                self.conn.rollback()
            self.conn.close()

    def execute(self, sql: str) -> None:
        """Execute a SQL statement (DDL or DML) and commit.

        Args:
            sql: SQL query string to execute.

        Raises:
            RuntimeError: If the database connection is not established. 
        """
        if not self.conn:
            raise RuntimeError("Database connection is not open.") 
 
        with self.conn.cursor() as cursor:
            cursor.execute(sql) 
        self.conn.commit() 

    def execute_batch( 
        self,
        query: str,
        records: list[tuple[Any, ...]],
        page_size: int = 5000,
    ) -> None: 
        """Batch insert records into the db using execute_values. 

        Args:
            query: Parameterized INSERT query string with %s placeholder.
            records: List of tuples representing rows to insert.
            page_size: Number of rows per batch INSERT statement.

        Raises:
            RuntimeError: If the database connection is not established.
        """
        if not self.conn:
            raise RuntimeError("Database connection is not open.")

        if not records:
            return

        with self.conn.cursor() as cursor:
            execute_values(cursor, query, records, page_size=page_size)
        self.conn.commit()

    def fetch_query(self, sql: str) -> list[dict[str, Any]]:
        """Execute an analytical SELECT SQL query and return rows as dictionaries.

        Args:
            sql: SQL SELECT query string.

        Returns:
            A list of dictionaries where keys correspond to column names.

        Raises:
            RuntimeError: If the database connection is not established.
        """
        if not self.conn:
            raise RuntimeError("Database connection is not open.")

        with self.conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(sql)
            results = cursor.fetchall()

        return [dict(row) for row in results]