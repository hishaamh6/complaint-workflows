"""Write the sample complaint files used by the evaluator and the loader tests."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from fpdf import FPDF

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

COMPLAINT_001 = """Customer Complaint Record
Record ID: CMP-001
Customer Name: Anita Deshmukh
Email: anita.deshmukh@example.com
Phone: +91-9845011122
Product/Service: Home Fibre 100 Mbps
Complaint: Yes

Issue Description:
The invoice dated 31 October 2026 charged 1499 instead of the plan price of 999. The extra 500 was a router rental that had already been waived in September 2026.

Resolution Provided:
A credit of 500 was applied on 2 November 2026. The corrected balance is 999. The customer confirmed on 3 November 2026 that the credit is visible.

Escalation Required: No
Supporting Document Available: No
Overall Case Status: The billing dispute is closed.
"""

COMPLAINT_002 = """Customer Complaint Record
Record ID: CMP-002
Customer Name: Rahul Menon
Email: rahul.menon@example.com
Phone: +91-9922003344
Product/Service: Business VPN
Complaint: Yes

Issue Description:
Since 1 December 2026 the VPN connection drops every 20 minutes. The customer attached a screenshot of the error AUTH_TIMEOUT in the support portal.

Resolution Provided:
The service desk reset the VPN account on 2 December 2026. The drops continued after the reset. The case needs network engineering.

Escalation Required: Yes
Supporting Document Available: Yes
Overall Case Status: Open and waiting for engineering.
"""

COMPLAINT_003 = """Customer Note
Record ID: CMP-003
Customer Name: Priya Shah
Email: priya.shah@example.com
Phone: +91-9811112233
Product/Service: Prepaid SIM

Message:
Thank you for upgrading my SIM to an eSIM on 10 December 2026. The service works. This note is not a complaint. There is no outstanding issue.

Resolution Provided: Not applicable. The upgrade was completed as requested.
Escalation Required: No
Supporting Document Available: No
Overall Case Status: No complaint was raised.
"""

COMPLAINT_004 = """Customer Complaint Record
Record ID: CMP-004
Customer Name: Walk-in customer
Email: not provided
Phone: not provided
Product/Service: Wireless Earbuds Model X2
Complaint: Yes

Issue Description:
The left earbud does not charge. The customer visited the store on 5 December 2026 and left the earbuds for inspection. The associate did not record an email address or a phone number.

Resolution Provided: Not yet provided. The device is with the service desk.
Escalation Required: No
Supporting Document Available: No
Overall Case Status: Open
"""

COMPLAINT_005 = """Customer Complaint Record
Record ID: CMP-005
Customer Name: Joseph Fernandes
Email: joseph.fernandes@example.com
Phone: +91-9765432108
Product/Service: Kitchen Mixer Pro
Complaint: Yes

Issue Description:
The mixer stopped during normal use after three weeks. The motor housing was hot to the touch.

Resolution Provided:
The unit was replaced with a new Kitchen Mixer Pro on 8 December 2026 under warranty. The customer took the replacement home the same day.

Escalation Required: No
Supporting Document Available: Yes. The warranty card was shown in the store.
Overall Case Status: Resolved
"""


def write_pdf(path: Path, text: str) -> None:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    pdf.multi_cell(0, 6, text)
    pdf.output(str(path))


def write_docx(path: Path, text: str) -> None:
    document = Document()
    for paragraph in text.split("\n"):
        document.add_paragraph(paragraph)
    document.save(path)


def create_samples(data_dir: Path | None = None) -> Path:
    target = data_dir or DATA_DIR
    target.mkdir(parents=True, exist_ok=True)
    (target / "complaint_001.txt").write_text(COMPLAINT_001, encoding="utf-8")
    write_pdf(target / "complaint_002.pdf", COMPLAINT_002)
    write_docx(target / "complaint_003.docx", COMPLAINT_003)
    (target / "complaint_004.txt").write_text(COMPLAINT_004, encoding="utf-8")
    write_pdf(target / "complaint_005.pdf", COMPLAINT_005)
    (target / "broken.pdf").write_bytes(b"%PDF-1.4\nthis is not a valid pdf body")
    return target


def main() -> None:
    target = create_samples()
    print(f"Wrote sample complaints to {target}")


if __name__ == "__main__":
    main()
