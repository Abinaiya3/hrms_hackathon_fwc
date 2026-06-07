from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime, date, time
from models import RoleEnum, JobStatusEnum, ApplicationStatusEnum

# Authentication
class CandidateRegister(BaseModel):
    name: str
    email: EmailStr
    phone: str
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class EmployeeResponse(BaseModel):
    employee_id: int
    emp_code: str
    name: str
    email: str
    phone: str
    initial_password: Optional[str] = None
    joining_date: date
    designation: str

    class Config:
        from_attributes = True

# Attendance
class AttendanceCreate(BaseModel):
    date: date
    check_in_time: time
    status: str = "Present"

class AttendanceResponse(BaseModel):
    id: int
    employee_id: int
    date: date
    check_in_time: time
    status: str

    class Config:
        from_attributes = True

# Leave Applications
class LeaveApplicationCreate(BaseModel):
    leave_type: str
    reason: str
    start_date: date
    end_date: date

class LeaveApplicationResponse(BaseModel):
    id: int
    employee_id: int
    leave_type: str
    reason: str
    start_date: date
    end_date: date
    status: str
    
    # Employee info for manager dashboard
    employee_name: Optional[str] = None

    class Config:
        from_attributes = True

class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    phone: str
    role: RoleEnum
    employee_record: Optional[EmployeeResponse] = None

    class Config:
        from_attributes = True

# Jobs
class JobCreate(BaseModel):
    title: str

class JobResponse(BaseModel):
    id: int
    title: str
    status: JobStatusEnum
    created_at: datetime
    
    class Config:
        from_attributes = True

class JobDetailResponse(JobResponse):
    extracted_job_description_text: str

# Applications
class AIResumeScreeningResponse(BaseModel):
    resume_score: float
    matched_skills: List[str]
    missing_skills: List[str]
    summary: str

class ApplicationResponse(BaseModel):
    id: int
    candidate_id: int
    job_id: int
    resume_score: Optional[float] = None
    status: ApplicationStatusEnum
    applied_at: datetime
    
    # Candidate info
    candidate_name: Optional[str] = None
    candidate_email: Optional[str] = None
    # Job info
    job_title: Optional[str] = None
    # Resume skills
    matched_skills: Optional[str] = None
    resume_pdf: Optional[str] = None
    # Interview schedule
    interview_date: Optional[str] = None
    interview_time: Optional[str] = None
    interview_status: Optional[str] = None
    # Interview result scores
    technical_score: Optional[float] = None
    communication_score: Optional[float] = None
    overall_score: Optional[float] = None
    interview_feedback: Optional[str] = None

    class Config:
        from_attributes = True

class ApplicationDetailResponse(ApplicationResponse):
    matched_skills: Optional[str] = None
    missing_skills: Optional[str] = None
    summary: Optional[str] = None
    extracted_resume_text: str

class HireRequest(BaseModel):
    joining_date: date
    company_email: str
    password: str
    designation: str

# Interviews
class InterviewSchedule(BaseModel):
    interview_date: date
    interview_time: time

class InterviewResponse(BaseModel):
    id: int
    application_id: int
    interview_date: date
    interview_time: time
    status: str

    class Config:
        from_attributes = True

class InterviewAnswer(BaseModel):
    answer: str

class InterviewEvaluationResponse(BaseModel):
    technical_score: float
    communication_score: float
    overall_score: float
    feedback: str

# Employee (Moved to top)
