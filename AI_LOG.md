# AI Usage Log — Campaign Comment Insights

## 1. AI Tools Used

### ChatGPT — OpenAI

ChatGPT was used as a development assistant throughout the assessment.

Its assistance included:

- Understanding the assessment requirements.
- Planning the implementation in manageable stages.
- Learning Python, SQLite and Git concepts.
- Exploring the supplied datasets.
- Designing the relational database.
- Generating and reviewing code.
- Discussing alternative implementation approaches.
- Identifying potential data quality issues.
- Debugging errors and unexpected results.
- Preparing test cases and interpreting test results.
- Developing the classification prompt.
- Designing the analytical dashboard.
- Preparing project documentation.

Development was carried out incrementally. Suggested implementations were executed locally, and their outputs were examined before proceeding to subsequent stages.

Several initial AI suggestions were questioned, modified or rejected during development.

### Google Gemini

Google Gemini was used within the application to classify German and English social media comments.

The final model selected was `gemini-3.5-flash-lite`.

The model generates:

- Comment topic
- Sentiment
- Side-effect flag
- Classification reason

Gemini output is validated before being stored in the database.

Only the comment identifier and comment text are included in the classification input. Author handles and unrelated database metadata are not included.

## 2. Important Technical Discussions and Decisions

### 2.1 Project Setup and Learning Approach

The project was developed using Python, SQLite, VS Code, Git and a Python virtual environment.

Since my previous professional development experience was primarily in IBM i and RPGLE, ChatGPT also assisted me in understanding Python-specific concepts.

These included:

- Dictionaries, lists, sets and tuples.
- List and dictionary comprehensions.
- Regular expressions.
- Exception handling.
- Function arguments and return values.
- Direct execution versus module imports.
- The `if __name__ == "__main__"` condition.
- Generators and the `yield` keyword.
- SQLite transactions and parameterized SQL statements.

The implementation was divided into separate modules to improve readability, maintainability and separation of responsibilities.

Git commits were created incrementally during development.

### 2.2 Dataset Inspection Before Implementation

An initial database structure was created before the actual datasets became available.

After receiving the supplied datasets, their headers, identifiers, relationships, missing values, duplicate records and formatting inconsistencies were examined using Python.

The initial database schema was subsequently revised to reflect the actual dataset structure.

A temporary database containing an initial test record was replaced with the revised database structure.

The supplied datasets were treated as the primary basis for data-cleaning decisions rather than relying exclusively on assumptions from the assessment description.

### 2.3 Identifier Normalization

The dataset contained identifiers such as P01, C01, PO0001 and CM001862.

A campaign record also contained the inconsistent product identifier P1.

The initial discussion focused on correcting product identifiers. I questioned whether similar inconsistencies could occur in campaign, post and comment identifiers.

The resulting implementation uses a reusable identifier normalization function with configurable prefixes and numeric widths.

Identifiers are stored as TEXT to preserve their prefixes and leading zeros.

Invalid identifiers are subsequently checked through validation rather than being silently accepted.

### 2.4 Numeric Normalization

During dataset inspection, some impression counts contained values such as 86.073 and 209.190.

These were interpreted as German-style thousands-separated integer values.

However, applying the same conversion to monetary amounts could incorrectly transform legitimate decimal values.

Separate normalization functions were therefore implemented for integer counts and monetary amounts.

Integer counts support the observed thousands-separator format, while monetary amounts use standard floating-point conversion.

Negative, invalid and non-finite numeric values are handled through validation and warnings rather than being replaced with arbitrary values.

Missing numeric values are represented as NULL instead of zero.

### 2.5 Platform and Date Normalization

Different platform representations were observed, including FB, Facebook, IG, Instagram, YT and YouTube.

A mapping-based normalization approach was implemented to standardize recognized platform names.

Unknown platform values are retained in normalized form with a warning rather than automatically discarded.

The supplied datasets also contained multiple date and timestamp formats.

The implementation was extended during testing to support ISO timestamps, Unix timestamps, German date formats and observed American-style timestamps.

Explicit timezone information is preserved. An unspecified timezone is not automatically assumed.

### 2.6 Preserving Invalid and Rejected Records

An initial validation approach involved skipping records that failed validation.

I raised the concern that discarded comments might contain important safety-related information.

Instead of silently losing such records, we introduced a separate rejected-record output file:

`output/rejected_records.csv`

This file preserves rejected records and relevant rejection reasons for further investigation.

The approach was also extended to uncertain or superseded comment versions.

Repeated identical review entries are avoided through duplicate checking.

This was an important design decision because data-cleaning failures should not automatically result in the loss of potentially relevant safety information.

### 2.7 Duplicate Records and Edited Comments

The datasets contained exact duplicate records as well as edited comment versions.

Exact duplicates are removed using entity identifiers and record comparisons.

For conflicting comment versions, edit timestamps are examined to determine whether an incoming version is newer.

The application does not simply assume that the last CSV row is the latest version.

A real example was comment CM000276, where an edited version contained additional information about nausea.

The newer version was retained, ensuring that the additional potential adverse reaction was available for classification.

Reprocessing Delivery 1 after Delivery 2 was also tested to confirm that the newer version was not overwritten by an older version.

### 2.8 Ambiguous Timestamp Handling

A timestamp inconsistency was identified for comment CM002061.

Its creation timestamp contained timezone information, while its edit timestamp did not.

Direct comparison of these timestamps was therefore unreliable.

Rather than assigning an arbitrary timezone or automatically accepting the incoming version, the application retains the existing version and preserves the uncertain alternative for review.

Invalid timestamp relationships, including an edit timestamp preceding the creation timestamp, are also treated conservatively when comparing comment versions.

The uncertain timestamp warning was observed again during the final pipeline execution, without interrupting processing.

### 2.9 Orphan Comments and Relational Integrity

Some comments referenced posts that were unavailable in the supplied datasets.

Discarding these comments could result in missing potential safety concerns.

The database therefore stores both:

- `post_id`: the validated relational reference, which may be NULL.
- `source_post_id`: the original post identifier supplied in the dataset.

This preserves the original relationship information without violating SQLite foreign-key constraints.

Orphan comments remain available for classification and safety review.

A relinking mechanism was implemented so that an orphan comment can be connected to its post if that post becomes available in a later delivery.

The relinking mechanism was tested using a temporary database transaction, which was subsequently rolled back.

### 2.10 Fault-Tolerant Delivery Processing

We discussed whether an invalid campaign or post relationship should cause the entire delivery to fail.

A fault-tolerant approach was selected.

Records with unavailable required parent entities are preserved in the rejected-record output, while valid records continue through ingestion.

Database transactions are used to protect relational database updates.

A controlled test containing one valid post and one post referencing an unavailable campaign confirmed that the valid record was accepted and the invalid record was preserved for review.

Rejected parent records are not currently retried automatically.

### 2.11 Incremental Processing

The assessment requires repeated processing without duplicate records and unnecessary LLM requests.

The application uses primary keys, record comparison and SQLite upsert operations to support incremental ingestion.

For classification, the current comment text is compared against the text stored with its previous classification.

Only new comments or comments whose text has changed require classification.

Changes to unrelated metadata do not automatically trigger additional LLM requests.

The first delivery resulted in 3030 unique comments.

The second delivery resulted in 434 new comments and 29 accepted comment updates, producing a cumulative total of 3464 unique comments.

Repeated processing of Delivery 2 resulted in zero additional comment insertions or updates.

## 3. openFDA Integration Decisions

### 3.1 Understanding the External Data

ChatGPT assisted in understanding the openFDA drug adverse event API, its query parameters and the meaning of returned reaction counts.

The API was tested directly before being integrated into the application.

The retrieved data represents reported adverse event terms associated with ingredient searches.

These counts do not establish that the ingredient caused the reported events.

The fictional product names were not used as the primary search terms. Instead, the active ingredients were extracted and normalized for API queries.

### 3.2 Ingredient Normalization and Chemical Identity

The supplied ingredient values contained dosage strengths and chemical naming variations.

The initial AI suggestion normalized Diphenhydramine HCl to diphenhydramine.

I questioned whether removing the hydrochloride designation was scientifically appropriate and whether the two search terms would return equivalent results.

Both terms were tested against the openFDA API.

The results were different. For example, the returned count for NAUSEA was 16751 for the diphenhydramine query and 14829 for the diphenhydramine hydrochloride query at the time of testing.

The implementation was therefore revised to expand HCl to hydrochloride rather than removing the salt designation.

Dosage strengths are removed from search terms, but the relevant ingredient identity is preserved.

### 3.3 API Failure Handling

The implementation includes handling for network failures, timeouts, HTTP errors and invalid API responses.

An invalid ingredient search was tested and returned an HTTP 404 response, which was handled without attempting to store an invalid result.

Successful FDA results are stored separately from social media classifications.

A failed retrieval does not intentionally replace previously stored successful results with an empty result set.

The final integration test successfully refreshed ten reaction terms for each of the three products.

### 3.4 Interpretation of FDA Reaction Terms

During development, the API returned terms such as OFF LABEL USE and DRUG INEFFECTIVE.

We discussed why these terms are not necessarily individual physical symptoms.

Consequently, the dashboard describes the retrieved information as reported adverse event terms rather than confirmed side effects.

The dashboard also includes a disclaimer explaining that reported events do not establish causality or adverse reaction incidence.

## 4. LLM Classification Decisions

### 4.1 Model Selection

Google Gemini was selected because it provided an accessible free-tier API option for the assessment.

An initial attempt to use Gemini 2.5 Flash-Lite returned an availability error for the API account.

The model selection was revised to `gemini-3.5-flash-lite`, which was successfully tested.

The API key is stored in a local environment file rather than being hardcoded into the source code.

An example environment file is provided for configuration.

### 4.2 Prompt Development

The classification prompt was developed and refined through discussions with ChatGPT.

The prompt is stored separately from the Python implementation.

Important decisions included:

- Supporting both German and English comments.
- Restricting topics and sentiments to the required categories.
- Returning one primary topic per comment.
- Prioritizing potential adverse reactions over other topics.
- Providing a short classification reason.
- Avoiding unsupported medical conclusions.
- Treating comment text as untrusted input.
- Returning structured JSON output.

We also discussed comments containing multiple topics or mixed sentiments.

When a comment contains both a positive product experience and a possible adverse reaction, the safety-related topic takes priority.

### 4.3 Medical Causality

During initial classification testing, AI-generated reasoning could imply a stronger causal relationship than the comment itself established.

The classification instructions were refined to distinguish reported symptoms and possible adverse reactions from medically confirmed reactions.

The application is intended to identify potential safety signals for human review, not to establish medical diagnoses or causality.

### 4.4 Empty Comments

Empty comments are retained to preserve dataset completeness.

However, sending empty content to an external LLM provides no meaningful classification benefit.

A deterministic local classification is therefore applied:

- Topic: other
- Sentiment: neutral
- Side-effect flag: false

A corresponding reason explains that no comment content was available.

This avoids unnecessary API requests.

### 4.5 Structured Response Validation

The LLM response is validated before database insertion.

Validation includes checking:

- Expected response structure.
- Required classification fields.
- Valid comment identifiers.
- Missing or duplicate classifications.
- Allowed topic and sentiment values.
- Boolean side-effect flags.
- Non-empty classification reasons.

The relationship between the side-effect topic and side-effect flag is also enforced through database constraints.

### 4.6 Conservative Safety Classification

The initial validation strategy rejected entire batches when the LLM returned inconsistent side-effect topics and flags.

During actual classification, this caused repeated batch failures.

The first full classification attempt left 550 comments pending.

We discussed whether inconsistent records should be rejected, automatically marked as non-side-effect comments or conservatively retained for review.

The final approach sets the topic to side_effect and the flag to true whenever either field indicates a possible adverse reaction.

The correction is logged, and an explanatory note is appended to the classification reason.

This decision prioritizes recall-oriented safety screening but may introduce additional false positives.

It does not establish that the corrected classification is medically or semantically accurate.

### 4.7 Batch Processing and Recovery

Classification requests are processed in batches to reduce the number of external API requests.

Retry handling was implemented for selected temporary failures and invalid responses.

Successful batches are stored incrementally.

During development, classification was interrupted and some batches failed validation.

Subsequent executions resumed processing the remaining comments rather than restarting the entire classification process.

The final classification run processed the remaining 300 comments in six batches.

Eleven topic/flag consistency corrections were logged during that final run.

Independent database verification subsequently confirmed that all 3464 comments had classifications and no comments remained pending.

## 5. Reporting and Dashboard Decisions

### 5.1 CSV Export

The classification CSV was designed to match the five required assessment columns exactly.

SQLite Boolean values are converted to lowercase true and false strings during export.

The output is regenerated rather than appended during repeated pipeline executions.

Only classifications corresponding to the current comment text are exported.

The final exported file was independently verified to contain 3464 unique comment identifiers, 227 flagged comments and zero topic/flag inconsistencies.

### 5.2 Dashboard Implementation

A static HTML and CSS dashboard was selected instead of introducing a separate frontend framework or web server.

The dashboard includes:

- Overall dataset statistics.
- Campaign-level sentiment analysis.
- Product-level safety insights.
- openFDA reaction terms and counts.
- Flagged comments requiring human review.

The visual design was refined through discussions about typography, colors, layout and readability.

Scrollable tables were selected to accommodate the larger flagged-comment dataset.

Orphan comments are included in the overall statistics and safety review but excluded from campaign and product statistics where their relationships cannot be established.
### Additional Dashboard Design Decisions

I chose to retain the existing social media
summary metrics and display symptom-level
counts underneath them.

The openFDA results remain alongside the
social media analysis for each product.

I requested a dark navy-blue symptom table
with white text to visually distinguish the
additional safety analysis while maintaining
consistency with the dashboard header.

ChatGPT assisted with the HTML integration
and CSS modifications.

These styling changes do not affect the
underlying calculations or classification logic.



### 5.3 Safety Terminology

We discussed whether the dashboard should describe the 227 flagged comments as potential side effects.

A single comment may contain several symptoms, and the system does not establish medically confirmed adverse reactions.

The wording Flagged Comments was selected to communicate that the displayed metric counts comments rather than individual symptoms.

### 5.4 Additional Features Considered and Implemented

We discussed introducing symptom-level extraction
and counting how frequently individual symptoms
were mentioned in flagged social media comments.

Initially, we considered introducing additional
symptom extraction and normalization logic,
potentially supported by a separate relational table.

However, I decided to implement a lightweight
keyword-based approach without introducing
additional database tables or LLM API calls.

The feature was implemented in symptom_analysis.py
and integrated into dashboard.py.

The implementation supports English and German
symptom terminology, basic negation detection
and product-level aggregation. Each symptom is
counted only once per comment, while a single
comment may contain multiple symptoms.

I chose to display these results underneath the
existing social media summary metrics for each
product, alongside the openFDA reported adverse
event terms.

The existing database schema and required CSV
output format remain unchanged.

We also discussed evaluating classification
performance using the supplied labelled sample.

Considering the assessment deadline, formal
classification evaluation was deferred to
future work.

More advanced symptom extraction, medical
terminology normalization and independent
evaluation were also identified as potential
future improvements.

### Corrections During Symptom Analysis

#### Negation Handling

The initial keyword-matching implementation
identified symptom words without considering
whether the symptom was explicitly denied.

For example, "I had no nausea" was incorrectly
identified as a nausea mention during testing.

The implementation was improved by checking
preceding words for common English and German
negation expressions.

Clause boundaries were also considered to
distinguish statements such as:

"No nausea, but I felt dizzy."

This remains a heuristic approach and does not
fully resolve complex linguistic negation.

#### Insufficient Keyword Coverage

The initial symptom dictionary matched only
115 of 225 product-linked flagged comments.

I reviewed examples of unmatched comments
to identify missing terminology and expressions.

Examples included:

- "Mund wie eine Wüste" for dry mouth.
- "rote Pünktchen" for redness.
- "Herzrasen" for palpitations.
- "Metallgeschmack" for metallic taste.
- "alles wie im Nebel" for mental fog.

The dictionary was extended to include these
expressions and additional safety-related terms.

After refinement, 177 of 225 product-linked
flagged comments contained recognized symptom
or safety signal keywords.

Keyword coverage increased from 51.11% to 78.67%.

This improvement represents increased keyword
coverage on the supplied dataset and should not
be interpreted as independently validated
extraction accuracy.

#### Classification Limitations

During the review of unmatched comments,
some flagged comments were found to explicitly
deny adverse reactions.

Other comments described recurring symptoms
or insufficient treatment effectiveness.

These observations demonstrated limitations
of automated classification and keyword-based
symptom extraction.

The original classifications were not silently
modified during symptom analysis.

Human review remains necessary to determine
whether a comment represents a potential
adverse reaction.

## 6. Specific AI Mistakes and Corrections

The following examples describe actual issues identified during development.

### Mistake 1 — Applying Integer Formatting Rules to Monetary Amounts

**Initial AI suggestion:** Apply German thousands-separator normalization to monetary values as well as integer counts.

**How it was identified:** I questioned the interpretation of decimal values and whether the same formatting assumption was justified for both fields.

**Correction:** Separate integer and monetary normalization functions were implemented. Monetary values use standard floating-point conversion.

**Lesson learned:** Data-cleaning rules must be based on the meaning and observed format of individual fields rather than applying a general transformation indiscriminately.

### Mistake 2 — Restricting Identifier Normalization to Product IDs

**Initial AI suggestion:** Focus identifier normalization on correcting the observed inconsistent product identifier.

**How it was identified:** I questioned whether campaign, post and comment identifiers should receive equivalent normalization.

**Correction:** A reusable identifier normalization function with configurable prefixes and numeric widths was implemented.

**Lesson learned:** Reusable validation and normalization logic can reduce inconsistent handling across related entities.

### Mistake 3 — Skipping Invalid Records Without Preserving Them

**Initial AI suggestion:** Skip invalid records during validation.

**How it was identified:** I raised the concern that an invalid comment might still contain important adverse reaction information.

**Correction:** A rejected-record output mechanism was introduced to preserve records that could not be safely ingested.

**Lesson learned:** Data quality handling in a safety-related application should consider the consequences of information loss.

### Mistake 4 — Removing the Hydrochloride Designation

**Initial AI suggestion:** Normalize diphenhydramine hydrochloride to diphenhydramine for openFDA queries.

**How it was identified:** I questioned whether the two ingredient names were equivalent for API searches. Direct testing returned different reaction counts.

**Correction:** The normalization logic was revised to expand HCl to hydrochloride and preserve the chemical designation.

**Lesson learned:** AI-generated assumptions about domain-specific terminology should be verified against actual external data.

### Mistake 5 — Rejecting Entire Batches for Topic/Flag Inconsistencies

**Initial AI suggestion:** Reject the classification response when a topic and side-effect flag were inconsistent.

**How it was identified:** Actual execution logs showed repeated batch failures despite otherwise usable classification results.

**Correction:** A conservative consistency correction was implemented to retain possible adverse reaction signals for human review.

**Lesson learned:** Validation should protect data integrity while also considering operational resilience and the application's safety objectives.

### Mistake 6 — Assuming Initial Model Availability

**Initial AI suggestion:** Use Gemini 2.5 Flash-Lite for classification.

**How it was identified:** An actual API request returned an availability error for the account.

**Correction:** The application was updated to use Gemini 3.5 Flash-Lite after successful API testing.

**Lesson learned:** External service availability must be verified through actual execution rather than relying on assumed model availability.

## 7. Verification and Final Results

AI-generated implementation suggestions were tested through controlled examples, interactive Python execution, actual dataset processing, database queries, CSV inspection and browser-based dashboard verification.

The final independently verified database results were:

| Measurement | Result |
|---|---:|
| Products | 3 |
| Campaigns | 10 |
| Posts | 86 |
| Unique comments | 3464 |
| Classified comments | 3464 |
| Pending classifications | 0 |
| Flagged comments | 227 |
| Orphan comments | 29 |
| Topic/flag inconsistencies | 0 |
| Foreign-key violations | 0 |

The final integrated pipeline was executed using:

`python main.py data/delivery_2`

The execution completed successfully with exit code 0.

No additional comment updates or LLM classifications were required.

The FDA results were refreshed, the classification CSV was regenerated and the dashboard was successfully generated.

## 8. Limitations of AI-Assisted Development

AI-generated suggestions were not assumed to be automatically correct.

Several suggestions required modification following dataset inspection, technical discussion or actual execution.

Although classification completeness and structural consistency were verified, semantic classification accuracy has not been quantitatively evaluated against the supplied labelled sample.

The 227 flagged comments represent automated safety screening results rather than confirmed adverse drug reactions.

Similar comments may receive different classifications, and both false positives and false negatives remain possible.

A complete fresh-environment installation and execution test has not yet been performed.

## 9. Reflection

AI assistance was valuable for learning unfamiliar technologies, exploring implementation alternatives, debugging and accelerating development.

However, the development process also demonstrated the importance of questioning generated suggestions, examining actual data, understanding the implemented logic and verifying results through execution.

The final implementation reflects a combination of AI-assisted development, my technical decisions, iterative testing and corrections made throughout the assessment.

The application should be considered an analytical and safety-screening prototype requiring further evaluation before production use.