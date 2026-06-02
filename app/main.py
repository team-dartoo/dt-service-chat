import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import inspect, text

from app import models  # noqa: F401
from app.database import Base, engine
from app.middleware import RequestIdMiddleware
from app.routers import chat

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)


def _patch_existing_db() -> None:
    """Add columns introduced after initial schema to existing databases.

    ``Base.metadata.create_all()`` only creates *new* tables – it never
    ``ALTER``s existing ones.  This helper bridges the gap for columns
    added in later releases so that existing deployments upgrade
    gracefully without a formal migration tool.
    """
    insp = inspect(engine)
    if not insp.has_table("conversations"):
        return  # table will be created by create_all

    existing = {c["name"] for c in insp.get_columns("conversations")}
    patches: list[tuple[str, str]] = []

    if "disclosure_id" not in existing:
        patches.append(
            (
                "disclosure_id",
                "ALTER TABLE conversations ADD COLUMN disclosure_id VARCHAR(14)",
            )
        )

    for col_name, ddl in patches:
        with engine.begin() as conn:
            conn.execute(text(ddl))
        logger.info("Startup patch: added column conversations.%s", col_name)


Base.metadata.create_all(bind=engine)
_patch_existing_db()

app = FastAPI(
    title="Career Chat Service API",
    description="Browser-facing chat relay between gateway and Aegra",
    version="1.0.0",
)

# Add Request ID middleware (should be first)
app.add_middleware(RequestIdMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(chat.router, prefix="/api/chat", tags=["chat"])

# Prometheus metrics
Instrumentator().instrument(app).expose(app, endpoint="/metrics")


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/")
def root():
    return {"service": "chat-service", "version": "1.0.0"}
