import re
from collections import Counter

SYMPTOM_MAPPING = {
    "Nausea": [
        "nausea", "nauseous", "übelkeit",
        "übel", "uebelkeit"
    ],
    "Dizziness": [
        "dizziness", "dizzy", "schwindel",
        "schwindelig", "schwindlig"
    ],
    "Dry mouth": [
        "dry mouth", "trockener mund",
        "trockenen mund", "mundtrockenheit"
    ],
    "Drowsiness": [
        "drowsiness", "drowsy", "groggy",
        "benommenheit", "benommen",
        "schläfrigkeit"
    ],
    "Fatigue": [
        "fatigue", "tiredness", "tired",
        "müdigkeit", "müde", "erschöpfung"
    ],
    "Headache": [
        "headache", "headaches", "kopfschmerzen"
    ],
    "Constipation": [
        "constipation", "constipated",
        "verstopfung"
    ],
    "Diarrhoea": [
        "diarrhea", "diarrhoea", "durchfall"
    ],
    "Abdominal pain": [
        "stomach pain", "abdominal pain",
        "stomach cramps", "abdominal cramps",
        "bauchschmerzen", "bauchkrämpfe"
    ],
    "Rash": [
        "rash", "skin rash", "ausschlag",
        "hautausschlag"
    ],
    "Redness": [
        "redness", "red spots", "red dots",
        "rötung", "rote flecken", "rote punkte"
    ],
    "Swelling": [
        "swelling", "swollen",
        "schwellung", "geschwollen"
    ],
    "Burning sensation": [
        "burning sensation", "burning",
        "brennen", "brennend"
    ],
    "Itching": [
        "itching", "itchy", "juckreiz",
        "jucken", "juckt"
    ],
    "Tingling": [
        "tingling", "tingles", "kribbeln"
    ],
    "Blisters": [
        "blisters", "blister", "bläschen", "blasen"
    ],
    "Confusion": [
        "confusion", "confused",
        "verwirrtheit", "verwirrt"
    ]
}
SYMPTOM_MAPPING["Burning sensation"].extend([
    "brennt",
    "burned",
    "burns"
])

SYMPTOM_MAPPING["Redness"].extend([
    "rote pünktchen"
])

SYMPTOM_MAPPING["Constipation"].extend([
    "haven't been to the toilet properly",
    "nicht richtig auf dem klo"
])

SYMPTOM_MAPPING["Dry mouth"].extend([
    "wie eine wüste"
])

SYMPTOM_MAPPING["Itching"].extend([
    "itch"
])

SYMPTOM_MAPPING.update({
    "Mental fog": [
        "alles wie im nebel",
        "brain fog",
        "mental fog"
    ],
    "Abnormal kidney values": [
        "nierenwerte sind gestiegen",
        "kidney values went up"
    ],
    "Metallic taste": [
        "metallgeschmack",
        "metallic taste"
    ],
    "Palpitations": [
        "herzrasen",
        "palpitations",
        "racing heart"
    ]
})

NEGATION_PATTERN = (
    r"\b(?:no|not|never|without|"
    r"kein|keine|keinen|keiner|keinem|"
    r"nicht|nie|ohne)\b"
)

def is_negated(text, match_start):

    preceding_text = text[:match_start]

    preceding_clause = re.split(
        r"[,.;!?]|\b(?:but|however|aber|jedoch|sondern)\b",
        preceding_text
    )[-1]

    preceding_words = preceding_clause.split()

    context = " ".join(preceding_words[-4:])

    return bool(re.search(NEGATION_PATTERN, context))


def extract_symptoms(comment_text):

    if not comment_text:
        return set()

    text = comment_text.lower()
    detected_symptoms = set()

    for symptom, keywords in SYMPTOM_MAPPING.items():

        for keyword in keywords:

            pattern = rf"\b{re.escape(keyword)}\b"

            for match in re.finditer(pattern, text):

                if not is_negated(text, match.start()):

                    detected_symptoms.add(symptom)
                    break

    return detected_symptoms

def aggregate_product_symptoms(flagged_comments):

    product_symptoms = {}

    for comment in flagged_comments:

        product_id = comment["product_id"]

        if product_id is None:
            continue

        symptoms = extract_symptoms(
            comment["comment_text"]
        )

        if product_id not in product_symptoms:
            product_symptoms[product_id] = Counter()

        product_symptoms[product_id].update(symptoms)

    return product_symptoms