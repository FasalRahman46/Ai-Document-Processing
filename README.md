# DocIntel — AI Invoice & Document Processing System

**Portfolio project for Fasal Rahman P** | Python · Gemini API · OCR · Pydantic · SQLite · Streamlit · FastAPI

[![Tests](https://github.com/FasalRahman46/Ai-Document-Processing/actions/workflows/tests.yml/badge.svg)](https://github.com/FasalRahman46/Ai-Document-Processing/actions/workflows/tests.yml)

DocIntel converts invoices, receipts and purchase orders into structured records, checks their financial consistency, requires a reviewer to compare the result with the original, and exports approved records. It is a local portfolio prototype, not a production financial or tax compliance system.

## Architecture

```text
PDF / PNG / JPG
    -> format, size and page limits
    -> pdfplumber text extraction or Tesseract OCR
    -> offline labeled parser OR Gemini structured extraction
    -> Pydantic schema + deterministic business rules
    -> user review / correction / rejection (unapproved remains unsaved)
    -> SQLite (unique SHA-256 + vendor/type/number)
    -> approved records + per-currency totals + Excel / JSON
```

## Quick start (Windows / PowerShell)

```powershell
git clone https://github.com/FasalRahman46/Ai-Document-Processing.git
cd Ai-Document-Processing
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe make_samples.py
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open http://localhost:8501. For macOS/Linux use `python3 -m venv .venv` and `.venv/bin/python`. Eight synthetic samples are included and can be regenerated using the sample generator; regeneration is optional after cloning. A DejaVu Sans or Arial font is needed for the image sample.

### Try the application (no API key needed)

1. Keep **offline** selected and choose `01_invoice_valid.pdf` in Sample document.
2. Click **Extract document**. Compare source text and extracted JSON. Expected total: AED 5,040.00.
3. Review the original PDF. Enter a reviewer name, confirm source comparison, then select **Approve & save**.
4. Open **Approved records** and download Excel or JSON. Reprocessing the same file should trigger duplicate detection.
5. Try `04_bad_total.pdf`, `05_missing_currency.pdf`, and `06_suspicious.pdf`. Missing currency is not guessed; suspicious text cannot be approved by editing fields alone. Never approve a real document with inconsistent source totals.

## Modules

| Module | Purpose |
| --- | --- |
| app.py | Streamlit upload, review, approval, archive and exports |
| extractor.py | PDF/image extraction, OCR and offline parser |
| gemini_client.py | Optional Gemini REST integration |
| schemas.py | Typed document fields, decimal values and dates |
| validator.py | Required fields, allowed currencies, arithmetic and suspicious-text checks |
| pipeline.py | Orchestrates extraction and validation |
| database.py | Approved record storage and duplicate detection |
| exporter.py | Excel formatting and spreadsheet formula-injection mitigation |
| api.py | Local FastAPI health and offline extraction endpoints |
| make_samples.py | Reproducible synthetic documents |
| evaluate.py | Compares expected and actual validation routing |
| tests/ | Automated regression tests |

## Tests and evaluation

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe evaluate.py
```

Verified on December 11, 2026: **16/16 automated tests passed** in the local environment and in [GitHub Actions](https://github.com/FasalRahman46/Ai-Document-Processing/actions/runs/48781035445); **8/8 synthetic validation outcomes matched expectations**. See [the evaluation report](outputs/evaluation.json). These are synthetic fixture results, not real-world accuracy or Gemini extraction accuracy. The GitHub Actions workflow repeats the tests and evaluation with Tesseract installed. OCR tests skip without the Tesseract executable on PATH; the evaluation requires OCR.

## Optional OCR

Install the Tesseract OCR executable for images and scanned PDFs, not just the Python package: https://tesseract-ocr.github.io/tessdoc/Installation.html. Add it to PATH or set TESSERACT_CMD in a private .env file. English OCR is the default. Text PDFs do not require Tesseract.

## Optional Gemini integration

Obtain a key from https://aistudio.google.com/apikey and choose a model supporting generateContent and JSON output. Copy .env.example to .env; configure GEMINI_API_KEY and GEMINI_MODEL privately. Never commit the actual key. Restart Streamlit, choose gemini and authorize transfer of extracted text. The original PDF/image is not sent. Suspicious instruction patterns are blocked before requests. Failures are reported without silently substituting offline results.

Live Gemini extraction remains unverified; the tests mock the HTTP response. Offline extraction is deterministic labeled-field parsing, not an AI model, and is designed for synthetic English layouts.

## Local API and Docker

```powershell
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs. GET /health and POST /extract are offline endpoints; the latter returns JSON and validation issues without saving. The API is unauthenticated; keep it local.

```powershell
docker build -t docintel .
docker run --rm -p 127.0.0.1:8501:8501 -v docintel-data:/app/data docintel
```

Docker is provided as a template, not a verified deployment. Use --env-file .env before the image name if needed.

## Design decisions and limitations

- Human approval is mandatory. Arithmetic consistency does not establish authenticity. Decimal amounts are used for validation; exported numeric cells are for analysis.
- Currency totals are separate; no exchange rates or jurisdiction-specific tax compliance are implemented.
- Line items, discounts, tax-inclusive pricing, credit notes, vendor master checks and multi-document batches are out of scope.
- Regex-based prompt-injection detection is a heuristic. The LLM cannot execute tools or approve records.
- The prototype lacks enterprise authentication, encrypted storage, tamper-resistant audit history, malware scanning and roles. Do not expose it publicly or process sensitive financial records without appropriate controls.
- SQLite saves approved records and self-reported reviewer names locally, not original documents or full review histories. No real client data is included.
- Live Gemini, Docker deployment and the browser interface are not verified by the automated tests.

## Publication notes

Only synthetic data and the synthetic evaluation report belong in Git. Local databases, private configuration, real documents and generated exports must remain excluded.
