
import os
import sqlite3

DATABASE = os.path.join(os.path.dirname(__file__) or ".", "prepmate.db")


def get_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def add_column(cursor, table, column, definition):
    columns = {row[1] for row in cursor.execute(f"PRAGMA table_info({table})")}
    if column not in columns:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    # Store student information
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            target_company TEXT,
            skill_level TEXT
        )
    """)
    add_column(cursor, "students", "preferred_language", "TEXT")
    add_column(cursor, "students", "placement_goal", "TEXT")
    add_column(cursor, "students", "interview_date", "TEXT")
    add_column(cursor, "students", "created_at", "TEXT")

    # Store practice session performance
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            topic TEXT,
            question TEXT,
            answer TEXT,
            score INTEGER,
            feedback TEXT,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)
    add_column(cursor, "sessions", "difficulty", "TEXT")
    add_column(cursor, "sessions", "created_at", "TEXT")

    # Store student feedback and preferences
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            comments TEXT,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)
    add_column(cursor, "feedback", "category", "TEXT")
    add_column(cursor, "feedback", "created_at", "TEXT")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS study_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            plan TEXT,
            created_at TEXT,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            role TEXT,
            message TEXT,
            created_at TEXT,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)

    conn.commit()
    conn.close()

    print("PrepMate AI database created successfully!")


if __name__ == "__main__":
    create_tables()
