import sqlite3
import logging
from pathlib import Path
from data_ingestion import prepare_records
from data_ingestion import compare_comment_versions, save_rejected_record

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
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS fda_reactions (
        product_id TEXT NOT NULL,
        reaction_term TEXT NOT NULL,
        ingredient TEXT NOT NULL,
        reaction_count INTEGER NOT NULL
            CHECK (reaction_count >= 0),
         fetched_at TEXT NOT NULL,
         PRIMARY KEY (product_id, reaction_term),
         FOREIGN KEY (product_id)
            REFERENCES products(product_id)
        )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS comment_classifications (
        comment_id TEXT PRIMARY KEY NOT NULL,

        topic TEXT NOT NULL CHECK (
            topic IN (
                'effect',
                'side_effect',
                'price_availability',
                'usage_question',
                'other',
                'spam'
            )
        ),

        sentiment TEXT NOT NULL CHECK (
            sentiment IN ('positive', 'neutral', 'negative')
        ),

        side_effect_flag INTEGER NOT NULL CHECK (
            side_effect_flag IN (0, 1)
        ),

        reason TEXT NOT NULL,
        classified_text TEXT NOT NULL,
        model_name TEXT NOT NULL,
        classified_at TEXT NOT NULL,

        CHECK (
            (topic = 'side_effect' AND side_effect_flag = 1)
            OR
            (topic != 'side_effect' AND side_effect_flag = 0)
        ),

        FOREIGN KEY (comment_id) REFERENCES comments(comment_id)
    )
""")

    connection.commit()
    print("All tables created successfully.")
    connection.close()

def upsert_products(connection, products):

    cursor = connection.cursor()

    cursor.executemany("""
        INSERT INTO products (
            product_id,
            product_name,
            category,
            form,
            active_ingredient,
            launch_date
        )
        VALUES (
            :product_id,
            :product_name,
            :category,
            :form,
            :active_ingredient,
            :launch_date
        )
        ON CONFLICT(product_id) DO UPDATE SET
            product_name = excluded.product_name,
            category = excluded.category,
            form = excluded.form,
            active_ingredient = excluded.active_ingredient,
            launch_date = excluded.launch_date
    """, products)

def upsert_campaigns(connection, campaigns):

    cursor = connection.cursor()

    cursor.executemany("""
        INSERT INTO campaigns (
            campaign_id,
            product_id,
            campaign_name,
            start_date,
            end_date,
            budget_eur,
            target_age
        )
        VALUES (
            :campaign_id,
            :product_id,
            :campaign_name,
            :start_date,
            :end_date,
            :budget_eur,
            :target_age
        )
        ON CONFLICT(campaign_id) DO UPDATE SET
            product_id = excluded.product_id,
            campaign_name = excluded.campaign_name,
            start_date = excluded.start_date,
            end_date = excluded.end_date,
            budget_eur = excluded.budget_eur,
            target_age = excluded.target_age
    """, campaigns)

def upsert_posts(connection, posts):

    cursor = connection.cursor()

    cursor.executemany("""
        INSERT INTO posts (
            post_id,
            campaign_id,
            platform,
            published_at,
            impressions,
            likes
        )
        VALUES (
            :post_id,
            :campaign_id,
            :platform,
            :published_at,
            :impressions,
            :likes
        )
        ON CONFLICT(post_id) DO UPDATE SET
            campaign_id = excluded.campaign_id,
            platform = excluded.platform,
            published_at = excluded.published_at,
            impressions = excluded.impressions,
            likes = excluded.likes
    """, posts)

def get_existing_post_ids(connection):

    cursor = connection.cursor()

    cursor.execute("SELECT post_id FROM posts")

    return {row[0] for row in cursor.fetchall()}

def prepare_comments_for_database(connection, comments):

    existing_post_ids = get_existing_post_ids(connection)

    prepared_comments = []
    orphan_count = 0

    for comment in comments:

        record = comment.copy()

        record["source_post_id"] = record["post_id"]

        if record["post_id"] not in existing_post_ids:

            record["post_id"] = None
            orphan_count += 1

        prepared_comments.append(record)

    if orphan_count > 0:
        logging.warning(
            "Preserved %s orphan comments without post relationships",
            orphan_count
        )

    return prepared_comments

def upsert_comments(connection, comments):

    cursor = connection.cursor()

    cursor.executemany("""
        INSERT INTO comments (
            comment_id,
            post_id,
            source_post_id,
            author_handle,
            created_at,
            edited_at,
            comment_text,
            likes
        )
        VALUES (
            :comment_id,
            :post_id,
            :source_post_id,
            :author_handle,
            :created_at,
            :edited_at,
            :comment_text,
            :likes
        )
        ON CONFLICT(comment_id) DO UPDATE SET
            post_id = excluded.post_id,
            source_post_id = excluded.source_post_id,
            author_handle = excluded.author_handle,
            created_at = excluded.created_at,
            edited_at = excluded.edited_at,
            comment_text = excluded.comment_text,
            likes = excluded.likes
    """, comments)

def get_existing_comments(connection):

    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            comment_id,
            source_post_id AS post_id,
            author_handle,
            created_at,
            edited_at,
            comment_text,
            likes
        FROM comments
    """)

    columns = [column[0] for column in cursor.description]

    existing_comments = {}

    for row in cursor.fetchall():

        record = dict(zip(columns, row))

        existing_comments[record["comment_id"]] = record

    return existing_comments


def select_comments_for_upsert(connection, comments, file_path):

    existing_comments = get_existing_comments(connection)

    selected_comments = []

    for comment in comments:

        comment_id = comment["comment_id"]

        existing = existing_comments.get(comment_id)

        if existing is None:

            selected_comments.append(comment)
            continue

        if existing == comment:

            continue

        version = compare_comment_versions(existing, comment)

        if version == "newer":

            if existing["comment_text"] != comment["comment_text"]:

                save_rejected_record(
                    "database/comments.csv",
                    "",
                    existing,
                    "Superseded database comment - historical review"
                )

            selected_comments.append(comment)

        elif version == "older":

            if existing["comment_text"] != comment["comment_text"]:

                save_rejected_record(
                    file_path,
                    "",
                    comment,
                    "Older comment version - historical review"
                )

        else:

            logging.warning(
                "Uncertain comment version: %s",
                comment_id
            )

            save_rejected_record(
                file_path,
                "",
                comment,
                "Unresolved cross-delivery comment conflict"
            )

    return selected_comments

def ingest_comments(connection, comments, file_path):

    selected_comments = select_comments_for_upsert(
        connection,
        comments,
        file_path
    )

    prepared_comments = prepare_comments_for_database(
        connection,
        selected_comments
    )

    upsert_comments(connection, prepared_comments)

    logging.info(
        "Comments received: %s, selected for upsert: %s",
        len(comments),
        len(prepared_comments)
    )

    return len(prepared_comments)

def relink_orphan_comments(connection):

    cursor = connection.cursor()

    cursor.execute("""
        UPDATE comments
        SET post_id = source_post_id
        WHERE post_id IS NULL
        AND source_post_id IN (
            SELECT post_id FROM posts
        )
    """)

    relinked_count = cursor.rowcount

    logging.info(
        "Orphan comments relinked: %s",
        relinked_count
    )

    return relinked_count

def validate_parent_relationships(
    connection, records, table_name, file_path
):

    relationship_mapping = {
        "campaigns": ("products", "product_id"),
        "posts": ("campaigns", "campaign_id")
    }

    parent_table, parent_key = relationship_mapping[table_name]

    cursor = connection.cursor()

    cursor.execute(
        f"SELECT {parent_key} FROM {parent_table}"
    )

    existing_parent_ids = {
        row[0] for row in cursor.fetchall()
    }

    valid_records = []

    for record in records:

        if record[parent_key] in existing_parent_ids:

            valid_records.append(record)

        else:

            reason = (
                f"Missing parent {parent_table}: "
                f"{record[parent_key]}"
            )

            logging.warning("%s", reason)

            save_rejected_record(
                file_path,
                "",
                record,
                reason
            )

    return valid_records

def ingest_delivery(delivery_path):

    delivery_path = Path(delivery_path)

    if not delivery_path.is_dir():
        raise FileNotFoundError(
            f"Delivery folder not found: {delivery_path}"
        )

    connection = enable_connection()

    try:

        with connection:

            products_path = delivery_path / "products.csv"

            if products_path.is_file():

                products = prepare_records(products_path)

                upsert_products(connection, products)

            campaigns_path = delivery_path / "campaigns.csv"

            campaigns = prepare_records(campaigns_path)

            campaigns = validate_parent_relationships(
                connection,
                campaigns,
                "campaigns",
                campaigns_path
            )

            upsert_campaigns(connection, campaigns)

            posts_path = delivery_path / "posts.csv"

            posts = prepare_records(posts_path)

            posts = validate_parent_relationships(
                connection,
                posts,
                "posts",
                posts_path
            )

            upsert_posts(connection, posts)

            comments_path = delivery_path / "comments.csv"

            comments = prepare_records(comments_path)

            processed = ingest_comments(
                connection, comments, comments_path
            )

            relinked = relink_orphan_comments(connection)

        logging.info(
            "Delivery successfully ingested: %s",
            delivery_path
        )

        return processed, relinked

    finally:

        connection.close()


def get_products_for_fda(connection):

    cursor = connection.cursor()

    cursor.execute("""
        SELECT product_id, active_ingredient
        FROM products
        WHERE active_ingredient IS NOT NULL
        AND TRIM(active_ingredient) != ''
    """)

    columns = [column[0] for column in cursor.description]

    return [
        dict(zip(columns, row))
        for row in cursor.fetchall()
    ]
def save_fda_reactions(connection, product_id,
                       ingredient, reactions, fetched_at):

    if reactions is None:
        return

    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM fda_reactions
        WHERE product_id = ?
    """, (product_id,))

    cursor.executemany("""
        INSERT INTO fda_reactions (
            product_id,
            reaction_term,
            ingredient,
            reaction_count,
            fetched_at
        )
        VALUES (?, ?, ?, ?, ?)
    """, [
        (
            product_id,
            reaction["term"],
            ingredient,
            reaction["count"],
            fetched_at
        )
        for reaction in reactions
    ])

def get_pending_comments(connection):

    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            c.comment_id,
            COALESCE(c.comment_text, '') AS comment_text

        FROM comments AS c

        LEFT JOIN comment_classifications AS cc
            ON c.comment_id = cc.comment_id

        WHERE cc.comment_id IS NULL
            OR COALESCE(c.comment_text, '') != cc.classified_text

        ORDER BY c.comment_id
    """)

    columns = [column[0] for column in cursor.description]

    return [
        dict(zip(columns, row))
        for row in cursor.fetchall()
    ]
def save_classifications(connection, classifications,
                         comments, model_name, classified_at):

    comment_text_mapping = {
        comment["comment_id"]: comment["comment_text"]
        for comment in comments
    }

    records = []

    for classification in classifications:

        record = classification.copy()

        record["classified_text"] = comment_text_mapping[
            record["comment_id"]
        ]

        record["model_name"] = model_name
        record["classified_at"] = classified_at

        records.append(record)

    cursor = connection.cursor()

    cursor.executemany("""
        INSERT INTO comment_classifications (
            comment_id,
            topic,
            sentiment,
            side_effect_flag,
            reason,
            classified_text,
            model_name,
            classified_at
        )
        VALUES (
            :comment_id,
            :topic,
            :sentiment,
            :side_effect_flag,
            :reason,
            :classified_text,
            :model_name,
            :classified_at
        )
        ON CONFLICT(comment_id) DO UPDATE SET
            topic = excluded.topic,
            sentiment = excluded.sentiment,
            side_effect_flag = excluded.side_effect_flag,
            reason = excluded.reason,
            classified_text = excluded.classified_text,
            model_name = excluded.model_name,
            classified_at = excluded.classified_at
    """, records)

def get_classified_comments(connection):

    cursor = connection.cursor()

    cursor.execute("""
        SELECT cc.comment_id,
               cc.topic,
               cc.sentiment,
               cc.side_effect_flag,
               cc.reason
        FROM comment_classifications AS cc
        INNER JOIN comments AS c
            ON cc.comment_id = c.comment_id
        WHERE cc.classified_text = COALESCE(c.comment_text, '')
        ORDER BY cc.comment_id
    """)

    columns = [
        column[0] for column in cursor.description
    ]

    return [
        dict(zip(columns, row))
        for row in cursor.fetchall()
    ]


def get_dashboard_summary(connection):

    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            (SELECT COUNT(*) FROM products) AS total_products,

            (SELECT COUNT(*) FROM campaigns) AS total_campaigns,

            (SELECT COUNT(*) FROM posts) AS total_posts,

            COUNT(c.comment_id) AS total_comments,

            COUNT(cc.comment_id) AS classified_comments,

            COUNT(c.comment_id) - COUNT(cc.comment_id)
                AS pending_comments,

            COALESCE(SUM(cc.side_effect_flag), 0)
                AS flagged_comments,

            COUNT(CASE WHEN c.post_id IS NULL THEN 1 END)
                AS orphan_comments

        FROM comments AS c

        LEFT JOIN comment_classifications AS cc
            ON c.comment_id = cc.comment_id
            AND cc.classified_text = COALESCE(c.comment_text, '')
    """)

    columns = [
        column[0] for column in cursor.description
    ]

    return dict(zip(columns, cursor.fetchone()))


def get_campaign_sentiments(connection):

    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            ca.campaign_id,
            ca.campaign_name,
            pr.product_name,

            COUNT(c.comment_id) AS total_comments,

            COUNT(CASE WHEN cc.sentiment = 'positive'
                THEN 1 END) AS positive,

            COUNT(CASE WHEN cc.sentiment = 'neutral'
                THEN 1 END) AS neutral,

            COUNT(CASE WHEN cc.sentiment = 'negative'
                THEN 1 END) AS negative,

            COUNT(c.comment_id) - COUNT(cc.comment_id)
                AS pending

        FROM campaigns AS ca

        INNER JOIN products AS pr
            ON ca.product_id = pr.product_id

        LEFT JOIN posts AS p
            ON ca.campaign_id = p.campaign_id

        LEFT JOIN comments AS c
            ON p.post_id = c.post_id

        LEFT JOIN comment_classifications AS cc
            ON c.comment_id = cc.comment_id
            AND cc.classified_text = COALESCE(c.comment_text, '')

        GROUP BY
            ca.campaign_id,
            ca.campaign_name,
            pr.product_name

        ORDER BY ca.campaign_id
    """)

    columns = [
        column[0] for column in cursor.description
    ]

    return [
        dict(zip(columns, row))
        for row in cursor.fetchall()
    ]

def get_product_safety_summary(connection):

    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            pr.product_id,
            pr.product_name,
            pr.active_ingredient,

            COUNT(c.comment_id) AS total_comments,

            COUNT(cc.comment_id) AS classified_comments,

            COUNT(CASE WHEN cc.side_effect_flag = 1
                THEN 1 END) AS flagged_comments,

            COUNT(c.comment_id) - COUNT(cc.comment_id)
                AS pending_comments

        FROM products AS pr

        LEFT JOIN campaigns AS ca
            ON pr.product_id = ca.product_id

        LEFT JOIN posts AS p
            ON ca.campaign_id = p.campaign_id

        LEFT JOIN comments AS c
            ON p.post_id = c.post_id

        LEFT JOIN comment_classifications AS cc
            ON c.comment_id = cc.comment_id
            AND cc.classified_text = COALESCE(c.comment_text, '')

        GROUP BY
            pr.product_id,
            pr.product_name,
            pr.active_ingredient

        ORDER BY pr.product_id
    """)

    columns = [
        column[0] for column in cursor.description
    ]

    return [
        dict(zip(columns, row))
        for row in cursor.fetchall()
    ]


def get_fda_reactions(connection):

    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            product_id,
            ingredient,
            reaction_term,
            reaction_count,
            fetched_at

        FROM fda_reactions

        ORDER BY
            product_id,
            reaction_count DESC,
            reaction_term
    """)

    columns = [
        column[0] for column in cursor.description
    ]

    return [
        dict(zip(columns, row))
        for row in cursor.fetchall()
    ]

def get_flagged_comments(connection):

    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            c.comment_id,
            c.comment_text,
            c.created_at,
            c.edited_at,
            c.source_post_id,
            p.post_id,
            p.platform,
            ca.campaign_id,
            ca.campaign_name,
            pr.product_id,
            pr.product_name,
            cc.topic,
            cc.sentiment,
            cc.reason,
            cc.classified_at

        FROM comments AS c

        INNER JOIN comment_classifications AS cc
            ON c.comment_id = cc.comment_id
            AND cc.classified_text = COALESCE(c.comment_text, '')

        LEFT JOIN posts AS p
            ON c.post_id = p.post_id

        LEFT JOIN campaigns AS ca
            ON p.campaign_id = ca.campaign_id

        LEFT JOIN products AS pr
            ON ca.product_id = pr.product_id

        WHERE cc.side_effect_flag = 1

        ORDER BY c.comment_id
    """)

    columns = [
        column[0] for column in cursor.description
    ]

    return [
        dict(zip(columns, row))
        for row in cursor.fetchall()
    ]