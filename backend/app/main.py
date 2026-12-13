"""ATHAR : backend M1 (FastAPI + SQLModel/SQLite).

Lancer :  uvicorn app.main:app --reload
Docs :    http://localhost:8000/docs
"""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .db import init_db
from .routers import admin, auth, cases, dashboard, me, ml, students, workflow

API_VERSION = "0.1.0"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="ATHAR API",
    version=API_VERSION,
    description="ATHAR platform API: cases, pseudonymised data, agent outputs, 4 human locks, audit, ML/DL screening (/ml).",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ATHAR_CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(","),
    allow_methods=["*"], allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request, call_next):
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    return resp


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok", "version": API_VERSION}


for r in (auth.router, me.router, students.router, cases.router, workflow.router, dashboard.router, admin.router, ml.router):
    app.include_router(r)
