from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, date

import models
import schemas
from database import get_db
from dependencies import get_current_hr, get_current_candidate
from services.gemini_ai import generate_interview_questions, evaluate_interview

router = APIRouter(
    prefix="/interview",
    tags=["Interviews"]
)

@router.post("/schedule", response_model=schemas.InterviewResponse)
def schedule_interview(
    application_id: int,
    schedule: schemas.InterviewSchedule,
    db: Session = Depends(get_db),
    hr_user: models.User = Depends(get_current_hr)
):
    app = db.query(models.Application).filter(models.Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    if app.status != models.ApplicationStatusEnum.SHORTLISTED:
        raise HTTPException(status_code=400, detail="Only shortlisted candidates can be scheduled for an interview")

    # Check if already scheduled
    existing = db.query(models.Interview).filter(models.Interview.application_id == application_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Interview already scheduled for this application")

    new_interview = models.Interview(
        application_id=application_id,
        interview_date=schedule.interview_date,
        interview_time=schedule.interview_time,
        status="Scheduled"
    )
    db.add(new_interview)
    db.commit()
    db.refresh(new_interview)
    return new_interview

@router.post("/start")
def start_interview(
    interview_id: int,
    db: Session = Depends(get_db),
    candidate: models.User = Depends(get_current_candidate)
):
    interview = db.query(models.Interview).filter(models.Interview.id == interview_id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    
    if interview.application.candidate_id != candidate.id:
        raise HTTPException(status_code=403, detail="Not authorized to access this interview")

    if interview.status == "Completed":
        raise HTTPException(status_code=400, detail="Interview is already completed")

    # Time check
    now = datetime.now()
    if now.date() != interview.interview_date or now.time() < interview.interview_time:
        raise HTTPException(status_code=400, detail="Interview not yet started or wrong date")

    # Check if questions already generated
    questions = db.query(models.InterviewQA).filter(models.InterviewQA.interview_id == interview.id).order_by(models.InterviewQA.step_number).all()
    
    if not questions:
        # Generate questions
        jd_text = interview.application.job.extracted_job_description_text
        resume_text = interview.application.extracted_resume_text
        generated_qs = generate_interview_questions(jd_text, resume_text)
        
        for i, q_text in enumerate(generated_qs):
            qa = models.InterviewQA(
                interview_id=interview.id,
                question=q_text,
                step_number=i+1
            )
            db.add(qa)
        db.commit()
        
        questions = db.query(models.InterviewQA).filter(models.InterviewQA.interview_id == interview.id).order_by(models.InterviewQA.step_number).all()

    # Find next unanswered question
    for q in questions:
        if q.answer is None:
            return {"message": "Interview Question", "question": q.question, "step": q.step_number}

    return {"message": "Interview completed", "status": "Completed"}

@router.post("/answer")
def answer_interview_question(
    interview_id: int,
    answer_in: schemas.InterviewAnswer,
    db: Session = Depends(get_db),
    candidate: models.User = Depends(get_current_candidate)
):
    interview = db.query(models.Interview).filter(models.Interview.id == interview_id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    
    if interview.application.candidate_id != candidate.id:
        raise HTTPException(status_code=403, detail="Not authorized")

    questions = db.query(models.InterviewQA).filter(models.InterviewQA.interview_id == interview.id).order_by(models.InterviewQA.step_number).all()
    
    unanswered = [q for q in questions if q.answer is None]
    if not unanswered:
        raise HTTPException(status_code=400, detail="No more questions to answer")

    current_q = unanswered[0]
    current_q.answer = answer_in.answer
    db.commit()

    if len(unanswered) == 1:
        # This was the last question, evaluate interview
        interview.status = "Completed"
        all_questions = db.query(models.InterviewQA).filter(
            models.InterviewQA.interview_id == interview.id
        ).order_by(models.InterviewQA.step_number).all()

        qa_pairs = [{"question": q.question, "answer": q.answer} for q in all_questions]
        resume_text = interview.application.extracted_resume_text or ""
        
        print(f"[INTERVIEW] Evaluating {len(qa_pairs)} Q&A pairs for interview #{interview.id}")
        eval_result = evaluate_interview(qa_pairs, resume_text=resume_text)
        
        result_record = models.InterviewResult(
            interview_id=interview.id,
            technical_score=eval_result.get("technical_score", 0),
            communication_score=eval_result.get("communication_score", 0),
            overall_score=eval_result.get("overall_score", 0),
            feedback=eval_result.get("feedback", "")
        )
        db.add(result_record)
        db.commit()
        return {"message": "Interview completed", "evaluation_generated": True}

    # Return next question
    next_q = unanswered[1]
    return {"message": "Interview Question", "question": next_q.question, "step": next_q.step_number}
