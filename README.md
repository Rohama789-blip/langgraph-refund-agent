# LangGraph Refund Agent

An AI-powered customer-support and refund workflow demo built with **LangGraph, FastAPI, Groq, and PostgreSQL**. It classifies support requests, looks up demo orders, applies refund rules, and pauses for human approval when required.

## Live deployment

Deployment URL will be added after the Vercel deployment is configured.

## Features

- Intent classification for refund, tracking, cancellation, complaint, and general support requests.
- Order lookup and rule-based refund eligibility checks.
- Human-in-the-loop approval for higher-value refunds.
- Persistent LangGraph checkpoints in PostgreSQL, so approval workflows can resume across serverless requests and restarts.
- Transactional PostgreSQL order and refund ledger with one-refund-per-order protection.
- FastAPI endpoints and interactive Swagger documentation.
- Responsive customer-support chat interface.

> This is an educational demo. Refunds are recorded in a local demo ledger only; no real payment or money transfer is performed.

## Workflow

1. Customer submits a support message and a unique thread ID.
2. LangGraph classifies the request using the configured Groq model.
3. Relevant order data is retrieved from PostgreSQL.
4. Refund policy checks delivery status, refund history, delivery window, and amount.
5. Higher-value eligible refunds pause for a human decision.
6. The workflow resumes using its PostgreSQL checkpoint and records an approved demo refund transactionally.
7. The assistant returns a customer-friendly response.

## Tech stack

| Area | Technology |
|---|---|
| API | FastAPI |
| Agent orchestration | LangGraph |
| LLM | Groq via LangChain Groq |
| Persistent workflow state | LangGraph PostgresSaver |
| Data storage | PostgreSQL |
| Frontend | HTML, CSS, JavaScript |
| Deployment | Vercel |

## Project structure

```text
langgraph-refund-agent/
├── api/
│   └── index.py
├── templates/
│   └── index.html
├── static/
│   ├── style.css
│   └── script.js
├── agents.py
├── database.py
├── graph.py
├── main.py
├── schemas.py
├── tools.py
├── requirements.txt
├── vercel.json
└── README.md
```

## Run locally

### 1. Clone and install

```bash
git clone https://github.com/Rohama789-blip/langgraph-refund-agent.git
cd langgraph-refund-agent
python -m venv .venv
```

Activate the virtual environment, then install dependencies:

```bash
pip install -r requirements.txt
```

### 2. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
DATABASE_URL=your_postgresql_connection_string
```

A PostgreSQL database is required. For hosted deployments, use a managed PostgreSQL provider such as Neon and enable SSL in its connection string.

### 3. Start the application

```bash
uvicorn main:app --reload
```

Open http://127.0.0.1:8000. API documentation is available at http://127.0.0.1:8000/docs.

## API examples

Start a support request:

```http
POST /support
Content-Type: application/json

{
  "thread_id": "demo-session-001",
  "message": "Please refund ORD-1002"
}
```

If the request requires human approval, the response includes `status: "awaiting_approval"` and an interrupt payload. Resume it:

```http
POST /review/demo-session-001
Content-Type: application/json

{
  "approved": true
}
```

Use a new unique thread ID for every new support request.

## Demo order scenarios

The application seeds 20 demo orders on first startup. Example IDs include:

| Order | Example scenario |
|---|---|
| ORD-1001 | Lower-value eligible refund |
| ORD-1002 | Eligible refund requiring human approval |
| ORD-1003 | Higher-value refund requiring human approval |
| ORD-1004 | Outside the seven-day refund window |
| ORD-1005 | Already refunded |

## Deploy to Vercel

1. Import this repository into Vercel.
2. Add `GROQ_API_KEY` and `DATABASE_URL` as environment variables for Production.
3. Optionally set `GROQ_MODEL` to `openai/gpt-oss-20b`.
4. Deploy the `main` branch.
5. Verify the home page, `/health`, and `/docs`.

The project uses PostgreSQL for both business data and LangGraph checkpoints; it does not rely on ephemeral serverless filesystem storage.

## Environment variables

| Variable | Required | Description |
|---|---:|---|
| `GROQ_API_KEY` | Yes | Groq API authentication |
| `GROQ_MODEL` | No | Groq model name; defaults to `openai/gpt-oss-20b` |
| `DATABASE_URL` | Yes | PostgreSQL connection URI with SSL for hosted databases |

## Security notes

- Keep API keys and database credentials in environment variables.
- Never commit a real `.env` file.
- The demo review endpoint does not implement user authentication. Add authentication and authorization before exposing it to real customers.
- This project is not a payment processor and must not be used to issue real refunds.

## License

Add a license file if you plan to distribute this project under a specific open-source license.
