from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

import models
import schemas
from database import get_db
from dependencies import get_current_manager

router = APIRouter(
    prefix="/manager",
    tags=["Manager"]
)

@router.get("/attendance", response_model=List[schemas.AttendanceResponse])
def get_all_attendance(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_manager)):
    records = db.query(models.Attendance).order_by(models.Attendance.date.desc()).all()
    
    # Optional: Attach employee name to response if needed, 
    # but the schema for AttendanceResponse only has employee_id.
    # To include employee name, we could join, but let's just return what schema allows.
    return records

@router.get("/leaves", response_model=List[schemas.LeaveApplicationResponse])
def get_all_leaves(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_manager)):
    leaves = db.query(models.LeaveApplication).order_by(models.LeaveApplication.start_date.desc()).all()
    
    result = []
    for leave in leaves:
        leave_dict = leave.__dict__.copy()
        if leave.employee:
            leave_dict["employee_name"] = leave.employee.name
        result.append(leave_dict)
    
    return result

@router.put("/leaves/{leave_id}/approve", response_model=schemas.LeaveApplicationResponse)
def approve_leave(leave_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_manager)):
    leave = db.query(models.LeaveApplication).filter(models.LeaveApplication.id == leave_id).first()
    if not leave:
        raise HTTPException(status_code=404, detail="Leave application not found")
    
    leave.status = "Approved"
    db.commit()
    db.refresh(leave)
    
    leave_dict = leave.__dict__.copy()
    if leave.employee:
        leave_dict["employee_name"] = leave.employee.name
    return leave_dict

@router.put("/leaves/{leave_id}/reject", response_model=schemas.LeaveApplicationResponse)
def reject_leave(leave_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_manager)):
    leave = db.query(models.LeaveApplication).filter(models.LeaveApplication.id == leave_id).first()
    if not leave:
        raise HTTPException(status_code=404, detail="Leave application not found")
    
    leave.status = "Rejected"
    db.commit()
    db.refresh(leave)
    
    leave_dict = leave.__dict__.copy()
    if leave.employee:
        leave_dict["employee_name"] = leave.employee.name
    return leave_dict
