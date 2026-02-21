# VertexSpace — Workplace Resource Booking API

## Quick Start

### 1. Prerequisites
- Python 3.11+
- PostgreSQL 15+

### 2. Setup
```bash
cd vertexspace

# Create virtualenv
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Configure environment
copy .env.example .env
# Edit .env and set DATABASE_URL, SECRET_KEY
```

### 3. Create PostgreSQL database
```sql
CREATE USER vertexspace_user WITH PASSWORD 'vertexspace_pass';
CREATE DATABASE vertexspace_db OWNER vertexspace_user;
```

### 4. Initialize DB + seed data
```bash
python -m app.db.seed
```

### 5. Run the server
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Explore
- Swagger UI → http://localhost:8000/docs
- ReDoc     → http://localhost:8000/redoc

---

## Project Structure
```
vertexspace/
├── .env                        # Local env variables (do not commit)
├── .env.example                # Template
├── requirements.txt
└── app/
    ├── __init__.py
    ├── main.py                 # FastAPI app + router registration
    ├── config.py               # pydantic-settings configuration
    ├── database.py             # SQLAlchemy engine + session + get_db
    ├── core/
    │   ├── security.py         # JWT + bcrypt
    │   ├── dependencies.py     # get_current_user, require_roles
    │   └── time_utils.py       # UTC/IST helpers, 15-min grid snapper
    ├── models/
    │   ├── user.py             # User, Department, Role
    │   ├── resource.py         # Resource, ResourceType
    │   ├── booking.py          # Booking, BookingStatus
    │   └── waitlist.py         # WaitlistEntry, WaitlistOffer
    ├── schemas/
    │   ├── user.py             # UserCreate/Read, Token, Login
    │   ├── resource.py         # ResourceCreate/Update/Read/Filter
    │   ├── booking.py          # BookingCreate/Read, BestSlot*
    │   └── waitlist.py         # WaitlistJoin/Entry/Offer
    ├── routers/
    │   ├── auth.py             # POST /auth/register|login
    │   ├── resources.py        # CRUD /resources
    │   ├── bookings.py         # /bookings CRUD + cancel
    │   ├── waitlist.py         # /waitlist join|accept|list|offers
    │   └── best_slots.py       # POST /best-slots
    ├── services/
    │   ├── booking_service.py  # Conflict detection + SELECT FOR UPDATE
    │   ├── waitlist_service.py # FIFO queue + 10-min offer window
    │   └── best_slot_service.py# 08:00-20:00 IST grid search
    └── db/
        ├── init_db.py          # create_all()
        └── seed.py             # Sample departments, users, resources
```

---

## API Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/api/v1/auth/register` | — | Register user |
| POST | `/api/v1/auth/login` | — | Get JWT token |
| POST | `/api/v1/auth/departments` | — | Create department |
| GET  | `/api/v1/auth/departments` | — | List departments |
| GET  | `/api/v1/resources` | ✅ | List + filter resources |
| POST | `/api/v1/resources` | DEPT_ADMIN+ | Create resource |
| GET  | `/api/v1/resources/{id}` | ✅ | Get resource |
| PATCH| `/api/v1/resources/{id}` | DEPT_ADMIN+ | Update resource |
| DELETE| `/api/v1/resources/{id}` | DEPT_ADMIN+ | Soft-delete |
| POST | `/api/v1/bookings` | ✅ | Create booking |
| GET  | `/api/v1/bookings` | ✅ | List bookings (scoped) |
| GET  | `/api/v1/bookings/{id}` | ✅ | Get booking |
| POST | `/api/v1/bookings/{id}/cancel` | ✅ | Cancel booking |
| POST | `/api/v1/waitlist/join` | ✅ | Join waitlist |
| POST | `/api/v1/waitlist/accept` | ✅ | Accept offer |
| GET  | `/api/v1/waitlist` | ✅ | List waitlist entries |
| GET  | `/api/v1/waitlist/offers` | ✅ | My live offers |
| POST | `/api/v1/best-slots` | ✅ | Find top-5 slots |
| GET  | `/health` | — | Health check |

---

## Business Rules

| Rule | Implementation |
|------|---------------|
| UTC storage | All `DateTime` columns use `timezone=True` |
| IST business logic | `pytz.timezone("Asia/Kolkata")` in `time_utils.py` |
| 15-min grid | `is_on_grid()` validates start/end in `booking_service` |
| 15-min buffer | `effective_end_utc = end_utc + 15min`; stored in DB |
| Conflict detection | Overlapping interval check on `effective_end_utc` |
| Concurrency | `SELECT FOR UPDATE` on resource row before insert |
| Waitlist FIFO | Ordered by `created_at`; position column stored |
| Offer validity | 10-min window; `expires_at_utc` checked on accept |
| Offer slot blocking | Live offers block regular bookings in conflict check |
| Best-slot hours | 08:00–20:00 IST; grid-walked in 15-min increments |

---

## Sample Credentials (after seed)

| Role | Email | Password |
|------|-------|----------|
| ADMIN | admin@vertexspace.io | Admin@1234 |
| DEPT_ADMIN | dept_eng@vertexspace.io | DeptAdm@1234 |
| USER | alice@vertexspace.io | User@1234 |
