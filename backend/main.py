import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import anthropic

from backend.agent import run_agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Mini Wingman", version="0.3.0")


# ---------- Request / response models ----------

class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    response: str


# ---------- Routes ----------

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="message must not be empty")

    logger.info("chat request: %r", req.message)

    try:
        answer = run_agent(req.message)
    except anthropic.APIStatusError as e:
        # Anthropic returned a non-2xx — surface a clean 502
        logger.error("Anthropic API error: %s", e)
        raise HTTPException(status_code=502, detail=f"LLM error: {e.message}")
    except anthropic.APIConnectionError as e:
        logger.error("Anthropic connection error: %s", e)
        raise HTTPException(status_code=503, detail="Could not reach LLM")
    except ValueError as e:
        # Unknown tool name from our dispatcher
        logger.error("Tool dispatch error: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

    logger.info("chat response: %r", answer)
    return ChatResponse(response=answer)
