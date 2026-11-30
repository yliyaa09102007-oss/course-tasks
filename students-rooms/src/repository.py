"""Repository module for student and room database operations."""

from typing import Any

from src.database import DataBaseManager


class StudentRoomRepository:
    """Handles table-specific operations for rooms and students."""

    def __init__(self, db: DataBaseManager) -> None:
        """Initializes the repository with an active database manager.

        Args:
            db: DataBaseManager instance used for query execution.
        """
        self.db = db

    def clear_tables(self) -> None:
        """Truncate existing records in students and rooms tables for idempotent runs."""
        self.db.execute("TRUNCATE TABLE students, rooms RESTART IDENTITY CASCADE;")

    def insert_rooms(self, rooms: list[dict[str, Any]], page_size: int = 5000) -> None:
        """Batch insert room records into the database.

        Args:
            rooms: List of room dictionaries with 'id' and 'name' keys.
            page_size: Number of rows per batch INSERT statement.
        """
        if not rooms:
            return

        records = [(room["id"], room["name"]) for room in rooms]
        query = "INSERT INTO rooms (id, name) VALUES %s;"
        self.db.execute_batch(query, records, page_size=page_size)

    def insert_students(self, students: list[dict[str, Any]], page_size: int = 5000) -> None:
        """Batch insert student records into the database.

        Args:
            students: List of student dictionaries with 'id', 'name', 'birthday', 'room', 'sex' keys.
            page_size: Number of rows per batch INSERT statement.
        """
        if not students:
            return

        records = [
            (
                student["id"],
                student["name"],
                student["birthday"],
                student["room"],
                student["sex"],
            )
            for student in students
        ]
        query = "INSERT INTO students (id, name, birthday, room, sex) VALUES %s;"
        self.db.execute_batch(query, records, page_size=page_size)