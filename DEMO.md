# Demonstration script

About three minutes. Run this from the `complaint-workflow` folder after `.env` has a key and dependencies are installed.

1. Show `data/`. Name the formats: `complaint_001.txt` and `complaint_004.txt` are text, `complaint_002.pdf` and `complaint_005.pdf` are PDF, `complaint_003.docx` is Word. `broken.pdf` is an unreadable file on purpose.
2. Run:

   ```powershell
   .\.venv\Scripts\python.exe -m app --input data --output output
   ```

3. Open `output/structured_data/complaint_004.json`. Point at `complaint` = Yes, `escalation_required` = No, and `email` and `phone_number` as null. The source says those contacts were not recorded, so the extractor must not invent them.
4. Open `output/customer_emails/complaint_004.txt` and `output/case_summaries/complaint_004.md`. The email greets Walk-in customer and does not invent an email or phone. The summary has five headings: case overview, key issue, action taken, current status, and recommended next action.
5. Open `output/final_report.csv`. Show the `broken.pdf` row: the error column is set, and the email and summary paths are empty. The other files still have rows.
6. Say this: extraction runs first because the email and the summary depend on it. Those two calls then run together, because they share the same inputs and do not depend on each other. A failed file is one CSV row, and the batch continues.

Optional checks if there is time: `complaint_003` should be `complaint` No and status `not_a_complaint`. `complaint_002` should have escalation Yes.
