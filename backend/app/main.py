import os
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

from datetime import date

from fastapi import Depends, FastAPI, HTTPException, Response, Cookie, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .database import get_db
from .models import JobApplication, User
from .schemas import JobCreate, JobResponse, JobStatus, JobUpdate, JobExtractionRequest, JobExtractionResponse, UserCreate, UserLogin
from .security import hash_password, verify_password
from .token import create_access_token, decode_access_token

from .services.job_extraction_service import extract_job_details

import jwt

load_dotenv()

app = FastAPI()

allowed_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in allowed_origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

csrf_trusted_origins = os.getenv(
    "CSRF_TRUSTED_ORIGINS",
    "http://localhost:5173,http://localhost:8000"
).split(",")

csrf_trusted_origins = {
    origin.strip().rstrip("/")
    for origin in csrf_trusted_origins
    if origin.strip()
}

@app.middleware("http")
async def validate_request_origin(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        origin = request.headers.get("origin")

        if origin and origin.rstrip("/") not in csrf_trusted_origins:
            return JSONResponse(
                status_code=403,
                content={"detail": "Untrusted request origin"}
            )

    return await call_next(request)

def get_current_user(
        access_token: str | None = Cookie(default=None),
        db: Session=Depends(get_db)
):
    if not access_token:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated."
        )

    try:
        payload = decode_access_token(access_token)
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    user = db.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )
    return user

@app.get("/auth/me")
def read_current_user(
    current_user: User = Depends(get_current_user)
):
    return {
        "id": current_user.id,
        "email": current_user.email
    }


@app.get("/")
def home():
    return {"message": "this is awesome"}

@app.post("/auth/register")
def register(user_data: UserCreate, db: Session=Depends(get_db)):
    stmt = select(User).where(User.email == user_data.email)

    existing_user = db.scalar(stmt)

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Unable to create account. Please check your details or try logging in."
        )

    new_user = User(
        email=user_data.email,
        hashed_password=hash_password(user_data.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {"message": "Account created successfully"}

@app.post("/auth/login")
def login(user_data: UserLogin, response: Response, db: Session=Depends(get_db)):
    stmt = select(User).where(User.email == user_data.email)

    user = db.scalar(stmt)

    if not user or not verify_password(
        user_data.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token = create_access_token(user.id)

    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=True,
        samesite="none",
        max_age=1800
    )

    return {"message": "Login successful"}

@app.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie(
        key="access_token",
        httponly=True,
        secure=True,
        samesite="none"
    )

    return {"message": "Logout successful"}


@app.get("/jobs", response_model=list[JobResponse])
def get_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(JobApplication).filter(
        JobApplication.user_id == current_user.id
    ).all()

@app.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(
    job_id : int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    job = db.query(JobApplication).filter(
            JobApplication.id == job_id,
            JobApplication.user_id == current_user.id
        ).first()
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    return job


@app.post("/jobs", response_model=JobResponse, status_code=201)
def post_jobs(
    job: JobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)):
    new_job = JobApplication(
        user_id = current_user.id,
        company = job.company,
        position = job.position,
        job_url = str(job.job_url) if job.job_url is not None else None,
        status = JobStatus.SAVED,
        job_description = job.job_description,
        location = job.location,
        salary = job.salary,
        notes = job.notes,
        summary = job.summary,
        key_skills = job.key_skills
    )
    db.add(new_job)

    try:
        db.commit()
        db.refresh(new_job)
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database error"
        )

    return new_job

@app.post("/jobs/extract", response_model=JobExtractionResponse)
def extract_job(
    job: JobExtractionRequest,
    current_user: User = Depends(get_current_user)
):
    return extract_job_details(job.job_description)

@app.put("/jobs/{job_id}", response_model=JobResponse)
def edit_job(
    job_id : int,
    job: JobUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    updated_job = db.query(JobApplication).filter(
                JobApplication.id == job_id,
                JobApplication.user_id == current_user.id
            ).first()
    if updated_job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.company is not None:
        updated_job.company = job.company

    if job.position is not None:
        updated_job.position = job.position

    if "job_url" in job.model_fields_set:
        updated_job.job_url = (
            str(job.job_url) if job.job_url is not None else None
        )


    current_status = updated_job.status
    new_status = job.status

    if (current_status == JobStatus.SAVED
        and new_status in (
            JobStatus.APPLIED,
            JobStatus.WAITING,
            JobStatus.INTERVIEW,
        )):
        updated_job.date_applied = date.today()

    elif (current_status != JobStatus.SAVED
        and new_status == JobStatus.SAVED):
        updated_job.date_applied = None

    if job.status is not None:
        updated_job.status = new_status

    if "job_description" in job.model_fields_set:
        updated_job.job_description = job.job_description

    if "location" in job.model_fields_set:
        updated_job.location = job.location

    if "salary" in job.model_fields_set:
        updated_job.salary = job.salary

    if "notes" in job.model_fields_set:
        updated_job.notes = job.notes

    if "summary" in job.model_fields_set:
        updated_job.summary = job.summary

    if "key_skills" in job.model_fields_set:
        updated_job.key_skills = job.key_skills

    try:
        db.commit()
        db.refresh(updated_job)
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database error"
        )

    return updated_job


@app.delete("/jobs/{job_id}", status_code=204)
def delete_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    deleted_job =  db.query(JobApplication).filter(
        JobApplication.id == job_id,
        JobApplication.user_id == current_user.id
    ).first()

    if deleted_job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    db.delete(deleted_job)
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database error"
        )
    return


