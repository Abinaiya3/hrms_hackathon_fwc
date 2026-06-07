from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from database import engine, Base, SessionLocal
import models
import auth
from routers import auth_router, jobs, applications, candidate_router, interviews, employee, manager

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI-Powered Recruitment Management System")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router.router)
app.include_router(jobs.router)
app.include_router(candidate_router.router)
app.include_router(applications.router)
app.include_router(interviews.router)
app.include_router(employee.router)
app.include_router(manager.router)

@app.on_event("startup")
def create_default_hr():
    db = SessionLocal()
    hr_email = "hr@gmail.com"
    existing_hr = db.query(models.User).filter(models.User.email == hr_email).first()
    if not existing_hr:
        hashed_password = auth.get_password_hash("hr@123")
        hr_user = models.User(
            name="Default HR",
            email=hr_email,
            phone="0000000000",
            password_hash=hashed_password,
            role=models.RoleEnum.HR
        )
        db.add(hr_user)
        db.commit()

    manager_email = "manager@gmail.com"
    existing_manager = db.query(models.User).filter(models.User.email == manager_email).first()
    if not existing_manager:
        hashed_password = auth.get_password_hash("manager@123")
        manager_user = models.User(
            name="Default Manager",
            email=manager_email,
            phone="0000000000",
            password_hash=hashed_password,
            role=models.RoleEnum.MANAGER
        )
        db.add(manager_user)
        db.commit()
    db.close()

@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")

import os
os.makedirs("frontend", exist_ok=True)
app.mount("/static", StaticFiles(directory="frontend"), name="static")

os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
