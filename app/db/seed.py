"""
Seed script — inserts sample departments, users, and resources.
Run AFTER init_db.py.

Usage:
    python -m app.db.seed
"""
from app.database import SessionLocal
from app.db.init_db import init_db
from app.models.user import User, Department, Role
from app.models.resource import Resource, ResourceType
from app.core.security import hash_password

DEPARTMENTS = [
    "Engineering",
    "Product",
    "Design",
    "Operations",
]

USERS = [
    # (email, full_name, password, role, dept_index)
    ("admin@vertexspace.io",        "Alice Admin",    "Admin@1234",    Role.ADMIN,       None),
    ("dept_eng@vertexspace.io",     "Bob Dept Admin", "DeptAdm@1234",  Role.DEPT_ADMIN,  0),
    ("alice@vertexspace.io",        "Alice Engineer", "User@1234",     Role.USER,        0),
    ("bob@vertexspace.io",          "Bob Designer",   "User@1234",     Role.USER,        2),
    ("carol@vertexspace.io",        "Carol Product",  "User@1234",     Role.USER,        1),
]

RESOURCES = [
    # (name, type, dept_index, capacity, location)
    ("Conference Room A",   ResourceType.ROOM,    0,    10, "Floor 3, East Wing"),
    ("Conference Room B",   ResourceType.ROOM,    1,     6, "Floor 2, West Wing"),
    ("Meeting Pod 1",       ResourceType.ROOM,    None,  4, "Floor 1, Hub"),
    ("Hot Desk Zone A-01",  ResourceType.DESK,    0,     1, "Floor 3, Open Plan"),
    ("Hot Desk Zone A-02",  ResourceType.DESK,    0,     1, "Floor 3, Open Plan"),
    ("Hot Desk Zone B-01",  ResourceType.DESK,    2,     1, "Floor 2, Creative"),
    ("Parking Bay P-01",    ResourceType.PARKING, None,  1, "Basement Level 1"),
    ("Parking Bay P-02",    ResourceType.PARKING, None,  1, "Basement Level 1"),
]


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        # Skip if already seeded
        if db.query(Department).count() > 0:
            print("⚠️  Database already seeded. Skipping.")
            return

        # Departments
        depts = []
        for name in DEPARTMENTS:
            d = Department(name=name)
            db.add(d)
            depts.append(d)
        db.flush()

        # Users
        for email, full_name, password, role, dept_idx in USERS:
            dept_id = depts[dept_idx].id if dept_idx is not None else None
            u = User(
                email=email,
                full_name=full_name,
                hashed_password=hash_password(password),
                role=role,
                department_id=dept_id,
            )
            db.add(u)
        db.flush()

        # Resources
        for name, rtype, dept_idx, capacity, location in RESOURCES:
            dept_id = depts[dept_idx].id if dept_idx is not None else None
            r = Resource(
                name=name,
                resource_type=rtype,
                department_id=dept_id,
                capacity=capacity,
                location=location,
            )
            db.add(r)

        db.commit()
        print("✅ Seed data inserted successfully.")
        print("\nSample credentials:")
        print("  ADMIN       → admin@vertexspace.io       / Admin@1234")
        print("  DEPT_ADMIN  → dept_eng@vertexspace.io   / DeptAdm@1234")
        print("  USER        → alice@vertexspace.io       / User@1234")

    except Exception as exc:
        db.rollback()
        raise exc
    finally:
        db.close()


if __name__ == "__main__":
    seed()
