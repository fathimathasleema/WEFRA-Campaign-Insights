import csv
import logging
from pathlib import Path

from database import enable_connection, get_classified_comments


OUTPUT_PATH = Path("output/classified_comments.csv")


def export_classified_comments():

    connection = enable_connection()

    try:
        classifications = get_classified_comments(connection)

    finally:
        connection.close()

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = [
        "comment_id",
        "topic",
        "sentiment",
        "side_effect_flag",
        "reason"
    ]

    with OUTPUT_PATH.open(
        "w", encoding="utf-8", newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()

        for classification in classifications:

            classification["side_effect_flag"] = (
                "true" if classification["side_effect_flag"]
                else "false"
            )

            writer.writerow(classification)

    logging.info(
        "Exported %s classifications to %s",
        len(classifications),
        OUTPUT_PATH
    )

    return len(classifications)