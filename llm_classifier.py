import os
import json
import logging
import time
import httpx

from google.genai import errors
from datetime import datetime, timezone
from database import (
    enable_connection,
    get_pending_comments,
    save_classifications
)



from pathlib import Path
from dotenv import load_dotenv
from google import genai

MODEL_NAME = "gemini-3.5-flash-lite"
BATCH_SIZE = 50
MAX_RETRIES = 2
RETRY_DELAY = 5
REQUEST_DELAY = 5

PROMPT_PATH = Path(__file__).resolve().parent / "classification_prompt.txt"

ALLOWED_TOPICS = {
    "effect",
    "side_effect",
    "price_availability",
    "usage_question",
    "other",
    "spam"
}

ALLOWED_SENTIMENTS = {
    "positive",
    "neutral",
    "negative"
}


def create_llm_client():

    env_path = Path(__file__).resolve().parent / ".env"

    load_dotenv(dotenv_path=env_path)

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing")

    return genai.Client(api_key=api_key)

def load_classification_prompt():

    return PROMPT_PATH.read_text(encoding="utf-8")

def classify_batch(client, comments):

    prompt = load_classification_prompt()

    comments_json = json.dumps(
        comments,
        ensure_ascii=False
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=comments_json,
        config={
            "system_instruction": prompt,
            "response_mime_type": "application/json",
            "temperature": 0
        }
    )

    classifications = json.loads(response.text)

    return validate_classifications(comments, classifications)

def validate_classifications(comments, classifications):

    if not isinstance(classifications, list):
        raise ValueError("LLM response must be a list")

    required_fields = {
        "comment_id",
        "topic",
        "sentiment",
        "side_effect_flag",
        "reason"
    }

    expected_ids = {
        comment["comment_id"] for comment in comments
    }

    received_ids = set()

    for record in classifications:

        if not isinstance(record, dict):
            raise ValueError("Classification must be a dictionary")

        if not required_fields.issubset(record.keys()):
            raise ValueError("Missing required classification fields")

        comment_id = record["comment_id"]

        if not isinstance(comment_id, str):
            raise ValueError("Comment ID must be a string")

        if comment_id not in expected_ids:
            raise ValueError(f"Unexpected comment ID: {comment_id}")

        if comment_id in received_ids:
            raise ValueError(f"Duplicate comment ID: {comment_id}")

        received_ids.add(comment_id)

        if record["topic"] not in ALLOWED_TOPICS:
            raise ValueError(f"Invalid topic: {comment_id}")

        if record["sentiment"] not in ALLOWED_SENTIMENTS:
            raise ValueError(f"Invalid sentiment: {comment_id}")

        if not isinstance(record["side_effect_flag"], bool):
            raise ValueError(f"Invalid side effect flag: {comment_id}")

        if not isinstance(record["reason"], str) or not record["reason"].strip():
            raise ValueError(f"Invalid classification reason: {comment_id}")

        if (record["topic"] == "side_effect") != record["side_effect_flag"]:

            logging.warning(
                "Correcting inconsistent side effect classification "
                "for %s: topic=%s, flag=%s",
                comment_id,
                record["topic"],
                record["side_effect_flag"]
            )

            record["topic"] = "side_effect"
            record["side_effect_flag"] = True

            record["reason"] += (
                " [Consistency correction: Potential adverse "
                "reaction retained for human review due to "
                "inconsistent model output.]"
            )

    if expected_ids != received_ids:
        missing_ids = expected_ids - received_ids
        raise ValueError(f"Missing classifications: {missing_ids}")

    return classifications

def create_batches(comments, batch_size=BATCH_SIZE):

    for i in range(0, len(comments), batch_size):

        yield comments[i:i + batch_size]

def separate_empty_comments(comments):

    empty_comments = []
    non_empty_comments = []

    for comment in comments:

        if not comment["comment_text"].strip():
            empty_comments.append(comment)
        else:
            non_empty_comments.append(comment)

    return empty_comments, non_empty_comments

def classify_empty_comments(comments):

    classifications = []

    for comment in comments:

        classifications.append({
            "comment_id": comment["comment_id"],
            "topic": "other",
            "sentiment": "neutral",
            "side_effect_flag": False,
            "reason": "Empty comment; no content available for classification."
        })

    return classifications

def classify_batch_with_retry(client, comments):

    for attempt in range(MAX_RETRIES + 1):

        try:
            return classify_batch(client, comments)

        except errors.APIError as error:

            if error.code == 429:
                logging.error("Gemini rate limit or quota exceeded")
                raise

            if error.code not in (500, 502, 503, 504):
                logging.error("Gemini API error: %s", error)
                raise

            logging.warning(
                "Temporary Gemini API error: %s",
                error
            )

        except (ValueError, TypeError) as error:

            logging.warning(
                "Invalid classification response: %s",
                error
            )

        except httpx.TransportError as error:

            logging.warning(
                "Gemini connection error: %s",
                error
            )

        if attempt < MAX_RETRIES:

            delay = RETRY_DELAY * (2 ** attempt)

            logging.info(
                "Retrying batch in %s seconds",
                delay
            )

            time.sleep(delay)

    logging.error(
        "Classification failed after %s attempts",
        MAX_RETRIES + 1
    )

    return None


def process_pending_comments(limit=None):

    connection = enable_connection()

    try:

        comments = get_pending_comments(connection)
        if limit is not None:
            comments = comments[:limit]

        logging.info("Pending comments: %s", len(comments))

        if not comments:
            logging.info("No comments require classification")
            return 0, 0

        empty_comments, non_empty_comments = (
            separate_empty_comments(comments)
        )

        processed_count = 0

        # Process empty comments locally
        if empty_comments:

            classifications = classify_empty_comments(
                empty_comments
            )

            classifications = validate_classifications(
                empty_comments, classifications
            )

            with connection:
                save_classifications(
                    connection,
                    classifications,
                    empty_comments,
                    "rule-based",
                    datetime.now(timezone.utc).isoformat()
                )

            processed_count += len(classifications)

            logging.info(
                "Empty comments classified: %s",
                len(classifications)
            )

        # Process non-empty comments using Gemini
        if non_empty_comments:

            try:

                client = create_llm_client()

                for batch_number, batch in enumerate(
                    create_batches(non_empty_comments), start=1
                ):

                    logging.info(
                        "Processing batch %s with %s comments",
                        batch_number,
                        len(batch)
                    )

                    classifications = classify_batch_with_retry(
                        client, batch
                    )

                    if classifications is None:

                        logging.error(
                            "Batch %s failed. Comments remain pending.",
                            batch_number
                        )

                    else:

                        with connection:
                            save_classifications(
                                connection,
                                classifications,
                                batch,
                                MODEL_NAME,
                                datetime.now(timezone.utc).isoformat()
                            )

                        processed_count += len(classifications)

                        logging.info(
                            "Total comments classified: %s / %s",
                            processed_count,
                            len(comments)
                        )

                    time.sleep(REQUEST_DELAY)

            except (errors.APIError, ValueError) as error:

                logging.error(
                    "LLM processing stopped: %s",
                    error
                )

        remaining_count = len(
            get_pending_comments(connection)
        )

        logging.info(
            "Classification summary: Processed=%s, Pending=%s",
            processed_count,
            remaining_count
        )

        return processed_count, remaining_count

    finally:

        connection.close()