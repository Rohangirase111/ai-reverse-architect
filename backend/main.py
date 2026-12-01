import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router
from backend.api.auth_routes import auth_router
from backend.api.agent_routes import agent_router
from backend.api.report_routes import report_router


app = FastAPI(
    title="AI Reverse Architect",
    description="Analyze application evidence and generate technical documentation.",
    version="0.1.0",
)

# Local development addresses. These are always allowed.
LOCAL_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
    "http://localhost:5175",
    "http://127.0.0.1:5175",
]


def allowed_origins() -> list[str]:
    """Returns the local addresses plus any extra addresses in CORS_ORIGINS.

    CORS_ORIGINS is a comma-separated list, for example the Vercel site address.
    A wildcard (*) is ignored on purpose, because this app sends login cookies and tokens.
    """
    extra_text = os.getenv("CORS_ORIGINS", "")
    extras = []
    for item in extra_text.split(","):
        origin = item.strip().rstrip("/")
        if origin and origin != "*" and origin not in LOCAL_ORIGINS and origin not in extras:
            extras.append(origin)
    return LOCAL_ORIGINS + extras


app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(auth_router)
app.include_router(agent_router)
app.include_router(report_router)


@app.get("/", tags=["System"])
def home():
    return {
        "message": "Welcome to AI Reverse Architect",
        "status": "running",
    }


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "healthy"}