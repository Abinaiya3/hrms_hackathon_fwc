from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import date, datetime

import models
import schemas
from database import get_db
from dependencies import get_current_employee

router = APIRouter(
    prefix="/employee",
    tags=["Employee"]
)

@router.get("/profile", response_model=schemas.EmployeeResponse)
def get_profile(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_employee)):
    employee = db.query(models.Employee).filter(models.Employee.user_id == current_user.id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee profile not found")
    return employee

@router.post("/attendance", response_model=schemas.AttendanceResponse)
def mark_attendance(attendance: schemas.AttendanceCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_employee)):
    employee = db.query(models.Employee).filter(models.Employee.user_id == current_user.id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    # Check if attendance already marked for the day
    existing = db.query(models.Attendance).filter(
        models.Attendance.employee_id == employee.employee_id,
        models.Attendance.date == attendance.date
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Attendance already marked for today")

    new_attendance = models.Attendance(
        employee_id=employee.employee_id,
        date=attendance.date,
        check_in_time=attendance.check_in_time,
        status=attendance.status
    )
    db.add(new_attendance)
    db.commit()
    db.refresh(new_attendance)
    return new_attendance

@router.get("/attendance", response_model=List[schemas.AttendanceResponse])
def get_my_attendance(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_employee)):
    employee = db.query(models.Employee).filter(models.Employee.user_id == current_user.id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    records = db.query(models.Attendance).filter(models.Attendance.employee_id == employee.employee_id).order_by(models.Attendance.date.desc()).all()
    return records

@router.post("/leave", response_model=schemas.LeaveApplicationResponse)
def apply_leave(leave: schemas.LeaveApplicationCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_employee)):
    employee = db.query(models.Employee).filter(models.Employee.user_id == current_user.id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    new_leave = models.LeaveApplication(
        employee_id=employee.employee_id,
        leave_type=leave.leave_type,
        reason=leave.reason,
        start_date=leave.start_date,
        end_date=leave.end_date
    )
    db.add(new_leave)
    db.commit()
    db.refresh(new_leave)
    return new_leave

@router.get("/leave", response_model=List[schemas.LeaveApplicationResponse])
def get_my_leaves(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_employee)):
    employee = db.query(models.Employee).filter(models.Employee.user_id == current_user.id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    leaves = db.query(models.LeaveApplication).filter(models.LeaveApplication.employee_id == employee.employee_id).order_by(models.LeaveApplication.start_date.desc()).all()
    return leaves
