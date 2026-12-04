from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from uuid import UUID, uuid4

from decision import decide
from conversation import ConversationContext
import storage


# ============================================================
# FASTAPI APP
# ============================================================

app = FastAPI(
    title="Shubhank Resume AI",
    description="AI-powered resume assistant",
    version="1.0.0"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,

    allow_origins=[
        "http://localhost:3000",
        "https://shubhankportfolio.netlify.app"
    ],

    allow_credentials=True,

    allow_methods=["*"],

    allow_headers=["*"]
)


# ============================================================
# SESSION STORAGE
# ============================================================

conversations = {}


# ============================================================
# REQUEST MODEL
# ============================================================

class ChatRequest(BaseModel):

    message: str
    session_id: str | None = None


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/")
def home():

    return {
        "status": "online",
        "message": "Shubhank Resume AI is running"
    }


# ============================================================
# CHAT
# ============================================================

@app.post("/chat")
def chat(request: ChatRequest, background_tasks: BackgroundTasks):

    session_id = request.session_id or str(uuid4())

    if session_id not in conversations:
        conversations[session_id] = ConversationContext()

    result = decide(request.message, conversations[session_id])

    # Unique id for this reply, used by the thumbs up/down buttons.
    message_id = str(uuid4())

    # Saved after the response is sent, so the user never waits on it.
    background_tasks.add_task(
        storage.log_message, message_id, session_id, request.message, result
    )

    return {
        "session_id": session_id,
        "message_id": message_id,
        "answer": result["answer"],
        "suggestions": result.get("suggestions", []),
        "intent": result["intent"],
        "confidence": result.get("confidence"),
        "reason": result["reason"],
    }


# ============================================================
# FEEDBACK
# ============================================================

class FeedbackRequest(BaseModel):

    message_id: UUID
    helpful: bool


@app.post("/feedback")
def feedback(request: FeedbackRequest):

    if not storage.ENABLED:
        raise HTTPException(503, "Feedback storage is not configured")

    if not storage.save_feedback(str(request.message_id), request.helpful):
        raise HTTPException(500, "Could not save feedback")

    return {"status": "ok"}
