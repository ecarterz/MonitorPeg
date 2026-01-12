from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlmodel import Session, select
from app.database import get_session
from app.models import Employee
from app.schemas import EmployeeCreate, EmployeeRead, EmployeeUpdate
from fastapi import File, UploadFile, Form
import shutil
import uuid
from pathlib import Path

router = APIRouter(prefix="/api/v1", tags=["api"])

@router.get("/employees", response_model=List[EmployeeRead])
def read_employees(
    offset: int = 0,
    limit: int = Query(default=100, le=100),
    session: Session = Depends(get_session)
):
    employees = session.exec(select(Employee).offset(offset).limit(limit)).all()
    return employees

@router.post("/employees", response_model=EmployeeRead)
def create_employee(
    full_name: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    role: str = Form(...),
    photo: UploadFile = File(None),
    session: Session = Depends(get_session)
):
    # Check if username exists
    existing_user = session.exec(select(Employee).where(Employee.username == username)).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already registered")
        
    db_employee = Employee(
        full_name=full_name,
        username=username,
        password=password, # Should hash in production
        role=role
    )
    
    if photo:
        upload_dir = Path("app/static/uploads")
        upload_dir.mkdir(parents=True, exist_ok=True)
        file_extension = Path(photo.filename).suffix
        unique_filename = f"{username}_{uuid.uuid4().hex}{file_extension}"
        file_path = upload_dir / unique_filename
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(photo.file, buffer)
        db_employee.profile_photo = f"/static/uploads/{unique_filename}"
        
    session.add(db_employee)
    session.commit()
    session.refresh(db_employee)
    return db_employee

@router.get("/employees/{employee_id}", response_model=EmployeeRead)
def read_employee(
    employee_id: int,
    session: Session = Depends(get_session)
):
    employee = session.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee

@router.patch("/employees/{employee_id}", response_model=EmployeeRead)
def update_employee(
    employee_id: int,
    full_name: str = Form(None),
    username: str = Form(None),
    password: str = Form(None),
    role: str = Form(None),
    photo: UploadFile = File(None),
    session: Session = Depends(get_session)
):
    db_employee = session.get(Employee, employee_id)
    if not db_employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    if full_name is not None:
        db_employee.full_name = full_name
    if username is not None:
        db_employee.username = username
    if password is not None and password != "":
        db_employee.password = password
    if role is not None:
        db_employee.role = role
        
    if photo:
        upload_dir = Path("app/static/uploads")
        upload_dir.mkdir(parents=True, exist_ok=True)
        file_extension = Path(photo.filename).suffix
        unique_filename = f"{db_employee.username}_{uuid.uuid4().hex}{file_extension}"
        file_path = upload_dir / unique_filename
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(photo.file, buffer)
        db_employee.profile_photo = f"/static/uploads/{unique_filename}"
        
    session.add(db_employee)
    session.commit()
    session.refresh(db_employee)
    return db_employee

@router.delete("/employees/{employee_id}")
def delete_employee(
    employee_id: int,
    session: Session = Depends(get_session)
):
    employee = session.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    session.delete(employee)
    session.commit()
    return Response(status_code=204)
