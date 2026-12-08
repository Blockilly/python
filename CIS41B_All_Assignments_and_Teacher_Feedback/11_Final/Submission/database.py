"""CIS 41B Final - robot command database. Dongren Shi."""

import os
import sqlite3


DATABASE = os.path.join(os.path.dirname(__file__), "robot.db")
COMMANDS = [
    ("000", "Stop"),
    ("001", "Power On"),
    ("010", "Move Forward"),
    ("011", "Move Backward"),
    ("100", "Turn Left"),
    ("101", "Turn Right"),
    ("110", "Raise Arm"),
    ("111", "Lower Arm"),
]


def setup_database():
    """Create the table and save the eight commands; report setup failures."""
    connection = None
    try:
        connection = sqlite3.connect(DATABASE)
        cursor = connection.cursor()
        # SQL.ipynb, "Making a Table" and "Adding Rows": keep the table/
        # parameterized insert pattern, replacing students with robot commands.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS commands (
                opcode TEXT PRIMARY KEY,
                action TEXT NOT NULL
            )
        """)
        # OR REPLACE is an addition: rerunning setup restores these eight pairs
        # instead of stopping on a duplicate-primary-key error. SQLite's REPLACE
        # conflict rule: https://www.sqlite.org/lang_conflict.html
        cursor.executemany(
            "INSERT OR REPLACE INTO commands (opcode, action) VALUES (?, ?)",
            COMMANDS,
        )
        connection.commit()
        return True
    except sqlite3.Error as error:
        print(f"Database setup failed: {error}")
        return False
    finally:
        if connection is not None:
            connection.close()


def get_action_for_opcode(opcode):
    """Return the action for an opcode, or None if it is unknown or unreadable."""
    # SqliteDB.py, search_planet(): query an opcode instead of a planet name,
    # return the selected value instead of printing the row, and keep its
    # except sqlite3.Error so a database problem does not crash the server.
    # A connection per call keeps each client thread's SQLite work separate.
    connection = None
    try:
        connection = sqlite3.connect(DATABASE)
        cursor = connection.cursor()
        cursor.execute(
            "SELECT action FROM commands WHERE opcode = ?", (opcode,)
        )
        row = cursor.fetchone()
        return row[0] if row is not None else None
    except sqlite3.Error as error:
        print(f"Database error: {error}")
        return None
    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    if setup_database():
        print("Database ready: eight robot commands.")
