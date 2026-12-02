"""Idempotent sample demonstration data for UMBB (Université M'Hamed Bougara de Boumerdès).

NOTE: The records below are realistic sample demonstration data created for academic
software testing and Cloud Computing deployment verification—not official UMBB notices.
"""

from datetime import datetime, timedelta, timezone

from app.extensions import db
from app.models import Administrator, Announcement, Department
from app.services.announcement_service import generate_unique_slug

SAMPLE_DEPARTMENTS = [
    {
        "name": "Department of Computer Science",
        "description": (
            "Sample demonstration entry: Covers software engineering, distributed systems, "
            "cloud computing, artificial intelligence, and cybersecurity tracks for Licence "
            "and Master students at UMBB."
        ),
        "image_url": None,
    },
    {
        "name": "Department of Mathematics",
        "description": (
            "Sample demonstration entry: Offers foundational and applied mathematics "
            "programs supporting engineering, data analysis, and scientific modeling."
        ),
        "image_url": None,
    },
    {
        "name": "Department of Physics",
        "description": (
            "Sample demonstration entry: Focuses on materials physics, energy systems, "
            "optics, and laboratory instrumentation."
        ),
        "image_url": None,
    },
    {
        "name": "Department of Electrical and Electronic Engineering",
        "description": (
            "Sample demonstration entry: Trains students in automation, telecommunications, "
            "embedded systems, and industrial power electronics."
        ),
        "image_url": None,
    },
    {
        "name": "Department of Process Engineering",
        "description": (
            "Sample demonstration entry: Dedicated to chemical processes, industrial safety, "
            "environmental engineering, and petrochemistry fundamentals."
        ),
        "image_url": None,
    },
    {
        "name": "Department of Economic and Management Sciences",
        "description": (
            "Sample demonstration entry: Covers finance, organizational management, "
            "quantitative economics, and digital enterprise governance."
        ),
        "image_url": None,
    },
]

SAMPLE_ANNOUNCEMENTS = [
    {
        "title": "[Demo] Academic Calendar Overview for the New Semester",
        "category": "Academic",
        "status": "published",
        "content": (
            "Demonstration notice for the UMBB portal.\n\n"
            "This sample announcement illustrates how semester schedules, course registration "
            "periods, and laboratory group assignments are published dynamically from PostgreSQL. "
            "Students are advised to consult their department notice boards for official dates."
        ),
    },
    {
        "title": "[Demo] Cloud Computing & Distributed Systems Lab Workshop",
        "category": "Events",
        "status": "published",
        "content": (
            "Demonstration notice for the UMBB portal.\n\n"
            "Master 1 students are invited to review the containerization and PaaS deployment "
            "practical guidelines covering VirtualBox, Ubuntu Server, Docker Compose, and managed "
            "cloud platforms."
        ),
    },
    {
        "title": "[Demo] Library Digital Access and Study Room Hours",
        "category": "Student Life",
        "status": "published",
        "content": (
            "Demonstration notice for the UMBB portal.\n\n"
            "This sample item demonstrates multi-paragraph announcement formatting, category "
            "filtering, and publication timestamps retrieved from the relational database."
        ),
    },
    {
        "title": "[Demo] Draft Examination Timetable Review (Internal)",
        "category": "Examinations",
        "status": "draft",
        "content": (
            "Internal draft demonstration notice.\n\n"
            "Draft announcements are visible only inside the protected UMBB administration "
            "dashboard and must never appear on public pages."
        ),
    },
]


def seed_demo_data() -> dict[str, int]:
    """Insert sample UMBB departments and announcements if they do not already exist."""
    departments_created = 0
    announcements_created = 0

    for item in SAMPLE_DEPARTMENTS:
        existing_dept = Department.query.filter_by(name=item["name"]).first()
        if existing_dept is None:
            dept = Department(
                name=item["name"],
                slug=generate_unique_slug(Department, item["name"]),
                description=item["description"],
                image_url=item["image_url"],
            )
            db.session.add(dept)
            departments_created += 1

    db.session.flush()

    admin = Administrator.query.order_by(Administrator.id.asc()).first()
    if admin is not None:
        now = datetime.now(timezone.utc)
        for index, item in enumerate(SAMPLE_ANNOUNCEMENTS):
            existing_ann = Announcement.query.filter_by(title=item["title"]).first()
            if existing_ann is None:
                is_pub = item["status"] == "published"
                timestamp = now - timedelta(days=index)
                ann = Announcement(
                    title=item["title"],
                    slug=generate_unique_slug(Announcement, item["title"]),
                    content=item["content"],
                    category=item["category"],
                    status=item["status"],
                    created_at=timestamp,
                    updated_at=timestamp,
                    published_at=timestamp if is_pub else None,
                    admin_id=admin.id,
                )
                db.session.add(ann)
                announcements_created += 1

    db.session.commit()
    return {
        "departments_created": departments_created,
        "announcements_created": announcements_created,
    }


if __name__ == "__main__":
    from app import create_app

    application = create_app()
    with application.app_context():
        result = seed_demo_data()
        print(
            f"Seeded {result['departments_created']} departments and "
            f"{result['announcements_created']} announcements."
        )
