from typing import Optional
from sqlmodel import SQLModel
from app.models import EmployeeStatus

class EmployeeBase(SQLModel):
    username: str
    full_name: str
    role: str = "staff"
    current_status: EmployeeStatus = EmployeeStatus.ABSENT
    last_activity: Optional[str] = None

class EmployeeCreate(EmployeeBase):
    password: str

class EmployeeUpdate(SQLModel):
    username: Optional[str] = None
    full_name: Optional[str] = None
    role: Optional[str] = None
    password: Optional[str] = None
    current_status: Optional[EmployeeStatus] = None
    last_activity: Optional[str] = None

class EmployeeRead(EmployeeBase):
    id: int
