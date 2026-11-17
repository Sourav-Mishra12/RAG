# Papertrail — Business AI Workspace

A local-first business assistant with three modes: question answering over PDFs, spreadsheet analysis, and live web research. It can also export any answer as a Markdown report. The FastAPI server serves the HTML/CSS/JavaScript interface; no frontend build is required.

## Capabilities

- **Documents:** ingest PDFs, preserve page numbers, retrieve evidence using Qdrant vectors and SQLite FTS5 BM25, and stream cited answers.
- **Data analyst:** upload CSV/XLSX files, then ask for summaries, totals, averages, rankings, filters, and group-by breakdowns. The app computes these locally with validated operations selected through Groq function calling. It does not execute model-generated code.
- **Web research:** search current web sources using Groq's built-in `browser_search` tool and stream a sourced response.
- **Reports:** download an individual answer and its document citations as a Markdown report.
- **Usage tracking:** persist Groq-reported prompt, completion, and total tokens by mode, with today, all-time, and recent-call views in the header.

## Run locally

Python 3.10 or newer is recommended. From the project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Add your Groq key to `.env`:

```dotenv
GROQ_API_KEY=your-groq-api-key
```

Start the app and open <http://127.0.0.1:8000>:

```powershell
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

The first embedding use downloads `all-MiniLM-L6-v2` from Hugging Face. Groq browser search works with the default `openai/gpt-oss-120b` model. See [Groq browser search](https://console.groq.com/docs/tool-use/built-in-tools/browser-search) for supported models and details.

## Data and privacy

PDFs, vector indexes, spreadsheets, usage records, and spreadsheet calculations stay on the local machine. PDF excerpts used to answer a question are sent to Groq. Spreadsheet analysis sends Groq the dataset's column names, a few sample values, the user's question, and the locally calculated result; the uploaded spreadsheet itself is not sent. Web research sends the question to Groq, which searches the web. Keep `.env` private and do not expose this unauthenticated local app to a public network.

## Configuration

See `.env.example`. By default, the Qdrant and SQLite indexes are stored in `data_store/rag/`; uploaded spreadsheets are stored in the ignored `data_store/datasets/` folder. CSV and the first worksheet in XLSX workbooks are supported, up to 20 MB, 100,000 rows, and 100 columns. PDF ingestion is controlled by `MAX_UPLOAD_MB`, `CHUNK_SIZE`, `CHUNK_OVERLAP`, `RETRIEVAL_CANDIDATES`, and `TOP_K_RESULTS`.

## Architecture

```text
PDFs ──> page-aware chunking ──> Qdrant vectors + SQLite BM25 ──> grounded answers
CSV/XLSX ──> local validated calculations ──────────────────────> data answers
Questions ──> Groq browser_search ──────────────────────────────> web research
                                      Groq streaming ────────────> chat UI / Markdown report
```

This is a local single-user application. It does not include account authentication, tenant separation, or OCR for scanned PDFs. Spreadsheet calculations cover common overview, aggregate, group-by, and top-row operations; connect a dedicated analytics engine for larger or more specialized workloads.
