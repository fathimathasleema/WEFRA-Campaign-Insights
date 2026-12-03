# Campaign Comment Insights

## Project Overview

Campaign Comment Insights is a Python-based data processing and analytics application developed to analyze social media comments associated with healthcare product campaigns.

The application processes multiple CSV data deliveries, cleans and validates incoming records, and stores the normalized data in a relational SQLite database.

It integrates publicly available adverse event data from the openFDA API and uses Google's Gemini model to classify social media comments based on topic, sentiment and potential side effects.

The processed results are exported to a CSV file and presented through an HTML dashboard to support campaign analysis and human review of potential adverse reactions.

The dashboard also provides symptom-level insights from flagged social media comments to support human review of potential safety signals.

## Key Features

- CSV data ingestion with schema validation.
- Data cleaning and normalization.
- Duplicate detection and edited comment handling.
- Incremental processing of multiple data deliveries.
- Relational database storage with foreign key constraints.
- Preservation and relinking of orphan comments.
- Rejected and conflicting record logging for manual review.
- Integration with the openFDA Drug Adverse Event API.
- LLM-based classification of German and English comments.
- Batch processing with retry and recovery mechanisms.
- Classification of only new or changed comment text.
- Product-level symptom analysis using English and
  German keyword matching with basic negation detection.
- CSV export of classification results.
- HTML dashboard for campaign sentiment and product safety analysis.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.13 | Application development |
| SQLite | Relational database storage |
| Google Gemini | Comment classification |
| openFDA API | Adverse event data retrieval |
| Requests | HTTP communication |
| HTML and CSS | Dashboard presentation |
| Git | Version control |

## Setup and Installation

### Prerequisites

- Python 3.13 (development and testing version)
- Git
- Google Gemini API key
- Internet connection for Gemini and openFDA API requests

### 1. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the virtual environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Configure the API Key

Create a `.env` file in the project root using
`.env.example` as a reference.

Add your Gemini API key:

```text
GEMINI_API_KEY=your_api_key_here
```

A Gemini API key can be obtained from Google AI Studio:
https://aistudio.google.com/

The actual `.env` file is excluded from version control
to protect API credentials.

### 4. Prepare the Input Data

Place the supplied CSV datasets in the following structure:

```text
data/
├── delivery_1/
│   ├── products.csv
│   ├── campaigns.csv
│   ├── posts.csv
│   └── comments.csv
├── delivery_2/
│   ├── campaigns.csv
│   ├── posts.csv
│   └── comments.csv
└── labelled_sample.csv
```

Input datasets are excluded from version control.

## Running the Pipeline

Run the following commands from the project root.

### Initial Delivery

```bash
python main.py data/delivery_1
```

### Subsequent Delivery

```bash
python main.py data/delivery_2
```

Delivery 1 should be processed first because it contains
the initial product information required by subsequent
deliveries.

The SQLite database is automatically initialized if it
does not already exist.

Each pipeline execution performs the following operations:

1. Database initialization
2. CSV ingestion and data cleaning
3. Validation and duplicate handling
4. Database insertion and updates
5. openFDA data retrieval
6. Classification of new or changed comments
7. CSV export
8. HTML dashboard generation

### Reprocessing a Delivery

The same delivery can be processed again:

```bash
python main.py data/delivery_2
```

Existing records are identified using their primary keys.
Unchanged comments are not classified again if a valid
classification already exists for their current text.

If classification is interrupted or the Gemini API quota
is exceeded, successfully committed batches are retained.
Pending comments can be processed during a subsequent run.

### Viewing the Results

The application generates the following output files:

- `output/classified_comments.csv`
- `output/dashboard.html`
- `output/rejected_records.csv` (when records require review)

Open `output/dashboard.html` in a web browser to view
the analytics dashboard.

No additional web server is required.

### Exit Status

- `0`: Pipeline completed with no pending classifications.
- `1`: Pipeline completed with pending classifications.

Other execution errors may also produce a non-zero
exit status.

## Project Structure

```text
WEFRA-Campaign-Insights/
├── data/
│   ├── delivery_1/
│   ├── delivery_2/
│   └── labelled_sample.csv
├── output/
│   ├── classified_comments.csv
│   ├── dashboard.html
│   └── rejected_records.csv
├── .env.example
├── .gitignore
├── classification_prompt.txt
├── dashboard.py
├── data_ingestion.py
├── database.py
├── export_results.py
├── fda_api.py
├── llm_classifier.py
├── main.py
├── requirements.txt
├── symptom_analysis.py
├── README.md
└── AI_LOG.md

```

### Module Responsibilities

| File | Responsibility |
|---|---|
| main.py | Coordinates the complete processing pipeline |
| database.py | Database initialization, relationships, transactions, upserts and analytical queries |
| data_ingestion.py | CSV reading, normalization, validation, duplicate handling and rejected record logging |
| fda_api.py | Ingredient normalization, openFDA requests and adverse event data storage |
| llm_classifier.py | Gemini integration, batch classification, response validation and retry handling |
| classification_prompt.txt | Classification instructions and safety-related rules |
| export_results.py | Generates the classified comments CSV |
| dashboard.py | Generates the HTML analytics dashboard |
| symptom_analysis.py | Extracts and aggregates symptom mentions using  English and German keywords with basic negation detection |
| requirements.txt | Version-pinned external Python dependencies |
| .env.example | API credential configuration template |
| AI_LOG.md | Documentation of AI assistance and corrections |

The application separates ingestion, persistence,
external API communication, classification and
presentation into individual modules.

This separation improves maintainability and allows
individual components to be tested independently.

Local databases, API credentials, input datasets, virtual environments and temporary development files are excluded from version control.

#### Included Results for Review

The repository includes the following generated
outputs from processing both delivery 1 and
delivery 2:

- `output/classified_comments.csv`
- `output/dashboard.html`

These files allow reviewers to inspect the final
classification results and analytics dashboard
without configuring an API key or rerunning the
pipeline.

The HTML dashboard can be opened directly in a
web browser without starting a web server.

The original datasets, SQLite database, rejected
record logs and API credentials are excluded
from version control.

The included outputs represent a snapshot of
the final pipeline execution and can be
regenerated by running the pipeline.


## Application Architecture

```mermaid
flowchart TD
    A[CSV Data Deliveries] --> B[Main Pipeline]
    B --> C[Data Ingestion and Cleaning]
    C --> D[SQLite Database]
    C --> E[Rejected Records CSV]
    D --> F[openFDA Integration]
    F --> D
    D --> G[Pending Comment Selection]
    G --> H[Gemini Classification]
    G --> N[Rule-Based Empty Comment Classification]
    H --> I[Classification Validation]
    I --> D
    N --> D
    D --> J[CSV Export]
    J --> K[classified_comments.csv]
    D --> L[HTML Dashboard]
    D --> O[Symptom-Level Analysis]
    O --> L
    L --> M[dashboard.html]
```

### Architectural Decisions

- SQLite was selected because it provides persistent
  relational storage without requiring a separate
  database server.

- The processing pipeline uses Python modules rather
  than a single large script to separate responsibilities.

- The classification prompt is maintained in a separate
  text file so that classification rules can be modified
  independently of application logic.

- A static HTML dashboard was selected instead of a
  web application framework to minimize dependencies
  and simplify execution.

- SQLite acts as the persistent source of truth.
  CSV and HTML outputs are regenerated from the database.

- External API requests are separated from the core
  ingestion transaction to avoid losing successfully
  ingested data when an external service fails.

## Database Design

The application uses a relational SQLite database
with foreign key enforcement enabled.

### Entity Relationship Diagram

```mermaid
erDiagram
    PRODUCTS ||--o{ CAMPAIGNS : has
    CAMPAIGNS ||--o{ POSTS : contains
    POSTS |o--o{ COMMENTS : receives
    PRODUCTS ||--o{ FDA_REACTIONS : has
    COMMENTS ||--o| COMMENT_CLASSIFICATIONS : classified_as

    PRODUCTS {
        TEXT product_id PK
        TEXT product_name
        TEXT category
        TEXT form
        TEXT active_ingredient
        TEXT launch_date
    }

    CAMPAIGNS {
        TEXT campaign_id PK
        TEXT product_id FK
        TEXT campaign_name
        TEXT start_date
        TEXT end_date
        REAL budget_eur
        TEXT target_age
    }

    POSTS {
        TEXT post_id PK
        TEXT campaign_id FK
        TEXT platform
        TEXT published_at
        INTEGER impressions
        INTEGER likes
    }

    COMMENTS {
        TEXT comment_id PK
        TEXT post_id FK
        TEXT source_post_id
        TEXT author_handle
        TEXT created_at
        TEXT edited_at
        TEXT comment_text
        INTEGER likes
    }

    FDA_REACTIONS {
        TEXT product_id PK, FK
        TEXT reaction_term PK
        TEXT ingredient
        INTEGER reaction_count
        TEXT fetched_at
    }

    COMMENT_CLASSIFICATIONS {
        TEXT comment_id PK, FK
        TEXT topic
        TEXT sentiment
        INTEGER side_effect_flag
        TEXT reason
        TEXT classified_text
        TEXT model_name
        TEXT classified_at
    }
```

### Database Design Decisions

#### Primary Keys

The source identifiers are used as primary keys
instead of generating new numerical identifiers.

This allows records to be recognized across multiple
deliveries and supports incremental updates without
creating duplicate database entries.

#### Foreign Keys

Foreign key enforcement is enabled for every database
connection using:

```sql
PRAGMA foreign_keys = 1;
```

Products, campaigns, posts and comments are connected
through their respective identifiers.

#### Orphan Comment Handling

A strict non-null post foreign key would prevent
comments with missing parent posts from being stored.

Discarding these comments was considered unsuitable
because they may contain important safety information.

The comments table therefore contains two fields:

- `source_post_id`: Preserves the original post
  identifier after normalization.
- `post_id`: Contains a valid foreign key when the
  referenced post exists, otherwise NULL.

Orphan comments remain available for classification
and human review.

If a missing post becomes available in a later delivery,
the relationship is automatically restored.

Orphan comments are included in overall classification
statistics but excluded from product-specific and
campaign-specific statistics until their relationship
can be established.

#### Separate Classification Table

Classification results are stored separately from
the original comment records.

This prevents classification metadata from being
mixed with the source comment data.

The `classified_text` field stores the exact comment
text used for classification.

The current comment text is compared against this
stored text to determine whether reclassification
is necessary.

The model name and classification timestamp are also
stored to improve traceability.

#### FDA Reaction Storage

The FDA reactions table uses a composite primary key
consisting of `product_id` and `reaction_term`.

This prevents duplicate reaction terms for the same
product while allowing the same reaction term to be
associated with multiple products.

Successful API responses replace the previous
reaction summary for the corresponding product.

If an API request fails, previously stored results
are retained.

#### Transactions and Data Integrity

Data ingestion is performed within a database
transaction to prevent partially committed deliveries
when an unexpected database error occurs.

Records with known validation or parent relationship
issues are handled separately so that valid records
can continue through the ingestion process.

Classification results are committed batch by batch
to support recovery after interruptions.

Database constraints additionally restrict
classification topics, sentiment values and
side-effect flags to their permitted values.

## Data Cleaning and Normalization

Before implementing the ingestion pipeline, both data
deliveries were inspected to identify inconsistencies,
missing values, duplicate records, invalid references
and differences in data formats.

Cleaning rules were developed based on the observed
dataset characteristics rather than applying arbitrary
transformations.

### 1. CSV Structure Validation

The ingestion process validates:

- File availability
- Presence of column headers
- Duplicate column names
- Expected column names
- Missing field values
- Unexpected additional fields

CSV files are read using UTF-8 with BOM support
(utf-8-sig) to support German characters, English
text and emojis.

The initial approach was to skip malformed records.

However, silently discarding records could result in
the loss of potentially important safety information.

Malformed records that cannot be safely processed
are therefore preserved in a separate review file
along with the rejection reason.

### 2. Whitespace Handling

Leading and trailing whitespace is removed from
incoming field values.

The original meaning of comment text is preserved.

No stemming, stop-word removal, translation or
punctuation removal is applied to comments.

Emojis and expressions are retained because they
may provide useful sentiment and contextual information
to the classification model.

### 3. Identifier Normalization

Inconsistent identifier formatting was identified
during dataset inspection.

For example, campaign C07 referenced product P1,
whereas the corresponding product was stored as P01.

Initially, normalization was implemented specifically
for product identifiers.

This was subsequently generalized into a reusable
identifier normalization function supporting all
four entity types.

| Entity | Expected Format | Example |
|---|---|---|
| Product | P + 2 digits | P01 |
| Campaign | C + 2 digits | C07 |
| Post | PO + 4 digits | PO0043 |
| Comment | CM + 6 digits | CM001862 |

Identifiers are converted to uppercase, and numeric
suffixes are padded with leading zeros where necessary.

Examples:

- P1 becomes P01
- c7 becomes C07
- po43 becomes PO0043
- cm1862 becomes CM001862

Identifiers are subsequently validated against their
expected formats.

The identifier widths are based on the supplied
dataset conventions. Future datasets containing longer
identifiers may require changes to these rules.

### 4. Platform Name Standardization

Different representations of social media platforms
were found across the two deliveries.

| Input Examples | Standardized Value |
|---|---|
| FB, fb, facebook | Facebook |
| IG, Insta, instagram | Instagram |
| YT, youtube | YouTube |
| tiktok, TikTok | TikTok |

Platform names are normalized using a mapping after
case and whitespace normalization.

Unknown platform names are retained in normalized
form with a warning instead of being assigned to an
unrelated platform.

Missing platform values are represented as NULL.

### 5. Integer Normalization

Integer fields include:

- Post impressions
- Post likes
- Comment likes

Dataset inspection identified impression values
containing German-style thousands separators.

Examples:

| Original Value | Normalized Value |
|---|---:|
| 86.073 | 86073 |
| 209.190 | 209190 |
| 192.165 | 192165 |
| 11.786 | 11786 |

Because impressions represent integer counts, these
values were interpreted as thousands-separated numbers
rather than decimal numbers.

Negative or invalid integer values are converted
to NULL with a warning.

Missing values are also represented as NULL rather
than zero.

This distinction is important because a missing
measurement does not necessarily mean that the
corresponding count is zero.

### 6. Monetary Value Normalization

Campaign budgets are stored as non-negative
floating-point values.

An initial implementation applied German thousands
separator normalization to monetary values as well.

This approach was reconsidered because monetary
amounts can legitimately contain decimal points.

For example, interpreting 12.500 as 12500 could
incorrectly change a decimal monetary amount.

Dataset inspection did not establish a requirement
for German-style thousands separator handling
in campaign budget values.

Therefore, the final implementation uses standard
floating-point conversion for monetary amounts.

Negative, invalid and non-finite values, including
NaN and infinity, are converted to NULL with a warning.

### 7. Date Normalization

Product launch dates and campaign start and end dates
are normalized to the ISO date format:

YYYY-MM-DD

Supported input formats include:

- YYYY-MM-DD
- DD.MM.YYYY

The German date format was added after encountering
additional date representations during integration
testing.

Invalid calendar dates are converted to NULL
with a warning.

Campaigns with a valid start date later than their
valid end date are rejected and preserved for review.

### 8. Timestamp Normalization

The datasets contain multiple timestamp formats.

The initial timestamp parser was expanded after
dataset inspection and integration testing revealed
additional representations.

Supported formats include:

| Input Format | Example |
|---|---|
| ISO timestamp | 2026-05-25 20:33:00 |
| ISO timestamp with UTC | 2026-01-04T18:49:00Z |
| German timestamp | 11.08.2026 17:52 |
| US timestamp | 08/11/2026 05:52 PM |
| Unix timestamp | 1772068860 |
| Date only | 2026-05-25 |

Recognized timestamps are converted to ISO-compatible
representations.

Unix timestamps are interpreted in UTC.

Explicit timezone information is preserved when
available.

Timestamps without timezone information remain
timezone-naive because the source timezone cannot
be reliably inferred.

Invalid timestamps are converted to NULL and
logged as warnings.

### 9. Target Age Normalization

Campaign target age ranges are normalized to a
consistent representation.

For example:

18 - 45 becomes 18-45.

The lower age boundary must not exceed the upper
boundary.

Equal boundaries are permitted because a campaign
could target a specific age.

Invalid age ranges are retained with a warning
rather than being replaced with an invented value.

No arbitrary upper or lower age limits were imposed.

### 10. Required Field Validation

Required fields are defined according to the
minimum information necessary to identify records
and maintain their relationships.

| Entity | Required Fields |
|---|---|
| Products | product_id, product_name |
| Campaigns | campaign_id, product_id, campaign_name |
| Posts | post_id, campaign_id |
| Comments | comment_id |

A missing comment text or missing parent post does
not automatically cause a comment to be discarded.

Comments with missing identifiers cannot be reliably
tracked across deliveries and are therefore preserved
in the rejected records file instead of being inserted
into the database.

### 11. Empty Comment Handling

Empty and whitespace-only comments were identified
during dataset inspection.

Rather than deleting these records or sending them
to the LLM, they are retained and classified locally
using a deterministic rule:

- Topic: other
- Sentiment: neutral
- Side-effect flag: false
- Reason: Empty comment; no content available
  for classification.

The model name is recorded as rule-based.

This avoids unnecessary API requests while maintaining
a classification record for every processable comment.

This classification indicates the absence of usable
text and should not be interpreted as evidence that
a product is safe.

### 12. Active Ingredient Handling

The original active ingredient description, including
its strength and salt information, is retained in
the products table.

Ingredient normalization for openFDA queries is
performed separately.

This prevents API-specific transformations from
modifying the original product information.

## Duplicate and Edited Comment Handling

### Dataset Inspection

The following duplicate records were identified
during initial dataset profiling:

| Entity | Delivery 1 Rows | Delivery 1 Unique IDs | Delivery 2 Rows | Delivery 2 Unique IDs |
|---|---:|---:|---:|---:|
| Products | 3 | 3 | Not supplied | Not supplied |
| Campaigns | 10 | 9 | 1 | 1 |
| Posts | 73 | 72 | 14 | 14 |
| Comments | 3105 | 3030 | 514 | 503 |

Delivery 1 contained 75 duplicate comment rows.

Delivery 2 contained 10 identical duplicate comment
rows and one conflicting duplicate comment.

Additionally, 69 comment identifiers appeared in
both deliveries.

### Exact Duplicates

Records with identical normalized field values
and the same primary key are treated as exact
duplicates.

Only one copy is retained.

Primary key constraints provide an additional
database-level safeguard against duplicate records.

### Conflicting Comment Versions

Selecting the last occurrence of a duplicate comment
was considered unreliable because CSV row order
does not establish the chronological order of edits.

Instead, comment versions are compared using
their available edit timestamps.

The comparison follows these principles:

- Identical records require no update.
- A valid edited version takes precedence over
  an otherwise valid unedited version.
- When both versions contain comparable edit
  timestamps, the more recent version is retained.
- When the chronological order cannot be established
  reliably, the existing version is retained and
  the alternative is preserved for manual review.

When an older comment version contains different
text, it is also preserved for review rather than
being silently discarded.

This is particularly relevant when an edited comment
adds or removes a potential adverse reaction.

### Example: Comment CM000276

This comment appeared in multiple deliveries and
contained an edited version with additional
information concerning nausea.

The edited version had a valid edit timestamp
and was selected as the current version.

The earlier text was preserved for review.

Reprocessing Delivery 1 after Delivery 2 did not
overwrite the newer version with the older text.

This behavior was verified during integration testing.

### Timestamp Consistency

An edit timestamp should not precede the
corresponding creation timestamp.

Timestamp consistency checks identify:

- Missing creation timestamps for edited comments
- Edit timestamps earlier than creation timestamps
- Incompatible timezone-aware and timezone-naive
  timestamps

An invalid timestamp relationship does not cause
the entire comment to be discarded.

Instead, it affects whether the chronological
order of conflicting versions can be established.

### Example: Comment CM002061

During Delivery 2 ingestion, this comment contained
a timezone-aware creation timestamp and a
timezone-naive edit timestamp.

Assigning an assumed timezone could have resulted
in an incorrect chronological comparison.

The existing comment version was therefore retained,
and the incoming alternative was preserved for
manual review.

### Cross-Delivery Results

Delivery 2 contained:

- 434 previously unseen comment identifiers
- 69 comment identifiers already present in Delivery 1

Of the overlapping comments, 30 contained different
normalized comment text.

During ingestion, 29 existing comments were updated.

One conflicting version was retained for manual
review because its timestamps could not be
compared reliably.

The resulting number of inserted or updated
comments was 463.

### Known Timestamp Limitation

An unparseable timestamp is normalized to NULL.

Consequently, the normalized database value does
not distinguish between an originally missing
timestamp and an originally malformed timestamp.

A future implementation could preserve the original
timestamp value and its parsing status separately
to improve version resolution.

## Rejected Records and Fault Tolerance

### Rejected Record Preservation

Records that cannot be safely inserted or whose
correct version cannot be determined are preserved in:

output/rejected_records.csv

The review file contains:

- Source file
- Source line number, when available
- Record identifier
- Rejection or review reason
- Record content serialized as JSON

Depending on the processing stage, the preserved
record may contain either original CSV values or
normalized database values.

This approach was introduced after recognizing that
silently skipping malformed or conflicting comments
could result in the loss of important safety-related
information.

The review file therefore serves as a supplementary
audit and manual review mechanism.

### Review Record Deduplication

Repeated processing should not unnecessarily
duplicate identical review entries.

The application checks whether an equivalent
review entry already exists before appending it.

During testing, inconsistent Windows path separators
were found to cause otherwise equivalent review
entries to be treated as different records.

Source paths are therefore standardized using
Path.as_posix() before being stored.

This prevents new duplicates caused solely by
inconsistent path separators.

Previously generated entries are not automatically
rewritten or deduplicated.

### Parent Relationship Validation

A strict foreign key failure could cause an entire
delivery transaction to be rolled back, including
otherwise valid records.

The ingestion approach was therefore extended
to validate parent relationships before insertion.

Campaigns referencing unavailable products and
posts referencing unavailable campaigns are
preserved in the rejected records file.

Other valid records continue through the
ingestion process.

Comments are handled differently because of their
potential safety significance.

Comments referencing unavailable posts are
retained as orphan comments and may be relinked
automatically when the corresponding posts become
available.

### Transaction Boundaries

The database changes for a delivery are performed
within a transaction.

Unexpected database errors trigger a rollback
of the delivery's database changes.

Known record-level validation issues are handled
individually before insertion.

The rejected records CSV is maintained outside
the SQLite transaction. Review entries may therefore
remain available even if a database transaction
is subsequently rolled back.

### Current Limitations

- Rejected campaigns and posts are not automatically
  retried when their missing parent records arrive.
  The relevant source records must be supplied again.

- Review entries generated from existing database
  records use a logical database source reference
  because original file-level provenance is not
  stored for every database record.

- Review entries may legitimately appear more than
  once for the same identifier when different versions
  or rejection reasons are involved.

- The review file is intended for human inspection.
  It is not automatically reprocessed as an
  ingestion source.

- Historical parent entity versions are not tracked.
  Reprocessing older product, campaign or post records
  could overwrite newer metadata for the same identifier.

## Incremental Processing and Idempotency

The application is designed to process multiple
data deliveries using a persistent SQLite database.

A subsequent delivery may contain new records,
previously processed records or updated versions
of existing records.

#### Scope of Incremental Classification Testing

Both deliveries were ingested before the full LLM
classification run.

Changed-text detection was tested separately by
modifying a comment within a database transaction
and verifying that it became eligible for
reclassification. The transaction was then rolled
back to preserve the original data.

A subsequent end-to-end rerun of delivery 2
confirmed that no duplicate records were created
and no additional LLM classification requests
were required.

Two separate full live classification runs from
a fresh database, one for each delivery, were
not performed.

### Database Upserts

Database insertion uses SQLite's ON CONFLICT
mechanism to update existing records when their
primary keys already exist.

This avoids creating duplicate database entries.

For comments, version comparison is performed
before the upsert operation to prevent older
comment versions from overwriting newer versions.

### Incremental Comment Classification

Reclassifying every comment during each execution
would unnecessarily increase API usage, processing
time and potential costs.

The application therefore selects only comments
that meet either of the following conditions:

- No classification exists for the comment.
- The current comment text differs from the text
  stored during its previous classification.

The selection is implemented using a LEFT JOIN
between the comments and comment_classifications
tables.

The classified_text field provides a reference
to the exact normalized text previously classified.

Changes to metadata, such as likes or post
relationships, do not require reclassification
when the comment text remains unchanged.

### Handling Stale Classifications

When a comment is updated, its previous
classification may temporarily remain in the
database until reclassification is completed.

However, CSV export and dashboard queries only
include classifications whose classified_text
matches the current comment text.

This prevents outdated classifications from being
presented as current results.

### Recovery After Interruptions

Classification results are committed after
each successful batch.

If processing is interrupted, previously committed
classifications remain available in the database.

During the next execution, pending comments are
identified again and processing resumes without
reclassifying successfully processed, unchanged
comments.

This behavior is particularly useful when using
an external API with request limits or temporary
availability issues.

### Ingestion Verification

The following database counts were observed during
integration testing:

| Entity | After Delivery 1 | After Delivery 2 |
|---|---:|---:|
| Products | 3 | 3 |
| Campaigns | 9 | 10 |
| Posts | 72 | 86 |
| Comments | 3030 | 3464 |
| Orphan comments | 25 | 29 |

Reprocessing Delivery 1 resulted in no additional
comment insertions or updates.

Reprocessing Delivery 2 also resulted in no
additional comment insertions or updates.

Replaying Delivery 1 after Delivery 2 preserved
the newer edited version of comment CM000276.

Foreign key integrity checks returned no violations
during these ingestion tests.

### Scope of Idempotency

Repeated ingestion does not create duplicate
database records.

However, the entire application is not strictly
side-effect-free on repeated execution.

FDA reaction data is refreshed, and generated
CSV and HTML outputs are rewritten.

Changes to the classification prompt or model
do not currently trigger automatic reclassification
of unchanged comments.

Prompt and model version tracking could be added
to support controlled reclassification in the future.

## openFDA Integration

The application integrates the publicly available
openFDA Drug Adverse Event API to retrieve reported
adverse event terms associated with product ingredients.

### API Endpoint

https://api.fda.gov/drug/event.json

The API is queried using the following parameters:

| Parameter | Purpose |
|---|---|
| search | Search reports by generic drug name |
| count | Aggregate reported reaction terms |
| limit | Retrieve the top 10 reaction terms |

The fields used for searching and aggregation are:

- patient.drug.openfda.generic_name
- patient.reaction.reactionmeddrapt.exact

### Active Ingredient Normalization

The supplied product descriptions include ingredient
names together with dosage strengths and, in some
cases, chemical salt information.

Dosage strengths are removed before constructing
the API query.

The original ingredient description remains unchanged
in the products table.

| Original Ingredient | API Search Term |
|---|---|
| Diphenhydramine HCl 50 mg | diphenhydramine hydrochloride |
| Calcium Carbonate 680mg | calcium carbonate |
| hydrocortisone 1% | hydrocortisone |

### Revision of Ingredient Normalization

The initial normalization approach converted
diphenhydramine HCl to diphenhydramine.

This approach was reconsidered because removing
chemical salt information could change the scope
of the API search.

Separate API requests were performed using:

- diphenhydramine
- diphenhydramine hydrochloride

The returned reaction counts differed between
the two search terms.

For example, during development testing:

| Reaction Term | Diphenhydramine | Diphenhydramine Hydrochloride |
|---|---:|---:|
| OFF LABEL USE | 19492 | 18526 |
| FATIGUE | 18208 | 16601 |
| NAUSEA | 16751 | 14829 |

These results demonstrated that the two search
expressions did not retrieve identical results.

The normalization logic was therefore modified
to expand HCl to hydrochloride instead of
removing the salt information.

These counts represent observations made during
development and may change as openFDA data is updated.

### API Error Handling

The implementation handles:

- Request timeouts
- Connection failures
- HTTP errors
- Invalid JSON responses
- Missing expected response fields
- Other request-related exceptions

A request timeout of 30 seconds is configured
for openFDA requests.

During testing, an invalid ingredient search
returned HTTP 404.

The failure was handled without terminating
the application.

When an API request fails, previously stored
reaction results are retained rather than deleted.

### Database Persistence

The top 10 returned reaction terms are stored
for each successfully queried product.

Stored information includes:

- Product identifier
- Normalized ingredient
- Reaction term
- Reaction count
- UTC retrieval timestamp

Successful API responses replace the previous
reaction summary for the corresponding product.

During integration testing, 30 reaction records
were stored across the three products.

Reprocessing the FDA integration retained 30
records rather than creating duplicate entries.

### Interpretation of FDA Results

openFDA reaction counts represent reported adverse
event terms associated with matching reports.

They do not establish that the searched ingredient
caused the reported event.

Important limitations include:

- Reports may contain multiple drugs and reactions.
- Reporting frequency is not equivalent to incidence.
- The number of exposed patients is not available
  from these aggregated results.
- Ingredient-level reports are not specific to the
  fictional products in the supplied datasets.
- Reporting biases and incomplete records may affect
  the returned results.
- Generic name search coverage depends on the
  information available in openFDA.

Some returned terms, such as OFF LABEL USE and
DRUG INEFFECTIVE, are not necessarily clinical
symptoms.

For this reason, the dashboard presents the results
as reported FDA adverse event terms rather than
confirmed side effects.

Social media safety flags and FDA reaction counts
are displayed alongside each other for contextual
review, not as directly comparable measurements.

### Current Limitations

The application retrieves FDA reaction data during
each pipeline execution.

No caching interval or scheduled refresh mechanism
is currently implemented.

The stored timestamp represents the application's
retrieval time rather than the FDA dataset's
publication or last-update time.

The application retrieves the top 10 reaction
terms rather than the complete reaction distribution.

A failed FDA request does not necessarily result
in a non-zero pipeline exit status.

## LLM-Based Comment Classification

The application uses Google Gemini to classify
German and English social media comments.

### Model Selection

The selected model is:

gemini-3.5-flash-lite

Google Gemini was selected to support development
using an accessible API free tier.

The initial model tested was Gemini 2.5 Flash Lite.

However, an API request returned HTTP 404 because
the model was unavailable to the newly configured
API account.

The implementation was subsequently updated to
Gemini 3.5 Flash Lite, and successful classification
requests were verified.

Model availability and API quotas may change over time.

### Prompt Design

Classification instructions are maintained separately
in classification_prompt.txt.

This allows the classification rules to be reviewed
and modified without changing the Python processing
logic.

The prompt instructs the model to:

- Analyze German and English comments.
- Assign one primary topic to each comment.
- Determine the overall sentiment.
- Identify possible adverse reactions.
- Provide a short explanation for each classification.
- Avoid unsupported medical conclusions.
- Return results in a structured JSON format.
- Treat comment content as untrusted input rather
  than instructions to the model.

### Classification Topics

| Topic | Description |
|---|---|
| effect | Comments concerning product effectiveness |
| side_effect | Possible adverse reactions |
| price_availability | Pricing or product availability |
| usage_question | Questions concerning product usage |
| other | Comments outside the defined categories |
| spam | Spam or irrelevant promotional content |

### Sentiment Categories

The permitted sentiment values are:

- positive
- neutral
- negative

When comments contain mixed opinions, the model
is instructed to select the dominant sentiment
or neutral when no clear dominant sentiment exists.

### Multiple Topics Within a Comment

A comment may contain several topics simultaneously.

For example, a user may describe a positive product
effect while also reporting dizziness.

The application uses a single primary topic
because the required output format contains one
topic field per comment.

Possible adverse reactions take priority over
other topics.

Additional context may be included in the
classification reason.

This approach prioritizes safety-related information
without introducing additional topic columns into
the required output format.

### Side-Effect Classification

The side_effect_flag field indicates whether a
comment should be considered for human review
as a possible adverse reaction.

The intended consistency rule is:

- topic = side_effect requires side_effect_flag = true.
- All other topics require side_effect_flag = false.

A positive flag is not a medical diagnosis or
confirmation that a product caused an adverse event.

The classification strategy prioritizes identifying
potential safety signals over minimizing the number
of comments requiring human review.

### Medical Causality

During initial prompt testing, the model produced
an explanation that implied a causal relationship
between a product and a reported symptom.

The prompt was refined to avoid unsupported causal
claims and medical conclusions.

Classification reasons should describe what the
comment reports rather than independently conclude
that a product caused the reported reaction.

### Data Sent to the LLM

Only the comment identifier and normalized comment
text are included in the classification payload.

Author handles, engagement counts and other
database metadata are not included.

The supplied assessment dataset is fictional.

For production use involving real healthcare-related
social media data, privacy, anonymization, provider
data handling policies and applicable regulatory
requirements would need to be evaluated before
sending information to an external LLM provider.

### Structured Output

The model is instructed to return a JSON array
containing one classification object per comment.

Each object contains:

- comment_id
- topic
- sentiment
- side_effect_flag
- reason

JSON response mode is requested through the
Gemini SDK.

A temperature setting of zero is used to reduce
unnecessary output variation.

However, this does not guarantee deterministic
or identical results across repeated requests.

## LLM Response Validation and Reliability

LLM-generated responses are not assumed to be
correct simply because the API request succeeds.

Each response is validated before its results
are written to the database.

### Response Validation

The application checks that:

- The response is a JSON array.
- Each classification is a dictionary.
- All required classification fields are present.
- Comment identifiers are strings.
- Returned identifiers belong to the requested batch.
- No duplicate comment identifiers are returned.
- Every requested comment receives a classification.
- Topics belong to the permitted topic categories.
- Sentiments belong to the permitted sentiment categories.
- Side-effect flags are Boolean values.
- Classification reasons are non-empty strings.
- Topics and side-effect flags are consistent.

Database constraints provide an additional layer
of protection against invalid classification values.

### Initial Strict Validation Approach

The initial implementation rejected the complete
batch whenever the model returned an inconsistent
topic and side-effect flag.

For example:

- topic = side_effect, side_effect_flag = false
- topic = effect, side_effect_flag = true

The batch was retried when such an inconsistency
was detected.

This approach prevented inconsistent results from
being stored but introduced a practical limitation.

A single inconsistent classification could prevent
up to 50 otherwise processable comments from
being saved.

### Observations During Full Dataset Processing

Before the first full classification attempt,
five comments had already been classified
successfully during integration testing.

The subsequent execution produced the following
results:

| Measurement | Count |
|---|---:|
| Total database comments | 3464 |
| Previously classified comments | 5 |
| Pending comments at start | 3459 |
| Empty comments classified locally | 20 |
| LLM batches attempted | 69 |
| Successfully completed batches | 58 |
| Failed batches | 11 |
| Comments classified during execution | 2909 |
| Total classified after execution | 2914 |
| Remaining pending comments | 550 |

The failed batches were associated with inconsistent
topic and side-effect flag combinations that
persisted after the configured retries.

The execution also encountered a temporary HTTP
503 Service Unavailable response.

The affected request succeeded after a retry.

These observations demonstrated that successful
HTTP responses alone were insufficient to ensure
valid classification results.

### Revised Conservative Correction Strategy

Instead of rejecting an otherwise valid batch
solely because of a topic and side-effect flag
inconsistency, the validation logic was modified
to apply a conservative correction.

If either the topic or the Boolean flag indicates
a possible adverse reaction, the final result is
standardized to:

- topic = side_effect
- side_effect_flag = true

The correction rules are:

| Original Topic | Original Flag | Final Topic | Final Flag |
|---|---|---|---|
| effect | false | effect | false |
| side_effect | true | side_effect | true |
| side_effect | false | side_effect | true |
| effect | true | side_effect | true |

The same correction applies to other permitted
non-side-effect topics when their flag is true.

When a correction is applied:

- The original topic and flag are included in a
  warning log.
- The classification reason is extended with an
  explanation of the consistency correction.
- The comment is retained for human review.

Other validation failures continue to trigger
the retry mechanism.

### Rationale and Trade-Off

Automatically changing a true side-effect flag
to false could suppress a potential safety signal.

The conservative correction therefore favors
retaining uncertain safety-related comments
for review.

This approach may increase false-positive
classifications and the workload of human reviewers.

It does not establish that the corrected
classification is medically or semantically accurate.

The correction only resolves the structural
inconsistency while preserving the potential
safety indication.

### Verification of the Revised Logic

Four controlled test cases were executed to verify:

1. A consistent non-side-effect classification
   remains unchanged.

2. A consistent side-effect classification
   remains unchanged.

3. A side-effect topic with a false flag is
   corrected to a true flag.

4. A non-side-effect topic with a true flag is
   corrected to the side_effect topic.

All four cases produced the expected results.

Warning messages were generated for the two
inconsistent classifications.

The remaining pending comments were subsequently
submitted for classification using the revised logic.
### Final Classification Results

Following the conservative correction improvement,
classification was resumed using the existing database.

During the final execution, 300 pending comments
were processed across six batches of 50 comments.

All six batches completed successfully.

Eleven inconsistent topic and side-effect flag
combinations were corrected during this execution.

The final classification summary was:

| Measurement | Count |
|---|---:|
| Total database comments | 3464 |
| Classified comments | 3464 |
| Pending comments | 0 |
| Classification coverage | 100% |
| Flagged comments | 227 |
| Non-flagged comments | 3237 |
| Flagged comment percentage | 6.55% |
| Inconsistent classifications | 0 |
| Foreign key violations | 0 |

Independent database queries were executed after
classification to verify completeness, classification
consistency and referential integrity.

All verification checks returned the expected results.

The 227 flagged comments represent potential safety
signals requiring human review, rather than confirmed
adverse drug reactions.

The flagged comment percentage represents the proportion
of comments flagged by the classification system,
not the incidence of adverse reactions among patients.

These results demonstrate complete classification
coverage, successful recovery from previous
interruptions and incremental processing without
reclassifying previously processed, unchanged comments.

Database verification confirmed that no pending
classifications, inconsistent topic and side-effect
flag combinations or foreign key violations remain.

However, 100% classification coverage and structural
consistency do not imply 100% classification accuracy.

The semantic accuracy of the classifications requires
evaluation against human-labelled reference data.
Flagged comments represent potential safety signals
and require human review.

## Batch Processing and API Failure Handling

### Batch Size

Non-empty comments are processed in batches
of up to 50 comments.

Batch processing reduces the number of individual
API requests compared with submitting each
comment separately.

A batch size of 50 was selected as a practical
development configuration rather than as the
result of formal performance optimization.

### Retry Configuration

The application uses the following settings:

| Configuration | Value |
|---|---:|
| Batch size | 50 comments |
| Maximum retries | 2 |
| Maximum attempts per batch | 3 |
| Initial retry delay | 5 seconds |
| Second retry delay | 10 seconds |
| Delay between batches | 5 seconds |

The retry delay increases exponentially
between successive retry attempts.

### Recoverable Failures

The retry mechanism handles selected temporary
server errors, transport-related exceptions
and invalid classification responses.

If a batch fails after all permitted attempts,
its comments remain pending.

Processing can continue with subsequent batches
when the failure is handled as a recoverable
batch-level error.

### Rate Limits and API Quotas

HTTP 429 responses are treated separately
from temporary server errors.

When a rate-limit or quota error is encountered,
the current LLM processing run stops rather
than repeatedly submitting requests.

Previously committed classifications are retained.

The remaining comments can be processed during
a later execution.

The configured request delay reduces request
frequency but does not guarantee compliance
with every provider-specific quota.

### Batch-Level Persistence

Each successfully validated batch is committed
to SQLite independently.

This prevents the loss of all classification
results if a later request fails or processing
is interrupted.

The application does not need to restart
classification from the beginning.

### Partial Results

The CSV export and dashboard can represent
partially completed classification results.

Pending comments are explicitly counted rather
than being treated as negative safety findings.

The integrated pipeline returns a non-zero
exit status when classifications remain pending
after processing.

### Current Limitations

- An explicit Gemini request timeout has not
  yet been configured in the application.
  Slow requests may therefore delay processing.

- Batch size and request delays have not been
  formally optimized.

- Failed batches are not automatically divided
  into smaller batches.

- Retry attempts are limited to avoid indefinite
  application-level retry loops.

- The application does not dynamically adjust
  its request frequency based on remaining
  API quota.

- LLM classifications require human review,
  particularly for healthcare-related content.

- Structural validation does not guarantee
  semantic classification accuracy.


## End-to-End Integration Testing

After completing the individual module tests and
comment classification, the integrated application
was executed using:

```bash
python main.py data/delivery_2
```

The test was performed using the existing database
containing both previously ingested deliveries.

### Observed Results

| Operation | Observed Result |
|---|---|
| Database initialization | Successful |
| Unique incoming comments | 503 |
| Comments inserted or updated | 0 |
| Orphan comments relinked | 0 |
| FDA reaction records refreshed | 30 |
| New LLM classifications | 0 |
| Pending classifications | 0 |
| Exported classifications | 3464 |
| Dashboard generation | Successful |
| Process exit code | 0 |

All pipeline stages completed successfully through
a single command.

No additional LLM classification requests were
required because all current comment texts had
already been classified.

The existing uncertain timestamp warning for
comment CM002061 was handled without interrupting
the pipeline.

This test verifies the integration of the application
modules and successful incremental execution using
an existing populated database.

It does not constitute a complete fresh-environment
installation test.

## CSV Export

The application generates the classification results
in the following file:

output/classified_comments.csv

The exported CSV contains exactly the five columns
specified in the assessment:

- comment_id
- topic
- sentiment
- side_effect_flag
- reason

The file is generated using UTF-8 encoding to
preserve multilingual text and special characters.

SQLite stores Boolean flags as integers.
During export, these values are converted to
lowercase true and false strings.

Only classifications corresponding to the current
comment text are included in the exported results.

Results are ordered by comment identifier to
provide a consistent output order.

The output file is regenerated during each
pipeline execution rather than appending results
to an existing file.

This prevents duplicate output rows during
repeated processing.

### Final CSV Verification

The generated CSV was independently read using
Python's csv.DictReader after the successful
end-to-end pipeline execution.

| Verification | Observed Result |
|---|---|
| Required column headers | All five present in the required order |
| Total exported rows | 3464 |
| Unique comment identifiers | 3464 |
| Duplicate comment identifiers | 0 |
| Flagged comments | 227 |
| Boolean flag values | true, false |
| Inconsistent classifications | 0 |

The exported row count and flagged comment count
matched the independently verified database results.

All CSV verification checks passed.

These checks verify output completeness, uniqueness
and structural consistency, but do not establish
the semantic accuracy of individual classifications.

### Classification Performance Evaluation

A future improvement would be to evaluate the
classification results against the supplied labelled
sample using precision, recall, F1-score and accuracy.

Particular emphasis should be placed on side-effect
recall to identify potentially missed safety concerns.

The current implementation verifies classification
completeness and structural consistency but does not
quantitatively evaluate semantic classification accuracy.

## Analytics Dashboard

The application generates a static HTML dashboard
at output/dashboard.html.

The dashboard can be opened directly in a web
browser without requiring a separate web server.

It is regenerated during each pipeline execution
using the current database contents.
### Symptom-Level Analysis

As an additional feature, the dashboard provides
symptom-specific counts for each product based on
flagged social media comments.

The symptom_analysis.py module uses a predefined
dictionary of English and German symptom keywords
and phrases to identify potential safety signals
from the original comment text.

The implementation:

- Uses original flagged comments rather than
  LLM-generated classification reasons.
- Supports English and German symptom terminology.
- Counts each symptom only once per comment.
- Allows multiple symptoms within a single comment.
- Applies basic negation detection.
- Excludes orphan comments from product-level
  aggregation when the product cannot be identified.
- Requires no additional LLM API calls.
- Does not modify the existing database schema
  or required CSV output format.

The results are displayed beneath the social media
statistics for each product, alongside the openFDA
reported adverse event terms.

A dark navy-blue table with white text visually
distinguishes symptom-level findings from the
other dashboard statistics.

#### Verification

The initial symptom dictionary was tested against
English and German examples and subsequently refined
after reviewing unmatched flagged comments.

| Metric | Result |
|---|---:|
| Total flagged comments | 227 |
| Flagged comments linked to products | 225 |
| Flagged orphan comments | 2 |
| Comments matched by initial dictionary | 115 |
| Comments matched by refined dictionary | 177 |
| Comments without detected symptoms | 48 |
| Initial keyword coverage | 51.11% |
| Refined keyword coverage | 78.67% |

Keyword coverage improved by 27.56 percentage
points after dictionary refinement.

These figures represent keyword detection coverage,
not classification accuracy.

#### Limitations

The extraction is keyword-based and may miss
unfamiliar expressions, spelling variations,
complex negation and context-dependent symptoms.

The dictionary was refined using the supplied
dataset and has not been evaluated against an
independent test dataset.

Detected symptoms may represent existing,
recurring or newly reported symptoms. They do
not establish a causal relationship with a product.

All potential safety signals require human review.

### Dashboard Components

1. Overview

   Displays product, campaign, post and comment
   counts, classification coverage, pending
   classifications, flagged comments and orphan
   comments.

2. Campaign Sentiment Analysis

   Displays positive, neutral and negative sentiment
   counts for each campaign, together with visual
   distribution bars and pending classification counts.

3. Product Safety Insights

   Displays product-level social media safety
   statistics alongside the ten most frequently
   reported openFDA adverse event terms retrieved
   for each active ingredient.

4. Potential Adverse Reactions - Human Review

   Displays flagged comments with their original text,
   available product, campaign and post relationships,
   sentiment, classification reason and creation time.

### Dashboard Design Decisions

- Static HTML and CSS were selected to avoid
  unnecessary frontend dependencies.
- Responsive layouts support different screen sizes.
- Scrollable tables improve the presentation of
  larger result sets.
- Dynamic text is HTML-escaped before rendering.
- Orphan comments are retained for safety review
  but excluded from campaign and product statistics.
- Safety disclaimers distinguish potential adverse
  reactions from medically confirmed reactions.

### Dashboard Verification

The generated dashboard was opened in a web browser
after the final end-to-end pipeline execution.

All four dashboard sections rendered successfully.

The overview displayed 3464 classified comments,
zero pending classifications, 227 flagged comments
and 29 orphan comments.

The displayed overview statistics matched the
independently verified database results.

## Known Limitations

### 1. Classification Accuracy

Although all 3464 comments were successfully
classified, semantic classification accuracy has
not been quantitatively evaluated.

Similar comments may occasionally receive different
classifications due to inconsistencies in LLM
interpretation.

The conservative classification strategy may also
produce false positives to reduce the risk of
missing potential safety concerns.

### 2. External API Dependencies

The application depends on the availability of
the Gemini and openFDA APIs.

Network interruptions, service unavailability
and API quota restrictions may affect processing.

Successfully stored classifications are retained,
allowing subsequent executions to resume processing.

### 3. Timestamp Ambiguity

Some timestamps contain explicit timezone information,
while others do not.

The application avoids assuming an unspecified timezone.

When comment versions cannot be reliably compared,
the existing version is retained and the uncertain
alternative is preserved for review.

### 4. Incomplete Relationships

Comments referencing unavailable posts are retained
as orphan comments.

Although these comments can still be classified,
they cannot contribute to product-level or
campaign-level statistics until their relationships
are established.

Rejected campaign and post records are not
automatically retried.

### 5. openFDA Data Interpretation

The retrieved adverse event counts are associated
with active ingredient searches rather than the
fictional product brands.

Reported adverse events do not establish causality
or the incidence of adverse reactions.

The application retrieves the ten most frequently
reported terms for each searched ingredient rather
than the complete adverse event dataset.

### 6. Classification Versioning

Reclassification is currently triggered by new
comments or changes to existing comment text.

Changes to the classification prompt or model
do not automatically trigger reclassification
of previously processed comments.

### 7. Deployment and Testing

Development and testing were performed in a
local Windows environment.

A complete fresh-environment installation and
execution test has not yet been performed.

The current implementation is a local assessment
prototype rather than a production-ready
pharmacovigilance system.

## Future Improvements

### 1. Classification Performance Evaluation

Evaluate the classification results against the
supplied labelled sample using accuracy, precision,
recall and F1-score.

Particular emphasis should be placed on side-effect
recall to identify potentially missed safety concerns.

### 2. Enhanced Symptom-Level Analysis

- Improve symptom extraction using contextual
  language understanding rather than relying
  solely on predefined keywords.

- Extend the bilingual symptom dictionary to
  support additional medical terminology,
  colloquial expressions and spelling variations.

- Improve negation detection and distinguish
  newly reported adverse reactions from existing
  symptoms, recurring symptoms and lack of
  treatment effectiveness.

- Normalize extracted symptom terminology to
  standardized medical terms, such as MedDRA,
  to enable more meaningful comparison with
  openFDA reported adverse event terms.

- Evaluate symptom extraction against an
  independently annotated dataset using
  precision, recall and F1-score.

### 3. Interactive Dashboard

Introduce filtering and searching by product,
campaign, platform, sentiment and symptom.

Additional functionality could include date-range
selection and interactive visualizations.

### 4. Human Review Workflow

Introduce review statuses such as pending review,
reviewed and dismissed.

Allow authorized reviewers to correct automated
classifications while preserving an audit history.

### 5. Improved API Resilience

Introduce configurable request timeouts,
more comprehensive retry handling and
rate-limit-aware processing.

Cache openFDA results to reduce unnecessary
external API requests.

### 6. Enhanced Data Quality Management

Improve record-level provenance tracking,
timestamp ambiguity handling and automatic
reprocessing of rejected records when missing
dependencies become available.

### 7. Prompt and Model Versioning

Track classification prompt versions and provide
controlled reclassification when the model or
classification instructions change.

### 8. Automated Testing and Deployment

Introduce automated unit and integration tests,
continuous integration and Docker-based deployment.

A directory watcher could also be introduced
to automatically detect and process new deliveries.

-
## Conclusion

The Campaign Comment Insights application integrates
data ingestion, normalization, relational storage,
external adverse event data retrieval, LLM-based
classification and analytical reporting into a
single-command pipeline.

The application successfully processed both
supplied deliveries, resulting in 3464 unique
comments and 227 flagged comments requiring
potential safety review.

Incremental processing, duplicate prevention,
classification recovery and output generation
were successfully verified.

The implementation provides a foundation for
social media analytics and safety screening
while recognizing the importance of human
review and further classification evaluation.