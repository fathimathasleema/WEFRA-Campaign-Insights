#importing the required libraries
import csv
import logging
import re
import math
import json
from pathlib import Path
from datetime import datetime,timezone

EXPECTED_COLUMNS = {
    "products": [
        "product_id", "product_name", "category",
        "form", "active_ingredient", "launch_date"
    ],
    "campaigns": [
        "campaign_id", "product_id", "campaign_name",
        "start_date", "end_date", "budget_eur",
        "target_age"
    ],
    "posts": [
        "post_id", "campaign_id", "platform",
        "published_at", "impressions", "likes"
    ],
    "comments": [
        "comment_id", "post_id", "author_handle",
        "created_at", "edited_at", "comment_text",
        "likes"
    ]
}

PRIMARY_KEYS = {
    "products": "product_id",
    "campaigns": "campaign_id",
    "posts": "post_id",
    "comments": "comment_id"
}

def save_rejected_record(file_path, line_number, record, reason):

    output_path = Path("output/rejected_records.csv")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    file_exists = (
        output_path.is_file()
        and output_path.stat().st_size > 0
    )

    fieldnames = [
        "source_file",
        "line_number",
        "record_id",
        "reason",
        "raw_record"
    ]

    table_name = Path(file_path).stem

    record_id = record.get(PRIMARY_KEYS.get(table_name), "")

    new_entry = {
        "source_file": Path(file_path).as_posix(),
        "line_number": str(line_number) if line_number is not None else "",
        "record_id": str(record_id),
        "reason": reason,
        "raw_record": json.dumps(record, ensure_ascii=False)
    }

    if file_exists:

        with open(output_path, mode="r", encoding="utf-8", newline="") as file:

            reader = csv.DictReader(file)

            for existing_entry in reader:

                if existing_entry == new_entry:
                    return

    with open(output_path, mode="a", encoding="utf-8", newline="") as file:

        writer = csv.DictWriter(file, fieldnames=fieldnames)

        if not file_exists:
            writer.writeheader()

        writer.writerow(new_entry)


def csv_read(file_path):
  file_path = Path(file_path)
  table_name = file_path.stem
  if not file_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
  
  with open(file_path, mode=  'r', encoding='utf-8-sig',newline="") as file:
      reader = csv.DictReader(file)
      if not reader.fieldnames:
          raise ValueError(f"Missing CSV headers: {file_path}")

      if len(reader.fieldnames) != len(set(reader.fieldnames)):
          raise ValueError(f"Duplicate CSV headers: {file_path}")

      if table_name in EXPECTED_COLUMNS:

          expected = set(EXPECTED_COLUMNS[table_name])
          actual = set(reader.fieldnames)

          if expected != actual:
             raise ValueError(
                  f"Invalid CSV headers in {file_path}. "
                  f"Missing: {expected - actual}. "
                  f"Unexpected: {actual - expected}"
                )

      records = []

      for record in reader:

            if None in record:

                save_rejected_record(
                    file_path,
                    reader.line_num,
                    record,
                    "Extra columns detected"
                )

                logging.warning(
                    "Extra columns in %s at line %s",
                    file_path, reader.line_num
                )

                continue

            if None in record.values():

                logging.warning(
                    "Missing column values in %s at line %s",
                    file_path, reader.line_num
                )

                for field in record:
                    if record[field] is None:
                        record[field] = ""

            records.append(record)

      return records
  
def platform_normalization(platform_name):
  name_given = platform_name.strip().lower()
  name_given = name_given.replace(" ", "")

  platform_name_mapping = {"fb": "Facebook", "facebook": "Facebook",
                            "ig": "Instagram", "instagram": "Instagram","insta": "Instagram",
                            "yt": "YouTube", "youtube": "YouTube",  
                            "tiktok": "TikTok"}
  if name_given in platform_name_mapping:
    return platform_name_mapping[name_given]

  logging.warning("Unrecognized platform name:%s", name_given)
  return name_given  or None

def integer_normalization(value):
    value = value.strip()

    if not value:
        return None
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", value):
       value = value.replace(".", "")
    try:
       number = int(value)
       if number >= 0:
           return number
    except ValueError:
       pass
    logging.warning("Invalid integer value: %s", value)
    return None

def amount_normalization(value):
    value = value.strip()

    if not value:
        return None
    
    try:
       number = float(value)
       if math.isfinite(number) and number >= 0:
          return number
    except ValueError:
        pass
    logging.warning("Invalid amount value: %s", value)
    return None 

def id_normalization(input_id, prefix, width):
    value = input_id.strip().upper()

    if re.fullmatch(rf"{prefix}\d+", value):
        number = int(value[len(prefix):])
        return f"{prefix}{number:0{width}d}"

    logging.warning("Invalid ID: %s", value)
    return value


def timestamp_normalization(timestamp_str):

    timestamp_str = timestamp_str.strip()

    if not timestamp_str:
        return None

    try:

        if re.fullmatch(r"\d{10}", timestamp_str):

            return datetime.fromtimestamp(
                int(timestamp_str),
                tz=timezone.utc
            ).isoformat()

        return datetime.fromisoformat(
            timestamp_str.replace("Z", "+00:00")
        ).isoformat()

    except (ValueError, OverflowError, OSError):
        pass

    timestamp_formats = [
        "%d.%m.%Y %H:%M",
        "%m/%d/%Y %I:%M %p"
    ]

    for timestamp_format in timestamp_formats:

        try:
            return datetime.strptime(
                timestamp_str, timestamp_format
            ).isoformat()

        except ValueError:
            continue

    logging.warning("Invalid timestamp: %s", timestamp_str)

    return None

def date_normalization(date_str):

    date_str = date_str.strip()

    if not date_str:
        return None

    date_formats = [
        "%Y-%m-%d",
        "%d.%m.%Y"
    ]

    for date_format in date_formats:

        try:
            return datetime.strptime(
                date_str, date_format
            ).date().isoformat()

        except ValueError:
            continue

    logging.warning("Invalid date: %s", date_str)

    return None

def target_age_normalization(age_str):
    age_str = age_str.strip()

    if not age_str:
        return None

    match = re.fullmatch(r"(\d+)\s*-\s*(\d+)", age_str)
    if match:
        min_age = int(match.group(1))
        max_age = int(match.group(2))
        if min_age <= max_age:
            return f"{min_age}-{max_age}"
    logging.warning("Invalid target age: %s", age_str)
    return age_str
    

def clean_record(record):
    id_mapping={"product_id": ("P", 2), "campaign_id": ("C", 2), 
                "post_id": ("PO", 4), "comment_id": ("CM", 6)}
    normalization_mapping = {
        "platform": platform_normalization,
        "budget_eur": amount_normalization,
        "impressions": integer_normalization,
        "likes": integer_normalization,
        "published_at": timestamp_normalization,
        "created_at": timestamp_normalization,
        "edited_at": timestamp_normalization,
        "launch_date": date_normalization,
        "start_date": date_normalization,
        "end_date": date_normalization,
        "target_age": target_age_normalization
    }
    cleaned_record = {}

    for field,value in record.items():
        if field in id_mapping:
            prefix, width = id_mapping[field]
            cleaned_record[field] = id_normalization(value, prefix, width)
        elif field in normalization_mapping:
            cleaned_record[field] = normalization_mapping[field](value)
        else:
            cleaned_record[field] = value.strip() 
    return cleaned_record

def validate_required_fields(record, required_fields):

    valid = True

    for field in required_fields:

        if record.get(field) in (None, ""):
            logging.warning("Missing required field: %s", field)
            valid = False

    return valid

def validate_id(value, prefix, width):

    if value and re.fullmatch(rf"{prefix}\d{{{width}}}", value):
        return True

    logging.warning("Invalid ID format: %s", value)
    return False

def validate_date_range(start_date, end_date):

    if start_date and end_date:

        if start_date > end_date:
            logging.warning(
                "Invalid date range: %s to %s",
                start_date, end_date
            )
            return False

    return True


def validate_comment_timestamps(created_at, edited_at):

    if not edited_at:
        return True

    if not created_at:
        logging.warning(
            "Cannot verify edit timestamp without creation timestamp"
        )
        return False

    try:

        created = datetime.fromisoformat(created_at)
        edited = datetime.fromisoformat(edited_at)

        if (created.tzinfo is None) != (edited.tzinfo is None):

            logging.warning(
                "Cannot compare timestamps with different timezone awareness: %s, %s",
                created_at,
                edited_at
            )

            return False

        if edited < created:

            logging.warning(
                "Comment edited before creation: %s, %s",
                created_at,
                edited_at
            )

            return False

    except (TypeError, ValueError):

        logging.warning("Invalid comment timestamps")

        return False

    return True

def validate_record(record, table_name):

    required_fields_mapping = {
        "products": ["product_id", "product_name"],
        "campaigns": ["campaign_id", "product_id", "campaign_name"],
        "posts": ["post_id", "campaign_id"],
        "comments": ["comment_id"]
    }
    id_mapping = {
        "product_id": ("P", 2),
        "campaign_id": ("C", 2),
        "post_id": ("PO", 4),
        "comment_id": ("CM", 6)
    }
    required_fields = required_fields_mapping[table_name]
    if not validate_required_fields(record, required_fields):
        return False
    valid = True

    for field in required_fields:
        if field in id_mapping:
           prefix, width = id_mapping[field]
           if not validate_id(record.get(field), prefix, width):
                valid = False

    if table_name == "campaigns":

        if not validate_date_range(
            record.get("start_date"),
            record.get("end_date")
        ):
            valid = False

    if table_name == "comments":
        validate_comment_timestamps(
            record.get("created_at"),
            record.get("edited_at")
        )

    return valid

def compare_comment_versions(existing, incoming):

    if not validate_comment_timestamps(
        existing.get("created_at"),
        existing.get("edited_at")
    ):
        return "uncertain"

    if not validate_comment_timestamps(
        incoming.get("created_at"),
        incoming.get("edited_at")
    ):
        return "uncertain"

    existing_time = existing.get("edited_at")
    incoming_time = incoming.get("edited_at")

    if not existing_time and not incoming_time:
        return "uncertain"

    if incoming_time and not existing_time:
        return "newer"

    if existing_time and not incoming_time:
        return "older"

    existing_date = datetime.fromisoformat(existing_time)
    incoming_date = datetime.fromisoformat(incoming_time)

    try:
        if incoming_date > existing_date:
            return "newer"

        if incoming_date < existing_date:
            return "older"

    except TypeError:
        logging.warning("Incompatible comment timezones")

    return "uncertain"

def deduplicate_records(records, table_name, file_path):

    primary_key = PRIMARY_KEYS[table_name]

    unique_records = {}

    for record in records:

        record_id = record[primary_key]

        if record_id not in unique_records:
            unique_records[record_id] = record
            continue

        existing = unique_records[record_id]

        if existing == record:
            continue

        if table_name == "comments":

            version = compare_comment_versions(existing, record)

            if version == "newer":

                if existing.get("comment_text") != record.get("comment_text"):
                    save_rejected_record(
                        file_path,
                        "",
                        existing,
                        "Superseded comment version - historical review"
                    )

                unique_records[record_id] = record
                continue

            if version == "older":

                if existing.get("comment_text") != record.get("comment_text"):
                    save_rejected_record(
                        file_path,
                        "",
                        record,
                        "Superseded comment version - historical review"
                    )

                continue

        logging.warning(
            "Unresolved duplicate conflict: %s in %s",
            record_id, table_name
        )

        save_rejected_record(
            file_path,
            "",
            record,
            "Unresolved duplicate conflict"
        )

    return list(unique_records.values())
def prepare_records(file_path):

    file_path = Path(file_path)
    table_name = file_path.stem

    raw_records = csv_read(file_path)

    valid_records = []

    for record in raw_records:

        cleaned_record = clean_record(record)

        if validate_record(cleaned_record, table_name):

            valid_records.append(cleaned_record)

        else:

            save_rejected_record(
                file_path,
                "",
                record,
                "Record validation failed"
            )

    unique_records = deduplicate_records(
        valid_records,
        table_name,
        file_path
    )

    return unique_records