# RefundFlow AI — LangGraph Refund Agent

An AI-powered customer-support and refund operations platform built with **LangGraph, FastAPI, Groq, and PostgreSQL**. RefundFlow classifies customer requests, retrieves order data, evaluates refund policy, and routes higher-value requests through human approval.

<p align="center">
  <strong>Agentic AI · Human-in-the-Loop · Persistent Workflows · Live Operations Dashboard</strong>
</p>

## Live application

- **Production:** https://refundflow-ai.vercel.app
- **GitHub:** https://github.com/Rohama789-blip/langgraph-refund-agent
- **API health:** https://refundflow-ai.vercel.app/health
- **API documentation:** https://refundflow-ai.vercel.app/docs

> The application is a portfolio/demo project. Refund transactions are recorded in the demo PostgreSQL ledger only; no real payment provider or money transfer is connected.

## Product overview

RefundFlow AI combines a customer-facing AI support assistant with an operations dashboard for monitoring demo orders and refund activity.

### Key features

- **AI support agent:** classifies refund, tracking, cancellation, complaint, and general support requests.
- **Order intelligence:** retrieves order records and checks delivery and refund status.
- **Policy evaluation:** applies the configured refund window and eligibility rules.
- **Human-in-the-loop approvals:** pauses eligible higher-value refunds for a human decision, then resumes the saved workflow.
- **Persistent agent state:** PostgreSQL-backed LangGraph checkpoints allow interrupted workflows to continue across serverless requests.
- **Refund ledger:** records approved demo refunds transactionally and prevents duplicate refunds for the same order.
- **Operations dashboard:** displays live order totals, recorded refund count, refund value, eligible orders, and recent refund activity.
- **Responsive interface:** customer-support chat, approval controls, and dashboard views with desktop and mobile layouts.
- **API and health endpoint:** FastAPI routes, Swagger documentation, and a health check.

## Operations dashboard

The dashboard reads its metrics from PostgreSQL through `GET /api/dashboard`.

| Metric | Description |
|---|---|
| Total orders | Number of demo orders in the database |
| Refunds recorded | Number of refund ledger entries |
| Refund value | Sum of recorded demo refund amounts |
| Eligible orders | Delivered, not-yet-refunded orders within the configured recent delivery window |
| Recent activity | Latest recorded refund transactions |

## Agent workflow

1. A customer submits a message with a unique conversation/thread ID.
2. LangGraph classifies the intent using the configured Groq model.
3. The workflow retrieves the relevant order from PostgreSQL.
4. Policy logic evaluates delivery status, refund history, delivery window, and refund amount.
5. Requests above the configured approval threshold pause for human review.
6. An authorized reviewer approves or rejects the pending request through the review controls.
7. The workflow resumes from its PostgreSQL checkpoint; an approved demo refund is recorded transactionally.
8. The assistant returns the outcome to the customer.

## Technology stack

| Layer | Technology |
|---|---|
| Backend API | FastAPI |
| Agent orchestration | LangGraph |
| LLM provider | Groq |
| Model integration | LangChain Groq |
| Workflow persistence | LangGraph PostgresSaver |
| Database | PostgreSQL |
| Frontend | HTML, CSS, JavaScript |
| Hosting | Vercel |
| Database hosting | PostgreSQL-compatible managed provider (for example, Neon) |

## Repository structure

```text
langgraph-refund-agent/
├── templates/
│   └── index.html       # Responsive operations dashboard and support UI
├── agents.py            # LLM configuration and agent helpers
├── database.py          # PostgreSQL connection, schema, and data operations
├── graph.py             # LangGraph workflow definition
├── main.py              # FastAPI application and HTTP endpoints
├── schemas.py           # Request/response schemas
├── tools.py             # Workflow tools
├── requirements.txt
├── vercel.json
├── .env.example
└── README.md
```

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/Rohama789-blip/langgraph-refund-agent.git
cd langgraph-refund-agent
```

### 2. Create a virtual environment and install dependencies

```bash
python -m venv .venv
```

Activate the environment, then run:

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
DATABASE_URL=your_postgresql_connection_string
```

A PostgreSQL database is required for both application data and LangGraph checkpoints. Use a managed PostgreSQL database for hosted deployments and the provider's recommended SSL connection string.

### 4. Start the server

```bash
uvicorn main:app --reload
```

Open:

- App: http://127.0.0.1:8000
- Swagger API docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/` | Operations dashboard and support interface |
| `GET` | `/health` | Application health status |
| `GET` | `/api/dashboard` | Live dashboard metrics and recent refunds |
| `POST` | `/support` | Submit a customer support request |
| `POST` | `/review/{thread_id}` | Submit a human approval/rejection decision |
| `GET` | `/docs` | Interactive Swagger documentation |

### Example support request

```http
POST /support
Content-Type: application/json

{
  "thread_id": "demo-session-001",
  "message": "Please refund ORD-1002"
}
```

When human review is required, the workflow returns an awaiting-approval state. Submit the decision using the same thread ID:

```http
POST /review/demo-session-001
Content-Type: application/json

{
  "approved": true
}
```

Use a new unique thread ID for each new support request.

## Demo data

The application initializes a set of demo orders in PostgreSQL. Example scenarios include:

| Order ID | Scenario |
|---|---|
| `ORD-1001` | Lower-value eligible refund |
| `ORD-1002` | Eligible refund requiring human approval |
| `ORD-1003` | Higher-value refund requiring human approval |
| `ORD-1004` | Outside the configured refund window |
| `ORD-1005` | Already-refunded order |

Exact outcomes depend on the seeded database state and policy checks.

## Deploy to Vercel

1. Import this GitHub repository into Vercel.
2. Connect a PostgreSQL database.
3. Add the following environment variables in the Vercel project settings:
   - `GROQ_API_KEY`
   - `DATABASE_URL`
   - `GROQ_MODEL` (optional; defaults to `openai/gpt-oss-20b`)
4. Configure the variables for the environments you intend to deploy.
5. Deploy the `main` branch.
6. Verify `/`, `/health`, `/api/dashboard`, and `/docs`.

PostgreSQL is used for persistent application data and LangGraph checkpoints. The application does not depend on a serverless instance's local filesystem for workflow persistence.

## Environment variables

| Variable | Required | Description |
|---|---:|---|
| `GROQ_API_KEY` | Yes | API key for Groq model access |
| `GROQ_MODEL` | No | Model identifier; default is `openai/gpt-oss-20b` |
| `DATABASE_URL` | Yes | PostgreSQL connection URI |

## Security and production considerations

- Store API keys and database credentials only in environment variables.
- Never commit `.env` or expose secrets in client-side code.
- The demo review endpoint does not implement production-grade user authentication or authorization. Add role-based access controls before real-world use.
- Add rate limiting, request validation, monitoring, and operational alerting before production use.
- Refund records are demo ledger entries only. No payment gateway, card processing, or real-money refund is implemented.

## License

No license is currently specified. Add a license file if you intend to distribute or reuse this project under an open-source license.
