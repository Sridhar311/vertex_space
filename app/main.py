"""
VertexSpace — FastAPI application entry point.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import auth, resources, bookings, waitlist, best_slots

app = FastAPI(
    title="VertexSpace Resource Booking API",
    description=(
        "Production-grade workplace resource booking system. "
        "All timestamps stored in UTC; business logic in IST (Asia/Kolkata)."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — tighten origins for production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(auth.router,       prefix=API_PREFIX)
app.include_router(resources.router,  prefix=API_PREFIX)
app.include_router(bookings.router,   prefix=API_PREFIX)
app.include_router(waitlist.router,   prefix=API_PREFIX)
app.include_router(best_slots.router, prefix=API_PREFIX)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "VertexSpace"}
