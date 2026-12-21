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
    __main__.py        CLI entry point
    config.py          provider, model names, secret redaction
    logging_setup.py   console and logs/app.log
    llm.py             chat model factory
    models.py          CaseExtraction schema
    ingestion/
      loader.py        txt, pdf, docx
    prompts/           system and user prompts
    steps/             extract, email, summary
    workflow/
      pipeline.py      extract, then email and summary together
    batch/
      runner.py        folder loop
      report.py        final_report.csv writer
  data/                sample complaints, including broken.pdf
  scripts/
    make_samples.py    rewrites the sample files
  tests/               loader, schema, pipeline order, batch files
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

Tests that do not call a model (use `python -m pytest` rather than bare `pytest` so the `app` package imports properly):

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

Actual outputs from a live run of `python -m app --input data --output output` using `gemini-3.5-flash-lite`. For `complaint_004.txt`, both contact fields stay `null` because the source states they were not recorded.

Structured extraction (`output/structured_data/complaint_004.json`):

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

Customer email (`output/customer_emails/complaint_004.txt`):

```text
Hello Walk-in customer,

We are writing regarding your Wireless Earbuds Model X2. We understand that the left earbud does not charge, and that you visited the store on 5 December 2026 to leave the earbuds for inspection.

Regarding the current status of your case, the device is currently with the service desk and a resolution has not yet been provided.

Sincerely,

Customer Support
```

Internal summary (`output/case_summaries/complaint_004.md`):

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

Consolidated report (`output/final_report.csv`):

```csv
file_name,customer,category,complaint,escalation,status,email_path,summary_path,error
broken.pdf,,,,,,,,Could not read broken.pdf: Stream has ended unexpectedly
complaint_001.txt,Anita Deshmukh,Billing,Yes,No,resolved,customer_emails/complaint_001.txt,case_summaries/complaint_001.md,
complaint_002.pdf,Rahul Menon,Technical,Yes,Yes,escalated,customer_emails/complaint_002.txt,case_summaries/complaint_002.md,
complaint_003.docx,Priya Shah,Other,No,No,not_a_complaint,customer_emails/complaint_003.txt,case_summaries/complaint_003.md,
complaint_004.txt,Walk-in customer,Product,Yes,No,open,customer_emails/complaint_004.txt,case_summaries/complaint_004.md,
complaint_005.pdf,Joseph Fernandes,Product,Yes,No,resolved,customer_emails/complaint_005.txt,case_summaries/complaint_005.md,
```

## Key design decisions

- Extraction, the customer email, and the internal summary are three separate model calls. The email and summary receive both the extracted object and the source text so they stick to known facts.
- The extraction schema is a Pydantic model. The saved JSON comes from `model_dump_json` of that object rather than raw model text.
- Values such as "not provided" and "n/a" become `null` before saving, so missing contacts are never stored as fake values.
- Email and summary run in parallel (`ThreadPoolExecutor`, `max_workers=2`) only after extraction succeeds. If extraction fails, those calls are not made.
- One retry runs if extraction fails validation, if the email is empty, or if the summary is missing any of the five headings. A second failure is logged and recorded on that file's row in `final_report.csv`.
- API keys stay in `.env`, which is ignored by `.gitignore`. Log lines and CSV errors pass through `redact()` so a key inside an exception message is replaced with `[redacted]`.

## Limitations

- PDFs must contain a text layer. Scanned pages are not OCR'd, and a scan would fail or come back empty.
- The app writes email drafts to disk. It does not send email.
- Large batches can hit free-tier provider rate limits because each file makes up to three calls (the Gemini free tier limit of 15 requests per minute triggered automatic retries during the sample run). Files are processed one at a time to reduce throttling.
- The retry checks output shape and required headings rather than every factual wording detail, so live outputs should still be spot-checked (for example, `complaint_004` contacts and `complaint_003` marked `not_a_complaint`).

## Demonstration

See [DEMO.md](DEMO.md) for the short walkthrough.