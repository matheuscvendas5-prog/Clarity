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
from lib.db import client, ensure_indexes
from routers import admin, analysis, auth, dashboard, feedback, history, logs, tasks


# Startup runs before the yield, shutdown after it. Add your own setup/teardown here.
@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.index_task = asyncio.create_task(ensure_indexes())  # background: a big index build must not block boot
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
    """Shows which required env vars are missing (names only, never values)."""
    missing = missing_vars()
    return {"status": "ok" if not missing else "missing_config", "missing_env_vars": missing}

api_router.include_router(dashboard.router)
api_router.include_router(logs.router)
api_router.include_router(tasks.router)
api_router.include_router(analysis.router)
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
