import requests
import logging
import re
from datetime import datetime, timezone
from database import (
    enable_connection,
    get_products_for_fda,
    save_fda_reactions
)

FDA_API_URL = "https://api.fda.gov/drug/event.json"

def normalize_ingredient(ingredient):

    ingredient = ingredient.strip().lower()

    ingredient = re.sub(
        r"\d+(?:\.\d+)?\s*(?:mg|mcg|g|%)",
        "",
        ingredient
    ).strip()

    ingredient_mapping = {
    "diphenhydramine hcl": "diphenhydramine hydrochloride"
}

    return ingredient_mapping.get(ingredient, ingredient)


def fetch_fda_reactions(ingredient, limit=10):

    params = {
        "search": f'patient.drug.openfda.generic_name:"{ingredient}"',
        "count": "patient.reaction.reactionmeddrapt.exact",
        "limit": limit
    }

    try:
        response = requests.get(
            FDA_API_URL,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        return data["results"]

    except requests.exceptions.Timeout:
        logging.warning("FDA API timeout for %s", ingredient)

    except requests.exceptions.ConnectionError:
        logging.warning("FDA API connection failed for %s", ingredient)

    except requests.exceptions.HTTPError as error:
        logging.warning("FDA API HTTP error for %s: %s", ingredient, error)

    except (ValueError, KeyError) as error:
        logging.warning("Invalid FDA response for %s: %s", ingredient, error)

    except requests.exceptions.RequestException as error:
        logging.warning("FDA API request failed for %s: %s", ingredient, error)

    return None

def update_fda_reactions():

    connection = enable_connection()

    try:
        products = get_products_for_fda(connection)

        for product in products:

            product_id = product["product_id"]

            ingredient = normalize_ingredient(
                product["active_ingredient"]
            )

            logging.info(
                "Fetching FDA reactions for %s: %s",
                product_id, ingredient
            )

            reactions = fetch_fda_reactions(ingredient)

            if reactions is None:
                continue

            fetched_at = datetime.now(timezone.utc).isoformat()

            with connection:
                save_fda_reactions(
                    connection,
                    product_id,
                    ingredient,
                    reactions,
                    fetched_at
                )

            logging.info(
                "Stored %s FDA reactions for %s",
                len(reactions), product_id
            )

    finally:
        connection.close()