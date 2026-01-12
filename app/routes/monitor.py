from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select
from app.database import get_session
from app.models import Employee

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/monitor", response_class=HTMLResponse)
def monitor_page(request: Request, session: Session = Depends(get_session)):
    employees = session.exec(select(Employee)).all()
    return templates.TemplateResponse("monitor.html", {"request": request, "employees": employees})

@router.get("/api/monitor/updates", response_class=HTMLResponse)
def monitor_updates(request: Request, session: Session = Depends(get_session)):
    employees = session.exec(select(Employee)).all()
    # We return the list partial to swap into the container
    return templates.TemplateResponse("partials/employee_list.html", {"request": request, "employees": employees})
