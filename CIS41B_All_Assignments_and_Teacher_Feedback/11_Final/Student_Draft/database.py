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
        # without a duplicate-key error. See the SQLite source in README.txt.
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
    """Return an action or None; the server reports SQLite errors to its client."""
    # SqliteDB.py, search_planet(): query an opcode instead of a planet name,
    # and return the selected value rather than printing the row.
    # A connection per call keeps each handler's SQLite work on its own thread.
    connection = sqlite3.connect(DATABASE)
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT action FROM commands WHERE opcode = ?", (opcode,)
        )
        row = cursor.fetchone()
        return row[0] if row is not None else None
    finally:
        connection.close()


if __name__ == "__main__":
    if setup_database():
        print("Database ready: eight robot commands.")
