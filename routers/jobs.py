from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from typing import List
import os
import uuid

import models
import schemas
from database import get_db
from dependencies import get_current_hr
from services.pdf_extractor import extract_text_from_pdf

router = APIRouter(
    prefix="/jobs",
    tags=["Jobs"]
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/create", response_model=schemas.JobDetailResponse)
def create_job(
    title: str = Form(...),
    job_description_pdf: UploadFile = File(...),
    db: Session = Depends(get_db),
    hr_user: models.User = Depends(get_current_hr)
):
    if not job_description_pdf.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Save PDF
    file_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{file_id}_{job_description_pdf.filename}")
    with open(file_path, "wb") as f:
        f.write(job_description_pdf.file.read())
    
    # Extract text
    extracted_text = extract_text_from_pdf(file_path)
    
    new_job = models.Job(
        title=title,
        job_description_pdf=file_path,
        extracted_job_description_text=extracted_text,
        status=models.JobStatusEnum.OPEN
    )
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    return new_job

@router.get("", response_model=List[schemas.JobResponse])
def get_jobs(db: Session = Depends(get_db), hr_user: models.User = Depends(get_current_hr)):
    jobs = db.query(models.Job).all()
    return jobs

@router.get("/{job_id}", response_model=schemas.JobDetailResponse)
def get_job(job_id: int, db: Session = Depends(get_db), hr_user: models.User = Depends(get_current_hr)):
    job = db.query(models.Job).filter(models.Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@router.put("/{job_id}/close", response_model=schemas.JobResponse)
def close_job(job_id: int, db: Session = Depends(get_db), hr_user: models.User = Depends(get_current_hr)):
    job = db.query(models.Job).filter(models.Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job.status = models.JobStatusEnum.CLOSED
    db.commit()
    db.refresh(job)
    return job

@router.put("/{job_id}/open", response_model=schemas.JobResponse)
def open_job(job_id: int, db: Session = Depends(get_db), hr_user: models.User = Depends(get_current_hr)):
    job = db.query(models.Job).filter(models.Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job.status = models.JobStatusEnum.OPEN
    db.commit()
    db.refresh(job)
    return job
