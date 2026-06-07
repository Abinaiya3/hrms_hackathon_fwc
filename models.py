from sqlalchemy import Column, Integer, String, Float, ForeignKey, Text, DateTime, Enum, Date, Time
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import enum
from database import Base

class RoleEnum(str, enum.Enum):
    HR = "HR"
    CANDIDATE = "CANDIDATE"
    EMPLOYEE = "EMPLOYEE"
    MANAGER = "MANAGER"

class JobStatusEnum(str, enum.Enum):
    OPEN = "Open"
    CLOSED = "Closed"

class ApplicationStatusEnum(str, enum.Enum):
    APPLIED = "Applied"
    SHORTLISTED = "Shortlisted"
    REJECTED = "Rejected"
    SELECTED = "Selected"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(Enum(RoleEnum), nullable=False)

    applications = relationship("Application", back_populates="candidate")
    employee_record = relationship("Employee", foreign_keys="[Employee.user_id]", back_populates="user", uselist=False)

class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False)
    job_description_pdf = Column(String, nullable=False)
    extracted_job_description_text = Column(Text, nullable=False)
    status = Column(Enum(JobStatusEnum), default=JobStatusEnum.OPEN, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    applications = relationship("Application", back_populates="job")

class Application(Base):
    __tablename__ = "applications"
    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    resume_pdf = Column(String, nullable=False)
    extracted_resume_text = Column(Text, nullable=False)
    resume_score = Column(Float, nullable=True)
    status = Column(Enum(ApplicationStatusEnum), default=ApplicationStatusEnum.APPLIED, nullable=False)
    matched_skills = Column(Text, nullable=True) # store as JSON string or comma-separated
    missing_skills = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    applied_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    candidate = relationship("User", back_populates="applications")
    job = relationship("Job", back_populates="applications")
    interview = relationship("Interview", back_populates="application", uselist=False)

class Interview(Base):
    __tablename__ = "interviews"
    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    interview_date = Column(Date, nullable=False)
    interview_time = Column(Time, nullable=False)
    status = Column(String, default="Scheduled", nullable=False) # Scheduled, Completed

    application = relationship("Application", back_populates="interview")
    questions = relationship("InterviewQA", back_populates="interview")
    result = relationship("InterviewResult", back_populates="interview", uselist=False)

class InterviewQA(Base):
    __tablename__ = "interview_questions"
    id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.id"), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=True)
    step_number = Column(Integer, nullable=False) # 1 to 5

    interview = relationship("Interview", back_populates="questions")

class InterviewResult(Base):
    __tablename__ = "interview_results"
    id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.id"), unique=True, nullable=False)
    technical_score = Column(Float, nullable=False)
    communication_score = Column(Float, nullable=False)
    overall_score = Column(Float, nullable=False)
    feedback = Column(Text, nullable=True)

    interview = relationship("Interview", back_populates="result")

class Employee(Base):
    __tablename__ = "employees"
    employee_id = Column(Integer, primary_key=True, index=True)
    emp_code = Column(String, unique=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    candidate_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    phone = Column(String, nullable=False)
    initial_password = Column(String, nullable=True)
    joining_date = Column(Date, nullable=False)
    designation = Column(String, nullable=False)

    user = relationship("User", foreign_keys=[user_id], back_populates="employee_record")
    candidate_user = relationship("User", foreign_keys=[candidate_id])
    attendance_records = relationship("Attendance", back_populates="employee")
    leave_applications = relationship("LeaveApplication", back_populates="employee")

class Attendance(Base):
    __tablename__ = "attendance"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.employee_id"), nullable=False)
    date = Column(Date, nullable=False)
    check_in_time = Column(Time, nullable=False)
    status = Column(String, nullable=False)

    employee = relationship("Employee", back_populates="attendance_records")

class LeaveApplication(Base):
    __tablename__ = "leave_applications"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.employee_id"), nullable=False)
    leave_type = Column(String, nullable=False)
    reason = Column(Text, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(String, default="Pending", nullable=False) # Pending, Approved, Rejected

    employee = relationship("Employee", back_populates="leave_applications")
