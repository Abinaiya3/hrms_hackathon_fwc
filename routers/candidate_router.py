from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timezone

import models
import schemas
from database import get_db
from dependencies import get_current_candidate

router = APIRouter(
    prefix="/candidate",
    tags=["Candidate Dashboard"]
)

@router.get("/jobs", response_model=List[schemas.JobResponse])
def get_open_jobs(db: Session = Depends(get_db), candidate: models.User = Depends(get_current_candidate)):
    jobs = db.query(models.Job).filter(models.Job.status == models.JobStatusEnum.OPEN).all()
    return jobs

@router.get("/interviews")
def get_my_interviews(db: Session = Depends(get_db), candidate: models.User = Depends(get_current_candidate)):
    """Return all interviews scheduled for this candidate."""
    applications = db.query(models.Application).filter(
        models.Application.candidate_id == candidate.id
    ).all()

    result = []
    for app in applications:
        if app.interview:
            iv = app.interview
            result.append({
                "interview_id": iv.id,
                "job_title": app.job.title if app.job else f"Job #{app.job_id}",
                "interview_date": iv.interview_date.isoformat(),
                "interview_time": iv.interview_time.strftime("%H:%M"),
                "status": iv.status,
                "application_status": app.status,
            })
    return result
