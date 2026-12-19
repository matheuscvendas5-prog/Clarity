import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, APIRouter
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Logging first, so config problems are visible in the Vercel logs.
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

from lib.config import log_config_status, missing_vars
log_config_status()

# MongoDB connection (never crashes on missing config — see lib/db.py)
from lib.auth import apply_admin_reset
from lib.config import support_whatsapp_url
from lib.db import client, db_configured, ensure_indexes
from routers import admin, analysis, analysis_extra, auth, call_report, dashboard, feedback, history, logs, tasks


async def _startup_admin_reset() -> None:
    if not db_configured:
        return
    try:
        await apply_admin_reset()
    except Exception as exc:  # never block boot; the login route tries again
        logger.error("Reset de emergência do admin não pôde rodar agora (%s).", type(exc).__name__)


async def _database_status() -> str:
    """"ok" when MongoDB answers a ping within 5 seconds, otherwise "erro"."""
    if not db_configured:
        return "erro"
    try:
        await asyncio.wait_for(client.admin.command("ping"), timeout=5)
        return "ok"
    except Exception as exc:
        logger.error("Ping no MongoDB falhou (%s).", type(exc).__name__)
        return "erro"


# Startup runs before the yield, shutdown after it. Add your own setup/teardown here.
@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.index_task = asyncio.create_task(ensure_indexes())  # background: a big index build must not block boot
    app.state.reset_task = asyncio.create_task(_startup_admin_reset())
    yield
    if client is not None:
        client.close()


# Create the main app without a prefix
app = FastAPI(lifespan=lifespan)

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Add your routes to the router instead of directly to app
@api_router.get("/")
async def root():
    return {"message": "Hello World"}


@api_router.get("/health")
async def health():
    """Shows which required env vars are missing (names only, never values) and whether MongoDB answers."""
    missing = missing_vars()
    database = await _database_status()
    status = "missing_config" if missing else ("ok" if database == "ok" else "database_error")
    return {"status": status, "database": database, "missing_env_vars": missing}


@api_router.get("/config")
async def public_config():
    """Public, non-secret settings the login screen needs (support contact)."""
    return {"support_whatsapp_url": support_whatsapp_url()}

api_router.include_router(dashboard.router)
api_router.include_router(logs.router)
api_router.include_router(tasks.router)
api_router.include_router(analysis.router)
api_router.include_router(analysis_extra.router)
api_router.include_router(call_report.router)
api_router.include_router(auth.router)
api_router.include_router(history.router)
api_router.include_router(feedback.router)
api_router.include_router(admin.router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=[origin.strip() for origin in os.environ.get('CORS_ORIGINS', '*').split(',') if origin.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include the router in the main app as the final statement so every route is served.
app.include_router(api_router)
