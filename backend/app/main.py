from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import health, ideas, ledger, market, portfolio, risk, runs, settings as settings_routes, watchlist
from app.core.disclaimer import get_disclaimer
from app.db.base import init_db
from app.scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    print(f"[AlphaDesk] {get_disclaimer()}")
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(title="AlphaDesk", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(settings_routes.router)
app.include_router(ideas.router)
app.include_router(ledger.router)
app.include_router(runs.router)
app.include_router(watchlist.router)
app.include_router(market.router)
app.include_router(portfolio.router)
app.include_router(risk.router)
