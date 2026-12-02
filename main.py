#test
#print("Welcome to WEFRA Campaign Comments Insights_")
#print("Wefra Life -- Technical Assesment")

import argparse
import logging

from database import create_tables, ingest_delivery
from fda_api import update_fda_reactions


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

    create_tables()

    processed, relinked = ingest_delivery(args.delivery_path)

    logging.info("Comments inserted or updated: %s", processed)
    logging.info("Orphan comments relinked: %s", relinked)

    logging.info("Data ingestion completed successfully")

    logging.info("Starting FDA integration")

    update_fda_reactions()

    logging.info("FDA integration completed")


if __name__ == "__main__":
    main()