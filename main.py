
import os
import uuid
from pathlib import Path
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from database import seed_db
from graph import build_graph
from schemas import CustomerRequest, ReviewRequest


# Load environment variables
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not os.getenv("GROQ_API_KEY"):
        raise RuntimeError("Set GROQ_API_KEY in .env before starting.")

    seed_db()
    app.state.graph = build_graph(InMemorySaver())
    yield


app = FastAPI(
    title="LangGraph Refund Agent",
    lifespan=lifespan
)

print("Starting LangGraph Refund Agent...")


# Frontend configuration
app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "static")),
    name="static"
)

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


# Home page
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html"
    )

# Format graph response
def format_result(graph, thread_id, result):
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = graph.get_state(config)

    interrupts = [
        interrupt.value
        for interrupt in result.get("__interrupt__", ())
    ]

    return {
        "thread_id": thread_id,
        "status": "awaiting_approval" if interrupts else "completed",
        "interrupts": interrupts,
        "decision": snapshot.values.get("decision"),
        "response": (
            snapshot.values.get("response")
            if not interrupts
            else None
        )
    }


# Customer support endpoint
@app.post("/support")
def support(body: CustomerRequest):
    graph = app.state.graph
    config = {"configurable": {"thread_id": body.thread_id}}

    existing = graph.get_state(config)

    if existing.values:
        raise HTTPException(
            status_code=409,
            detail="Thread already exists. Use a new thread_id for a new request."
        )

    result = graph.invoke(
        {
            "message": body.message,
            "request_id": str(uuid.uuid4())
        },
        config=config
    )

    return format_result(graph, body.thread_id, result)


# Human review endpoint
@app.post("/review/{thread_id}")
def review(thread_id: str, body: ReviewRequest):
    graph = app.state.graph
    config = {"configurable": {"thread_id": thread_id}}

    snapshot = graph.get_state(config)

    if not snapshot.next or "human_review" not in snapshot.next:
        raise HTTPException(
            status_code=409,
            detail="No pending human review for this thread."
        )

    result = graph.invoke(
        Command(resume={"approved": body.approved}),
        config=config
    )

    return format_result(graph, thread_id, result)


# Health check
@app.get("/health")
def health():
    return {"status": "ok"}
