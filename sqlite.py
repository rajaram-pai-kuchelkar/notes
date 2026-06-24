import sqlite3

# Connect to your existing database
conn = sqlite3.connect("notes.db")
cursor = conn.cursor()

try:
    # SQL command to add the column with a default value for existing notes
    cursor.execute(
        "ALTER TABLE notes ADD COLUMN created_at DATETIME DEFAULT CURRENT_TIMESTAMP;"
    )
    conn.commit()
    print("Success: 'created_at' column added to your database!")
except sqlite3.OperationalError as e:
    print(f"Error: {e}")
    print("Note: The column might already exist, or the database file wasn't found.")
finally:
    conn.close()