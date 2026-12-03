import logging
from pathlib import Path
from html import escape
from datetime import datetime, timezone
from symptom_analysis import aggregate_product_symptoms

from database import (
    enable_connection,
    get_dashboard_summary,
    get_campaign_sentiments,
    get_product_safety_summary,
    get_fda_reactions,
    get_flagged_comments
)


DASHBOARD_PATH = Path("output/dashboard.html")

def escape_html(value):

    if value is None:
        return "Unknown"

    return escape(str(value))

def render_summary(summary):

    metrics = [
        ("Total products", "total_products"),
        ("Total campaigns", "total_campaigns"),
        ("Total posts", "total_posts"),
        ("Total comments", "total_comments"),
        ("Classified comments", "classified_comments"),
        ("Pending comments", "pending_comments"),
        ("Flagged comments", "flagged_comments"),
        ("Orphan comments", "orphan_comments")
    ]

    cards = []

    for label, key in metrics:

        cards.append(f"""
            <div class="metric-card">
                <div class="metric-label">
                    {escape_html(label)}
                </div>

                <div class="metric-value">
                    {summary[key]:,}
                </div>
            </div>
        """)

    return f"""
        <section>
            <h2>Overview</h2>

            <div class="metrics-grid">
                {''.join(cards)}
            </div>
        </section>
    """

def render_campaign_sentiments(campaigns):

    rows = []

    for campaign in campaigns:

        total = campaign["total_comments"]

        segments = []

        for sentiment in (
            "positive", "neutral", "negative", "pending"
        ):

            count = campaign[sentiment]

            percentage = (
                count / total * 100 if total else 0
            )

            if count > 0:

                segments.append(f"""
                    <div class="bar-segment {sentiment}"
                         style="width: {percentage:.2f}%"
                         title="{sentiment}: {count}">
                    </div>
                """)

        rows.append(f"""
            <tr>
                <td>{escape_html(campaign["campaign_name"])}</td>
                <td>{escape_html(campaign["product_name"])}</td>
                <td>{total:,}</td>
                <td>{campaign["positive"]:,}</td>
                <td>{campaign["neutral"]:,}</td>
                <td>{campaign["negative"]:,}</td>
                <td>{campaign["pending"]:,}</td>
                <td>
                    <div class="sentiment-bar">
                        {''.join(segments)}
                    </div>
                </td>
            </tr>
        """)

    return f"""
        <section>
            <h2>Campaign Sentiment Analysis</h2>

            <div class="legend">
                <span class="positive">Positive</span>
                <span class="neutral">Neutral</span>
                <span class="negative">Negative</span>
                <span class="pending">Pending</span>
            </div>

            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>Campaign</th>
                            <th>Product</th>
                            <th>Total</th>
                            <th>Positive</th>
                            <th>Neutral</th>
                            <th>Negative</th>
                            <th>Pending</th>
                            <th>Distribution</th>
                        </tr>
                    </thead>

                    <tbody>
                        {''.join(rows)}
                    </tbody>
                </table>
            </div>

            <p class="note">
                Orphan comments are excluded from
                campaign-level statistics.
            </p>
        </section>
    """

def render_symptom_mentions(symptoms):

    if not symptoms:
        return """
            <h4>Symptom Mentions in Flagged Comments</h4>
            <p class="note">
                No symptom keywords detected.
            </p>
        """

    symptom_rows = []

    for symptom, count in sorted(
        symptoms.items(),
        key=lambda item: (-item[1], item[0])
    ):

        symptom_rows.append(f"""
            <tr>
                <td>{escape_html(symptom)}</td>
                <td>{count:,}</td>
            </tr>
        """)

    return f"""
        <h4>Symptom Mentions in Flagged Comments</h4>

        <table class="symptom-table">
            <thead>
                <tr>
                    <th>Symptom / Safety Signal</th>
                    <th>Comments</th>
                </tr>
            </thead>

            <tbody>
                {''.join(symptom_rows)}
            </tbody>
        </table>

        <p class="note">
            Keyword-based extraction from flagged comments.
            A comment may contain multiple symptoms.
            Mentions may include existing or recurring symptoms
            and do not establish causality.
        </p>
    """

def render_product_safety(
    products, fda_reactions, product_symptoms
):

    reactions_by_product = {}

    for reaction in fda_reactions:

        product_id = reaction["product_id"]

        reactions_by_product.setdefault(
            product_id, []
        ).append(reaction)

    cards = []

    for product in products:

        reactions = reactions_by_product.get(
            product["product_id"], []
        )
        symptoms = product_symptoms.get(
        product["product_id"], {}
    )

        symptom_content = render_symptom_mentions(symptoms)

        reaction_rows = []

        for reaction in reactions:

            reaction_rows.append(f"""
                <tr>
                    <td>
                        {escape_html(reaction["reaction_term"])}
                    </td>
                    <td>
                        {reaction["reaction_count"]:,}
                    </td>
                </tr>
            """)

        if reactions:

            fda_content = f"""
                <p>
                    Search ingredient:
                    {escape_html(reactions[0]["ingredient"])}
                </p>

                <p class="note">
                    Retrieved:
                    {escape_html(reactions[0]["fetched_at"])}
                </p>

                <table>
                    <thead>
                        <tr>
                            <th>Reported event term</th>
                            <th>Count</th>
                        </tr>
                    </thead>

                    <tbody>
                        {''.join(reaction_rows)}
                    </tbody>
                </table>
            """

        else:

            fda_content = """
                <p>No FDA reaction data available.</p>
            """

        cards.append(f"""
            <div class="product-card">

                <h3>{escape_html(product["product_name"])}</h3>

                <p>
                    Active ingredient:
                    {escape_html(product["active_ingredient"])}
                </p>

                <div class="product-details">

                    <div class="social-summary">

                        <h4>Social Media Analysis</h4>

                        <p>
                            Total comments:
                            {product["total_comments"]:,}
                        </p>

                        <p>
                            Classified comments:
                            {product["classified_comments"]:,}
                        </p>

                        <p class="flagged-count">
                            Flagged comments:
                            {product["flagged_comments"]:,}
                        </p>

                        <p>
                            Pending comments:
                            {product["pending_comments"]:,}
                        </p>

                        {symptom_content}

                        </div>

                    <div class="fda-summary">

                        <h4>Top Reported FDA Adverse Event Terms</h4>

                        {fda_content}

                    </div>

                </div>

            </div>
        """)

    return f"""
        <section>
            <h2>Product Safety Insights</h2>

            {''.join(cards)}

            <p class="note">
                Social media flags indicate possible adverse
                reactions requiring human review.
                FDA report counts do not establish causality
                or represent product-specific incidence rates.
                Orphan comments are excluded from product-level
                statistics.
            </p>
        </section>
    """

def render_flagged_comments(comments):

    rows = []

    for comment in comments:

        if comment["post_id"] is None:
            relationship = "Missing post relationship"
        else:
            relationship = "Linked"

        rows.append(f"""
            <tr>
                <td>
                    {escape_html(comment["comment_id"])}
                </td>

                <td class="comment-text">
                    {escape_html(comment["comment_text"])}
                </td>

                <td>
                    {escape_html(comment["product_name"])}
                </td>

                <td>
                    {escape_html(comment["campaign_name"])}
                </td>

                <td>
                    {escape_html(comment["source_post_id"])}
                </td>

                <td>
                    {escape_html(comment["platform"])}
                </td>

                <td>
                    {escape_html(relationship)}
                </td>

                <td>
                    {escape_html(comment["sentiment"])}
                </td>

                <td class="reason-text">
                    {escape_html(comment["reason"])}
                </td>

                <td>
                    {escape_html(comment["created_at"])}
                </td>
            </tr>
        """)

    if not rows:

        rows.append("""
            <tr>
                <td colspan="10">
                    No flagged comments currently available.
                </td>
            </tr>
        """)

    return f"""
        <section>
            <h2>Potential Adverse Reactions — Human Review</h2>

            <p class="flagged-count">
                Flagged comments: {len(comments):,}
            </p>

            <p class="note">
                These comments contain possible adverse reactions
                identified through automated classification.
                All flagged comments require human review.
            </p>

            <div class="table-container review-table">
                <table>
                    <thead>
                        <tr>
                            <th>Comment ID</th>
                            <th>Original Comment</th>
                            <th>Product</th>
                            <th>Campaign</th>
                            <th>Source Post ID</th>
                            <th>Platform</th>
                            <th>Relationship</th>
                            <th>Sentiment</th>
                            <th>Classification Reason</th>
                            <th>Created At</th>
                        </tr>
                    </thead>

                    <tbody>
                        {''.join(rows)}
                    </tbody>
                </table>
            </div>

            <p class="note">
                Pending classifications and rejected records
                may also contain potential adverse reactions
                and require separate review.
            </p>
        </section>
    """

DASHBOARD_CSS = """
* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: Arial, sans-serif;
    background-color: #f1f5f9;
    color: #1e293b;
    line-height: 1.6;
}

header {
    background-color: #123047;
    color: white;
    padding: 30px;
}

header h1 {
    margin: 0;
    text-transform: uppercase;
    font-weight: bold;
    letter-spacing: 1px;
    font-size: 28px;
}

header p {
    margin-bottom: 0;
    color: #cbd5e1;
}

main {
    max-width: 1600px;
    margin: auto;
    padding: 24px;
}

section {
    background-color: white;
    padding: 24px;
    margin-bottom: 24px;
    border-radius: 12px;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.06);
}

h2, h3, h4 {
    font-family: Georgia, serif;
    font-weight: normal;
    text-transform: none;
    letter-spacing: normal;
    color: #123047;
}

h2 {
    font-size: 26px;
    margin-top: 0;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 12px;
}

h3 {
    font-size: 22px;
}

h4 {
    font-size: 18px;
}

/* Overview metrics */

.metrics-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 1px;
    background-color: #dbe3eb;
    border: 1px solid #dbe3eb;
}

.metric-card {
    background-color: white;
    padding: 24px 12px;
    text-align: center;
}

.metric-label {
    text-transform: uppercase;
    font-weight: normal;
    color: #334155;
    font-size: 13px;
}

.metric-value {
    font-size: 32px;
    font-weight: bold;
    color: #0369a1;
    margin-top: 8px;
}

/* Tables */

.table-container {
    overflow-x: auto;
}

table {
    width: 100%;
    border-collapse: collapse;
    font-size: 14px;
}

th, td {
    padding: 12px;
    text-align: left;
    border-bottom: 1px solid #e2e8f0;
    vertical-align: top;
}

th {
    background-color: #eaf0f5;
    color: #123047;
}

tbody tr:hover {
    background-color: #f8fafc;
}

/* Campaign sentiment analysis */

.sentiment-bar {
    display: flex;
    height: 22px;
    min-width: 180px;
    border-radius: 5px;
    overflow: hidden;
    background-color: #e2e8f0;
}

.bar-segment {
    height: 100%;
}

.positive {
    background-color: #15803d;
}

.neutral {
    background-color: #64748b;
}

.negative {
    background-color: #b91c1c;
}

.pending {
    background-color: #b45309;
}

.legend {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 20px;
}

.legend span {
    padding: 4px 12px;
    border-radius: 5px;
    color: white;
    font-size: 13px;
}

/* Product safety insights */

.product-card {
    border: 1px solid #dbe3eb;
    border-radius: 10px;
    padding: 20px;
    margin-bottom: 20px;
}

.product-card h3 {
    margin-top: 0;
}

.product-details {
    display: grid;
    grid-template-columns: 1fr 2fr;
    gap: 24px;
}

.social-summary, .fda-summary {
    background-color: #f8fafc;
    padding: 16px;
    border-radius: 8px;
    min-width: 0;
}

.flagged-count {
    color: #b91c1c;
    font-weight: bold;
}
/* Symptom analysis table */

.symptom-table {
    background-color: #123047;
    border-radius: 8px;
    border-collapse: separate;
    border-spacing: 0;
    overflow: hidden;
}

.symptom-table th {
    background-color: #0b2235;
    color: white;
}

.symptom-table td {
    background-color: #123047;
    color: white;
    border-bottom: 1px solid #355267;
}

.symptom-table td:last-child {
    font-weight: bold;
    text-align: center;
}

.symptom-table th:last-child {
    text-align: center;
}

.symptom-table tbody tr:hover td {
    background-color: #24465e;
}

.note {
    color: #64748b;
    font-size: 13px;
    margin-top: 16px;
}

/* Human review table */

.review-table {
    max-height: 650px;
    overflow: auto;
}

.review-table th {
    position: sticky;
    top: 0;
    z-index: 1;
}

.comment-text, .reason-text {
    min-width: 280px;
    overflow-wrap: anywhere;
}

footer {
    text-align: center;
    color: #64748b;
    padding: 20px;
    font-size: 13px;
}

/* Responsive layout */

@media (max-width: 1000px) {
    .metrics-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

@media (max-width: 768px) {
    .product-details {
        grid-template-columns: 1fr;
    }

    main {
        padding: 12px;
    }

    section {
        padding: 16px;
    }
}

@media (max-width: 480px) {
    .metrics-grid {
        grid-template-columns: 1fr;
    }

    header h1 {
        font-size: 22px;
    }
}
"""

def generate_dashboard():

    connection = enable_connection()

    try:
        connection.execute("BEGIN")

        summary = get_dashboard_summary(connection)
        campaigns = get_campaign_sentiments(connection)
        products = get_product_safety_summary(connection)
        fda_reactions = get_fda_reactions(connection)
        flagged_comments = get_flagged_comments(connection)

    finally:
        connection.close()

    product_symptoms = aggregate_product_symptoms(
        flagged_comments
    )

    generated_at = datetime.now(timezone.utc).strftime(
        "%d %B %Y, %H:%M UTC"
    )

    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">

    <head>
        <meta charset="UTF-8">
        <meta name="viewport"
              content="width=device-width, initial-scale=1.0">

        <title>Campaign Comment Insights</title>

        <style>
            {DASHBOARD_CSS}
        </style>
    </head>

    <body>

        <header>
            <h1>Campaign Comment Insights</h1>
            <p>Social Media Analytics and Product Safety Monitoring</p>
        </header>

        <main>

            {render_summary(summary)}

            {render_campaign_sentiments(campaigns)}

            {render_product_safety(products, fda_reactions, product_symptoms)}

            {render_flagged_comments(flagged_comments)}

        </main>

        <footer>
            <p>Dashboard generated on {generated_at}</p>
            <p>Automated classifications require human review.</p>
        </footer>

    </body>

    </html>
    """

    DASHBOARD_PATH.parent.mkdir(parents=True, exist_ok=True)

    DASHBOARD_PATH.write_text(
        html_content,
        encoding="utf-8"
    )

    logging.info("Dashboard generated: %s", DASHBOARD_PATH)

    return DASHBOARD_PATH