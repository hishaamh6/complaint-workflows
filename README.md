# AI Customer Complaint and Case Processing System

Batch workflow that reads customer documents from a local folder, extracts a fixed case schema, drafts a customer email, writes an internal case summary, and saves a consolidated CSV.

## Problem statement

Support staff receive complaint files in mixed formats. Copying names, contacts, issue text, and status into a tracker, then writing the customer reply and the internal note, is slow and inconsistent. This project turns that work into a repeatable local batch.

## Solution overview

Each file is handled on its own. A loader reads the text. An extraction call fills a Pydantic model. After that call succeeds, an email call and a summary call run together because they both need the extraction and they do not need each other. Results are written only when both calls return. A file that cannot be read, or a model call that still fails after one retry, is recorded in the CSV and the next file still runs.

## Architecture

```mermaid
flowchart TD
  cli[CLI] --> runner[Batch runner]
  runner --> loader[Load txt pdf docx]
  loader --> extract[Extract step]
  extract --> schema[Pydantic CaseExtraction]
  schema --> parallel[Parallel pair]
  parallel --> email[Email step]
  parallel --> summary[Summary step]
  email --> folders[output folders]
  summary --> folders
  schema --> csv[final_report.csv]
  email --> csv
  summary --> csv
```

Extraction is sequential because the later steps depend on it. Email and summary share that result, so they run in a thread pool of two. Files are processed one at a time so a free-tier rate limit does not stop the batch.

## Technology stack

- Python 3.11 or newer (developed on 3.13)
- LangChain chat models for each step
- Pydantic v2 for the extraction schema and for settings
- OpenAI or Google Gemini, selected with `LLM_PROVIDER`
- `pypdf` and `python-docx` for document text
- The standard library for logging, CSV, the CLI, and the thread pool

## Project structure

```text
complaint-workflow/
  app/
    __main__.py             CLI entry point
    config.py               provider, model names, secret redaction
    logging_setup.py        console and logs/app.log
    llm.py                  chat model factory
    models.py               CaseExtraction schema
    ingestion/loader.py     txt, pdf, docx
    prompts/                system and user prompts
    steps/                  extract, email, summary
    workflow/pipeline.py    extract, then email and summary together
    batch/                  folder loop and final_report.csv
  data/                     sample complaints, including broken.pdf
  scripts/make_samples.py   rewrites the sample files
  tests/                    loader, schema, pipeline order, batch files
```

## Setup

From this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

On macOS or Linux, use `source .venv/bin/activate` and `cp .env.example .env`.

## Environment variables

Set these in `.env`. Do not commit that file.

| Variable | Purpose |
| --- | --- |
| `LLM_PROVIDER` | `google` or `openai` |
| `GOOGLE_API_KEY` | Required when the provider is Google |
| `OPENAI_API_KEY` | Required when the provider is OpenAI |
| `GOOGLE_MODEL` | Default `gemini-3.5-flash-lite` |
| `OPENAI_MODEL` | Default `gpt-4o-mini` |

A Google AI Studio key is enough. Change the model name if your account uses a different Gemini or OpenAI model.

## How to run

```powershell
.\.venv\Scripts\python.exe scripts\make_samples.py
.\.venv\Scripts\python.exe -m app --input data --output output
```

`make_samples.py` is only needed when `data/` is empty. The sample files in this repository are already generated.

Then open:

- `output/structured_data/` for one JSON file per successful document
- `output/customer_emails/` for the customer drafts
- `output/case_summaries/` for the internal notes
- `output/final_report.csv` for the consolidated view
- `logs/app.log` for stage-by-stage logging

The process exits with an error if the input folder or the API key is missing. A bad document does not stop the rest of the batch.

Tests that do not call a model:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Sample inputs

`data/` contains five documents and one corrupt PDF.

- `complaint_001.txt` — billing complaint, credit already applied, escalation not required, email and phone present
- `complaint_002.pdf` — VPN drops, screenshot mentioned, escalation required, still open
- `complaint_003.docx` — thank-you note, not a complaint
- `complaint_004.txt` — earbud fault, email and phone explicitly not provided
- `complaint_005.pdf` — mixer replaced under warranty
- `broken.pdf` — not a readable PDF, so the loader records an error

## Sample outputs

The writers emit this shape. For `complaint_004.txt` the extractor is instructed to leave both contacts null, because the source says they were not recorded:

```json
{
  "customer_name": "Walk-in customer",
  "email": null,
  "phone_number": null,
  "complaint_category": "Product",
  "issue_description": "The left earbud does not charge. The customer visited the store on 5 December 2026 and left the earbuds for inspection. The associate did not record an email address or a phone number.",
  "resolution_provided": null,
  "complaint": "Yes",
  "escalation_required": "No",
  "supporting_document_available": "No",
  "overall_case_status": "open",
  "source_file": "complaint_004.txt"
}
```

Customer email for that same case, when the model follows the email prompt:

```text
Hello Walk-in customer,

We are writing regarding your Wireless Earbuds Model X2. We understand that the left earbud does not charge, and that you visited the store on 5 December 2026 to leave the earbuds for inspection.

Regarding the current status of your case, the device is currently with the service desk and a resolution has not yet been provided.

Sincerely,

Customer Support
```

Internal summary:

```markdown
## Case overview
Customer Complaint
 Record CMP-004 for a walk-in customer regarding Wireless Earbuds Model X2.

## Key issue
The left earbud does not charge, and the customer visited the store on 5 December 2026, leaving the earbuds for inspection without providing an email address or phone number.

## Action taken
The customer left the earbuds for inspection at the store on 5 December 2026.

## Current status
Open. The device is with the service desk.

## Recommended next action
The team should continue the case already described. No resolution is recorded yet.
```

`final_report.csv` has one row per file. `broken.pdf` keeps the other columns blank and puts the read error in `error`. Successful rows point at `customer_emails/<stem>.txt` and `case_summaries/<stem>.md`.

Regenerate these files with the run command after you set an API key. The JSON, email, and summary above show the required shape and the grounding rules. A live run may phrase the email and summary differently, and it must still avoid inventing a phone number or email for complaint 004.

## Key design decisions

- Extraction, the customer email, and the internal summary are three model calls. The email and summary receive the extracted object plus the source text so they restate known facts.
- The extraction schema is a Pydantic model. The saved JSON is `model_dump_json` of that object. The raw model string is not written as the case record.
- Values such as "not provided" and "n/a" become null before the record is saved, so a missing contact is not stored as a fake address.
- Email and summary run in parallel only after extraction succeeds. If extraction fails, those calls are not made.
- One retry is used when extraction fails validation, when the email is empty, or when the summary is missing one of the five headings. A second failure is reported on that file.
- API keys stay in `.env`. Log lines and CSV errors pass through a redaction step so a key in an exception message is replaced.

## Limitations

- PDFs must contain a text layer. Scanned pages are not OCR'd, and a scan would fail or come back empty.
- The app writes email drafts to disk. It does not send email.
- Very large batches can hit the provider rate limit because each file makes up to three calls. Files are still processed one at a time.
- The model can miss a field that is present. The retry catches invalid shapes, not every factual miss. Check `complaint_004` contacts and `complaint_003` (`complaint` should be No) after a live run.

## Demonstration

See [DEMO.md](DEMO.md) for the short walkthrough.
