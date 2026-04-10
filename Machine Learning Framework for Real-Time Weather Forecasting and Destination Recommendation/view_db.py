import sqlite3

# Connect to the database
conn = sqlite3.connect('weather.db')
cursor = conn.cursor()

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()

print("=" * 50)
print("TABLES IN weather.db:")
print("=" * 50)
for table in tables:
    print(f"\n📊 Table: {table[0]}")
    print("-" * 50)
    
    # Get column info
    cursor.execute(f"PRAGMA table_info({table[0]})")
    columns = cursor.fetchall()
    print("Columns:", [col[1] for col in columns])
    
    # Get row count
    cursor.execute(f"SELECT COUNT(*) FROM {table[0]}")
    count = cursor.fetchone()[0]
    print(f"Total rows: {count}")
    
    # Show first 10 rows
    cursor.execute(f"SELECT * FROM {table[0]} LIMIT 10")
    rows = cursor.fetchall()
    
    if rows:
        print("\nFirst 10 rows:")
        col_names = [col[1] for col in columns]
        print(" | ".join(col_names))
        print("-" * 50)
        for row in rows:
            print(" | ".join(str(item) for item in row))
    print("\n")

conn.close()
