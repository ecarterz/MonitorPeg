from datetime import datetime
from fastapi import APIRouter, Depends, Request, Form, HTTPException, File, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
import shutil
import uuid
from pathlib import Path
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select
from app.database import get_session
from app.models import Employee, ActivityLog, EmployeeStatus

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

def get_current_user(request: Request, session: Session = Depends(get_session)) -> Employee:
    user_id = request.cookies.get("user_id")
    if not user_id:
        return None
    return session.get(Employee, int(user_id))

@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, user: Employee = Depends(get_current_user), session: Session = Depends(get_session)):
    if not user:
        return RedirectResponse(url="/login")
    
    employees = []
    if user.role == "admin":
        employees = session.exec(select(Employee)).all()
        
    return templates.TemplateResponse("dashboard.html", {
        "request": request, 
        "user": user, 
        "statuses": EmployeeStatus,
        "employees": employees
    })

@router.post("/api/status")
async def update_status(
    request: Request,
    status: EmployeeStatus = Form(...),
    details: str = Form(None),
    user: Employee = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Update user status
    user.current_status = status
    user.last_activity = details
    user.last_updated = datetime.now()
    session.add(user)
    
    # Log activity
    log = ActivityLog(employee_id=user.id, action="Status Update", details=f"{status}: {details}")
    session.add(log)
    
    session.commit()
    session.refresh(user)
    
    # Return updated partial for HTMX
    return templates.TemplateResponse("partials/user_status.html", {"request": request, "user": user})

@router.get("/api/v1/employees/search", response_class=HTMLResponse)
def search_employees(
    request: Request,
    q: str = "",
    user: Employee = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if not user or user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
        
    query = select(Employee)
    if q:
        query = query.where(
            (Employee.full_name.contains(q)) | 
            (Employee.username.contains(q))
        )
        
    employees = session.exec(query).all()
    
    return templates.TemplateResponse("partials/admin_employee_table_rows.html", {
        "request": request, 
        "employees": employees,
        "user": user
    })

@router.post("/api/v1/employees")
def create_employee(
    request: Request,
    full_name: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    role: str = Form(...),
    photo: UploadFile = File(None),
    user: Employee = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if not user or user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    
    # Check uniqueness
    existing = session.exec(select(Employee).where(Employee.username == username)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    profile_photo_path = None
    if photo and photo.filename:
        upload_dir = Path("app/static/uploads")
        upload_dir.mkdir(parents=True, exist_ok=True)
        file_extension = Path(photo.filename).suffix
        unique_filename = f"{username}_{uuid.uuid4().hex}{file_extension}"
        file_path = upload_dir / unique_filename
        
        try:
            with file_path.open("wb") as buffer:
                shutil.copyfileobj(photo.file, buffer)
            profile_photo_path = f"/static/uploads/{unique_filename}"
        finally:
            photo.file.close()

    new_employee = Employee(
        full_name=full_name,
        username=username,
        password=password, 
        role=role,
        current_status=EmployeeStatus.ABSENT,
        profile_photo=profile_photo_path
    )
    session.add(new_employee)
    session.commit()
    
    return {"status": "success", "message": "Employee created successfully"}

@router.patch("/api/v1/employees/{employee_id}")
async def update_employee(
    employee_id: int,
    request: Request,
    full_name: str = Form(None),
    username: str = Form(None),
    password: str = Form(None),
    role: str = Form(None),
    status: str = Form(None),
    clock_in: str = Form(None),
    clock_out: str = Form(None),
    photo: UploadFile = File(None),
    user: Employee = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    # Determine permissions
    is_admin = user.role == "admin"
    is_self = user.id == employee_id
    
    if not is_admin and not is_self:
        raise HTTPException(status_code=403, detail="Forbidden")
        
    employee = session.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    print(f"DEBUG: update_employee params - name:{full_name}, photo:{photo.filename if photo else 'None'}")

    if full_name:
        employee.full_name = full_name
        
    if username and is_admin:
         if username != employee.username:
             existing = session.exec(select(Employee).where(Employee.username == username)).first()
             if existing:
                 raise HTTPException(status_code=400, detail="Username already exists")
             employee.username = username
             
    if role and is_admin:
        employee.role = role
        
    if status and is_admin:
        try:
            employee.current_status = EmployeeStatus(status)
            employee.last_updated = datetime.now()
        except ValueError:
            pass
            
    if password:
        employee.password = password

    if is_admin:
        if clock_in is not None: # check None because empty string might be valid clear?
            employee.last_clock_in = clock_in
        if clock_out is not None:
            employee.last_clock_out = clock_out

    # Handle Photo Upload
    if photo and photo.filename:
        print(f"DEBUG: Processing photo: {photo.filename}")
        upload_dir = Path("app/static/uploads")
        upload_dir.mkdir(parents=True, exist_ok=True)
        file_extension = Path(photo.filename).suffix
        unique_filename = f"{employee.username}_{uuid.uuid4().hex}{file_extension}"
        file_path = upload_dir / unique_filename
        
        try:
            content = await photo.read()
            print(f"DEBUG: Read {len(content)} bytes")
            with file_path.open("wb") as buffer:
                buffer.write(content)
            employee.profile_photo = f"/static/uploads/{unique_filename}"
            print(f"DEBUG: Saved to {employee.profile_photo}")
        except Exception as e:
            print(f"DEBUG: Upload error: {e}")
        finally:
            await photo.close()

    session.add(employee)
    session.commit()
    session.refresh(employee)
    
    return {"status": "success", "message": "Employee updated successfully", "employee": employee}

@router.delete("/api/v1/employees/{employee_id}")
def delete_employee(
    employee_id: int,
    user: Employee = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if not user or user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
        
    employee_to_delete = session.get(Employee, employee_id)
    if not employee_to_delete:
         raise HTTPException(status_code=404, detail="Employee not found")
         
    if employee_to_delete.id == user.id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
        
    session.delete(employee_to_delete)
    session.commit()
    
    # Return 200 with JSON or empty HTML with trigger header?
    # Since existing HTMX might expect a swap, we can return empty string but TRIGGER a toast
    response = HTMLResponse("")
    response.headers["HX-Trigger"] = '{"showMessage": {"message": "Employee deleted successfully", "type": "success"}}'
    return response
