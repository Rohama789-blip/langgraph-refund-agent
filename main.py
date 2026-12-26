import os
import uuid
from pathlib import Path
from contextlib import asynccontextmanager

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from psycopg_pool import ConnectionPool
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import Command

from database import seed_db
from graph import build_graph
from schemas import CustomerRequest, ReviewRequest

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# Serialize schema/checkpoint migrations across simultaneous serverless cold starts.
DB_STARTUP_LOCK_ID = 731904261


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not os.getenv("GROQ_API_KEY"):
        raise RuntimeError("Set GROQ_API_KEY in the deployment environment.")
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("Set DATABASE_URL to a PostgreSQL connection string.")

    pool = ConnectionPool(
        conninfo=database_url,
        min_size=1,
        max_size=5,
        kwargs={"autocommit": True, "prepare_threshold": 0},
        open=False,
    )
    pool.open()

    try:
        # A session-level advisory lock is shared by all Vercel function instances.
        # Keep it on one connection while schema and LangGraph migrations run.
        with psycopg.connect(database_url, autocommit=True) as lock_conn:
            lock_conn.execute("SELECT pg_advisory_lock(%s)", (DB_STARTUP_LOCK_ID,))
            try:
                seed_db()
                checkpointer = PostgresSaver(pool)
                checkpointer.setup()
            finally:
                lock_conn.execute(
                    "SELECT pg_advisory_unlock(%s)", (DB_STARTUP_LOCK_ID,)
                )

        app.state.graph = build_graph(checkpointer)
        app.state.pool = pool
        yield
    finally:
        pool.close()


app = FastAPI(title="LangGraph Refund Agent", version="2.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


def format_result(graph, thread_id, result):
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = graph.get_state(config)
    interrupts = [interrupt.value for interrupt in result.get("__interrupt__", ())]
    return {
        "thread_id": thread_id,
        "status": "awaiting_approval" if interrupts else "completed",
        "interrupts": interrupts,
        "decision": snapshot.values.get("decision"),
        "response": snapshot.values.get("response") if not interrupts else None,
    }


@app.post("/support")
def support(body: CustomerRequest):
    graph = app.state.graph
    config = {"configurable": {"thread_id": body.thread_id}}
    existing = graph.get_state(config)
    if existing.values:
        raise HTTPException(status_code=409, detail="Thread already exists. Use a new thread_id.")
    result = graph.invoke(
        {"message": body.message, "request_id": str(uuid.uuid4())},
        config=config,
    )
    return format_result(graph, body.thread_id, result)


@app.post("/review/{thread_id}")
def review(thread_id: str, body: ReviewRequest):
    graph = app.state.graph
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = graph.get_state(config)
    if not snapshot.next or "human_review" not in snapshot.next:
        raise HTTPException(status_code=409, detail="No pending human review for this thread.")
    result = graph.invoke(Command(resume={"approved": body.approved}), config=config)
    return format_result(graph, thread_id, result)


@app.get("/health")
def health():
    return {"status": "ok", "storage": "postgresql", "workflow": "langgraph"}
