from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal, init_db
from app.routers import (
    auth,
    clients,
    dashboard,
    debtors,
    expiring,
    membership_types,
    memberships,
    pages,
    payments,
    settings as settings_router,
    statistics,
    visits,
)
from app.seed import seed_admin, seed_demo, seed_membership_types

APP_DIR = Path(__file__).resolve().parent
TEMPLATES = Jinja2Templates(directory=APP_DIR / "templates")

app = FastAPI(
    title="Fitness Gym Admin Panel",
    description="Fitness zal boshqaruv tizimi: mijozlar, abonementlar, to‘lovlar, tashriflar, statistika.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)
app.state.templates = TEMPLATES

app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")

for r in (
    auth.router,
    dashboard.router,
    clients.router,
    memberships.router,
    membership_types.router,
    payments.router,
    visits.router,
    expiring.router,
    debtors.router,
    statistics.router,
    settings_router.router,
    pages.router,
):
    app.include_router(r)


@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, exc: IntegrityError):
    return JSONResponse(status_code=400, content={"detail": "Ma'lumotlar bazasi chekloviga zid so‘rov"})


@app.on_event("startup")
def on_startup():
    init_db()
    with SessionLocal() as db:
        seed_admin(db)
        seed_membership_types(db)
        seed_demo(db)