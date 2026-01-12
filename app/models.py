from typing import Optional
from datetime import datetime
from sqlmodel import Field, SQLModel
from enum import Enum
from pydantic import ConfigDict

class EmployeeStatus(str, Enum):
    ABSENT = "Absent"
    IN_OFFICE = "Di Kantor"
    OUT_OF_TOWN = "Dinas Luar Kota"
    IN_TOWN_DUTY = "Dinas Dalam Kota"

class Employee(SQLModel, table=True):
    model_config = ConfigDict(protected_namespaces=())
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)
    password: str # In production, hash this!
    full_name: str
    role: str = "Kajari", "Staff", "Kasubagbin","Kasi Pidsus","Kasi Intel","Kasi Pidsus", "Kasi Pidum"
    profile_photo: Optional[str] = None
    current_status: EmployeeStatus = Field(default=EmployeeStatus.ABSENT)
    last_activity: Optional[str] = None
    last_clock_in: Optional[str] = None # Stores time as "HH:MM"
    last_clock_out: Optional[str] = None # Stores time as "HH:MM"
    last_updated: datetime = Field(default_factory=datetime.now)

class ActivityLog(SQLModel, table=True):
    model_config = ConfigDict(protected_namespaces=())
    id: Optional[int] = Field(default=None, primary_key=True)
    employee_id: int = Field(foreign_key="employee.id")
    action: str
    details: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
