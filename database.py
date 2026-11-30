import sqlite3
connection = sqlite3.connect("campaign_insights.db")
cursor = connection.cursor()
cursor.execute("PRAGMA foreign_keys = ON")

cursor.execute("""
CREATE TABLE IF NOT EXISTS products (
    product_id INTEGER PRIMARY KEY,
    product_name TEXT NOT NULL,
    active_ingredient   TEXT)
    """)

cursor.execute("""
CREATE TABLE IF NOT EXISTS campaigns (
    campaign_id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL,
    campaign_name TEXT NOT NULL,
    FOREIGN KEY (product_id)
        REFERENCES products(product_id)
    )
""")
cursor.execute("""
    CREATE TABLE IF NOT EXISTS posts (
        post_id INTEGER PRIMARY KEY,
        campaign_id INTEGER NOT NULL,
        post_text TEXT,
        FOREIGN KEY (campaign_id)
            REFERENCES campaigns(campaign_id)
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS comments (
        comment_id INTEGER PRIMARY KEY,
        post_id INTEGER NOT NULL,
        comment_text TEXT,
        edited_at TEXT,
        FOREIGN KEY (post_id)
            REFERENCES posts(post_id)
    )
""")

connection.commit()
print("All tables created successfully.")

connection.close()