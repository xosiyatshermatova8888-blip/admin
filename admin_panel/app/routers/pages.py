from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.config import settings
from app.database import get_db
from app.deps import get_current_admin
from app.security import COOKIE_NAME, decode_access_token

router = APIRouter(include_in_schema=False)


def gym_name(db: Session) -> str:
    setting = db.get(models.SystemSetting, "gym_name")
    return setting.value if setting and setting.value else settings.gym_name


def render_page(request: Request, template: str, context: dict = {}, db: Session = None):
    return request.app.state.templates.TemplateResponse(
        request,
        template,
        {
            "request": request,
            "gym_name": gym_name(db),
            "admin_name": getattr(request.state, "admin_name", ""),
            **context,
        },
    )


def require_page(request: Request):
    token = request.cookies.get(COOKIE_NAME)
    admin_id = decode_access_token(token) if token else None
    if admin_id is None:
        return RedirectResponse(url="/login", status_code=303)


@router.get("/", response_class=HTMLResponse)
@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, db: Session = Depends(get_db)):
    if decode_access_token(request.cookies.get(COOKIE_NAME) or "") is not None:
        return RedirectResponse(url="/dashboard", status_code=303)
    if not request.url.path == "/login":
        return RedirectResponse(url="/login", status_code=303)
    return render_page(request, "login.html", db=db)


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(request: Request, db: Session = Depends(get_db)):
    redirect = require_page(request)
    if redirect:
        return redirect
    admin = get_current_admin(request, db)
    request.state.admin_name = admin.full_name or admin.username
    return render_page(request, "dashboard.html", {"active": "dashboard"}, db=db)


@router.get("/payments", response_class=HTMLResponse)
def payments_page(request: Request, db: Session = Depends(get_db)):
    redirect = require_page(request)
    if redirect:
        return redirect
    admin = get_current_admin(request, db)
    request.state.admin_name = admin.full_name or admin.username
    return render_page(request, "payments.html", {"active": "payments"}, db=db)


@router.get("/visits", response_class=HTMLResponse)
def visits_page(request: Request, db: Session = Depends(get_db)):
    redirect = require_page(request)
    if redirect:
        return redirect
    admin = get_current_admin(request, db)
    request.state.admin_name = admin.full_name or admin.username
    return render_page(request, "visits.html", {"active": "visits"}, db=db)


@router.get("/debtors", response_class=HTMLResponse)
def debtors_page(request: Request, db: Session = Depends(get_db)):
    redirect = require_page(request)
    if redirect:
        return redirect
    admin = get_current_admin(request, db)
    request.state.admin_name = admin.full_name or admin.username
    return render_page(request, "debtors.html", {"active": "debtors"}, db=db)


@router.get("/statistics", response_class=HTMLResponse)
def statistics_page(request: Request, db: Session = Depends(get_db)):
    redirect = require_page(request)
    if redirect:
        return redirect
    admin = get_current_admin(request, db)
    request.state.admin_name = admin.full_name or admin.username
    return render_page(request, "statistics.html", {"active": "statistics"}, db=db)


@router.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request, db: Session = Depends(get_db)):
    redirect = require_page(request)
    if redirect:
        return redirect
    admin = get_current_admin(request, db)
    request.state.admin_name = admin.full_name or admin.username
    return render_page(request, "settings.html", {"active": "settings"}, db=db)