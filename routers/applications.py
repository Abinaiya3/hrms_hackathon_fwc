from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from typing import List
import os
import uuid
import json
from datetime import date

import models
import schemas
from database import get_db
from dependencies import get_current_candidate, get_current_hr
from services.pdf_extractor import extract_text_from_pdf
from services.gemini_ai import evaluate_resume

router = APIRouter(
    prefix="/applications",
    tags=["Applications"]
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/apply", response_model=schemas.ApplicationDetailResponse)
def apply_for_job(
    job_id: int = Form(...),
    resume_pdf: UploadFile = File(...),
    db: Session = Depends(get_db),
    candidate: models.User = Depends(get_current_candidate)
):
    job = db.query(models.Job).filter(models.Job.id == job_id, models.Job.status == models.JobStatusEnum.OPEN).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found or closed")

    # Check if already applied
    existing_app = db.query(models.Application).filter(
        models.Application.job_id == job_id,
        models.Application.candidate_id == candidate.id
    ).first()
    if existing_app:
        raise HTTPException(status_code=400, detail="Already applied to this job")

    if not resume_pdf.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Save PDF
    file_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{file_id}_{resume_pdf.filename}")
    with open(file_path, "wb") as f:
        f.write(resume_pdf.file.read())
    
    # Extract text
    resume_text = extract_text_from_pdf(file_path)
    
    # Evaluate with Gemini
    ai_result = evaluate_resume(job.extracted_job_description_text, resume_text)
    
    new_app = models.Application(
        candidate_id=candidate.id,
        job_id=job_id,
        resume_pdf=file_path,
        extracted_resume_text=resume_text,
        resume_score=ai_result.get("resume_score", 0),
        matched_skills=json.dumps(ai_result.get("matched_skills", [])),
        missing_skills=json.dumps(ai_result.get("missing_skills", [])),
        summary=ai_result.get("summary", ""),
        status=models.ApplicationStatusEnum.APPLIED
    )
    db.add(new_app)
    db.commit()
    db.refresh(new_app)
    return new_app

@router.get("", response_model=List[schemas.ApplicationResponse])
def get_applications_for_hr(
    min_resume_score: float = 50.0,
    db: Session = Depends(get_db),
    hr_user: models.User = Depends(get_current_hr)
):
    apps = db.query(models.Application).filter(models.Application.resume_score > min_resume_score).all()
    
    result = []
    for app in apps:
        app_dict = app.__dict__.copy()
        app_dict["candidate_name"] = app.candidate.name if app.candidate else None
        app_dict["candidate_email"] = app.candidate.email if app.candidate else None
        app_dict["job_title"] = app.job.title if app.job else None

        # Interview schedule info
        iv = app.interview
        if iv:
            app_dict["interview_date"] = iv.interview_date.isoformat() if iv.interview_date else None
            app_dict["interview_time"] = iv.interview_time.strftime("%H:%M") if iv.interview_time else None
            app_dict["interview_status"] = iv.status

            # Interview result scores (if completed)
            if iv.result:
                app_dict["technical_score"] = iv.result.technical_score
                app_dict["communication_score"] = iv.result.communication_score
                app_dict["overall_score"] = iv.result.overall_score
                app_dict["interview_feedback"] = iv.result.feedback
            else:
                app_dict["technical_score"] = None
                app_dict["communication_score"] = None
                app_dict["overall_score"] = None
                app_dict["interview_feedback"] = None
        else:
            app_dict["interview_date"] = None
            app_dict["interview_time"] = None
            app_dict["interview_status"] = None
            app_dict["technical_score"] = None
            app_dict["communication_score"] = None
            app_dict["overall_score"] = None
            app_dict["interview_feedback"] = None

        result.append(app_dict)
        
    return result

@router.put("/{app_id}/shortlist", response_model=schemas.ApplicationResponse)
def shortlist_application(app_id: int, db: Session = Depends(get_db), hr_user: models.User = Depends(get_current_hr)):
    app = db.query(models.Application).filter(models.Application.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    
    app.status = models.ApplicationStatusEnum.SHORTLISTED
    db.commit()
    db.refresh(app)
    return app

@router.put("/{app_id}/reject", response_model=schemas.ApplicationResponse)
def reject_application(app_id: int, db: Session = Depends(get_db), hr_user: models.User = Depends(get_current_hr)):
    app = db.query(models.Application).filter(models.Application.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    
    app.status = models.ApplicationStatusEnum.REJECTED
    db.commit()
    db.refresh(app)
    return app

@router.put("/{app_id}/select", response_model=schemas.ApplicationResponse)
def select_candidate(app_id: int, request: schemas.HireRequest, db: Session = Depends(get_db), hr_user: models.User = Depends(get_current_hr)):
    app = db.query(models.Application).filter(models.Application.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if app.status != models.ApplicationStatusEnum.SHORTLISTED:
        raise HTTPException(status_code=400, detail="Only shortlisted candidates can be selected")
    
    app.status = models.ApplicationStatusEnum.SELECTED
    
    # Check if employee record exists
    emp = db.query(models.Employee).filter(models.Employee.user_id == app.candidate_id).first()
    if not emp:
        # Convert candidate to employee
        candidate = app.candidate
        
        # Generate EMP ID
        total_emps = db.query(models.Employee).count()
        emp_code = f"EMP{total_emps + 1:03d}"
        
        # Create a new Employee User record
        import auth
        new_user = models.User(
            name=candidate.name,
            email=request.company_email,
            phone=candidate.phone,
            password_hash=auth.get_password_hash(request.password),
            role=models.RoleEnum.EMPLOYEE
        )
        db.add(new_user)
        db.flush() # flush to get new_user.id
        
        new_emp = models.Employee(
            emp_code=emp_code,
            user_id=new_user.id,
            candidate_id=candidate.id,
            name=candidate.name,
            email=request.company_email,
            phone=candidate.phone,
            initial_password=request.password,
            joining_date=request.joining_date,
            designation=request.designation
        )
        db.add(new_emp)

    db.commit()
    db.refresh(app)
    return app
