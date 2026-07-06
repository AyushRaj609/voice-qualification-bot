import logging
from fastapi import FastAPI
from app.api.endpoints import router as session_router

from fastapi.middleware.cors import CORSMiddleware

# Setup logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] voice_bot: %(message)s"
)
logger = logging.getLogger("voice_bot")

app = FastAPI(
    title="Voice Screening Assistant API",
    description="Deterministic state machine backend with OpenAI and Google Gemini speech integration.",
    version="1.0.0"
)

# Enable CORS for frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Router
app.include_router(session_router)

@app.on_event("startup")
async def startup_event():
    logger.info("FastAPI Backend starting up...")

@app.get("/")
def read_root():
    return {"status": "ok", "app": "Voice Screening Assistant API"}
