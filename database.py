import sqlite3

def enable_connection():
    connection = sqlite3.connect("campaign_insights.db")
    connection.execute("PRAGMA foreign_keys = 1")
    return connection


def create_tables():
    connection = enable_connection()
    cursor = connection.cursor()


    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
        product_id TEXT PRIMARY KEY NOT NULL,
        product_name TEXT NOT NULL,
        category TEXT ,
        form TEXT ,
        active_ingredient   TEXT,
        launch_date TEXT )
        """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS campaigns (
        campaign_id TEXT PRIMARY KEY NOT NULL,
        product_id TEXT NOT NULL,
        campaign_name TEXT NOT NULL,
        start_date TEXT ,
        end_date TEXT ,
        budget_eur REAL ,
        target_age TEXT ,
        FOREIGN KEY (product_id)
            REFERENCES products(product_id)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS posts (
        post_id TEXT PRIMARY KEY NOT NULL,
        campaign_id TEXT NOT NULL,
        platform TEXT,
        published_at TEXT,
        impressions INTEGER,
        likes INTEGER,
        FOREIGN KEY (campaign_id)
            REFERENCES campaigns(campaign_id)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS comments (
        comment_id TEXT PRIMARY KEY NOT NULL,
        post_id TEXT ,
        source_post_id TEXT,
        author_handle TEXT,
        created_at TEXT,
        edited_at TEXT,
        comment_text TEXT,
        likes INTEGER,
        FOREIGN KEY (post_id)
            REFERENCES posts(post_id)
    )
    """)

    connection.commit()
    print("All tables created successfully.")
    connection.close()




