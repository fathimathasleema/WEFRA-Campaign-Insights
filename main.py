import argparse
import logging

from database import create_tables, ingest_delivery
from fda_api import update_fda_reactions
from llm_classifier import process_pending_comments
from export_results import export_classified_comments
from dashboard import generate_dashboard


def main():

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
        force=True
    )

    parser = argparse.ArgumentParser(
        description="Campaign Comment Insights Pipeline"
    )

    parser.add_argument(
        "delivery_path",
        help="Path to the delivery folder"
    )

    args = parser.parse_args()

    logging.info("Starting Campaign Insights Pipeline")

    # Database initialization

    create_tables()

    # Data ingestion

    processed, relinked = ingest_delivery(args.delivery_path)

    logging.info("Comments inserted or updated: %s", processed)
    logging.info("Orphan comments relinked: %s", relinked)
    logging.info("Data ingestion completed successfully")

    # FDA integration

    logging.info("Starting FDA integration")

    update_fda_reactions()

    logging.info("FDA integration completed")

    # Comment classification

    logging.info("Starting comment classification")

    classified, pending = process_pending_comments()

    logging.info("New classifications: %s", classified)
    logging.info("Pending classifications: %s", pending)

    # CSV export

    logging.info("Starting CSV export")

    exported = export_classified_comments()

    logging.info("Total exported comments: %s", exported)

    # Dashboard generation

    logging.info("Generating dashboard")

    generate_dashboard()

    # Pipeline summary

    if pending > 0:
        logging.warning(
            "Pipeline completed with %s pending classifications. "
            "Rerun the pipeline to process remaining comments.",
            pending
        )
        return 1

    logging.info("Campaign Insights Pipeline completed successfully")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())