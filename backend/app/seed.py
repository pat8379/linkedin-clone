import secrets
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.models import Connection, ConnectionStatus, Education, Experience, Post, Skill, User

MAYA_EMAIL = "maya.chen@example.com"


def seed_if_empty(db: Session) -> None:
    existing = db.scalar(select(func.count()).select_from(User))
    if existing:
        return
    try:
        _load(db)
        db.commit()
    except IntegrityError:
        db.rollback()


def _user(email: str, full_name: str, headline: str, about: str, location: str) -> User:
    # Random hashes only. The plaintext is discarded so there is no shared sample password.
    return User(
        email=email,
        password_hash=hash_password(secrets.token_urlsafe(32)),
        full_name=full_name,
        headline=headline,
        about=about,
        location=location,
    )


def _load(db: Session) -> None:
    people = {
        "maya": _user(
            MAYA_EMAIL,
            "Maya Chen",
            "Product designer focused on calm, usable tools",
            "I design software for people who would rather be doing their actual work.",
            "Seattle, WA",
        ),
        "luis": _user(
            "luis.ortega@example.com",
            "Luis Ortega",
            "Backend engineer building reliable APIs",
            "I like small services, boring databases, and migrations that can run twice.",
            "Austin, TX",
        ),
        "priya": _user(
            "priya.shah@example.com",
            "Priya Shah",
            "Engineering manager, platforms",
            "I manage platform teams and spend most of my time unblocking other people.",
            "Chicago, IL",
        ),
        "jonah": _user(
            "jonah.blake@example.com",
            "Jonah Blake",
            "Data scientist who explains the chart",
            "I turn messy operational data into answers a team can actually use.",
            "Denver, CO",
        ),
        "andre": _user(
            "andre.okonkwo@example.com",
            "Andre Okonkwo",
            "Staff engineer, distributed systems",
            "I work on systems that stay up when one region has a bad day.",
            "Atlanta, GA",
        ),
        "elena": _user(
            "elena.vasquez@example.com",
            "Elena Vasquez",
            "Technical recruiter for platform teams",
            "I help platform teams hire people who like the unglamorous parts of the work.",
            "Remote",
        ),
        "hannah": _user(
            "hannah.kim@example.com",
            "Hannah Kim",
            "Product manager for developer tools",
            "I write the spec, then sit with the people who have to use it.",
            "Portland, OR",
        ),
        "samir": _user(
            "samir.rahman@example.com",
            "Samir Rahman",
            "UX researcher studying how teams hand off work",
            "I interview the people who inherit a project after the kickoff is over.",
            "Boston, MA",
        ),
    }
    db.add_all(people.values())
    db.flush()

    sections = {
        "maya": {
            "experiences": [
                ("Product designer", "Harbor Studio", date(2019, 4, 1), None, "Design systems and the product around them."),
                ("Designer", "Northwind Press", date(2016, 6, 1), date(2019, 3, 1), "Books, covers, and a very patient CMS."),
            ],
            "educations": [("Rhode Island School of Design", "BFA", "Graphic design", 2012, 2016)],
            "skills": ["Product design", "Prototyping", "Design systems"],
        },
        "luis": {
            "experiences": [
                ("Backend engineer", "Lumen Freight", date(2020, 2, 1), None, "APIs for tracking, billing, and the occasional webhook."),
            ],
            "educations": [("University of Texas", "BS", "Computer science", 2014, 2018)],
            "skills": ["Python", "PostgreSQL", "API design"],
        },
        "priya": {
            "experiences": [
                ("Engineering manager", "Fieldnote", date(2021, 1, 1), None, "A platforms group that keeps the product teams moving."),
            ],
            "educations": [("University of Illinois", "MS", "Computer science", 2012, 2014)],
            "skills": ["Coaching", "Technical strategy", "Hiring"],
        },
        "jonah": {
            "experiences": [
                ("Data scientist", "Kindling Analytics", date(2018, 8, 1), None, "Forecasts, dashboards, and the footnotes under both."),
            ],
            "educations": [("University of Colorado", "BA", "Mathematics", 2011, 2015)],
            "skills": ["Statistics", "Visualization", "SQL"],
        },
        "andre": {
            "experiences": [
                ("Staff engineer", "Relay North", date(2017, 5, 1), None, "Distributed queues and the on-call notes that go with them."),
            ],
            "educations": [("Georgia Tech", "BS", "Computer engineering", 2009, 2013)],
            "skills": ["Distributed systems", "Go", "Observability"],
        },
        "elena": {
            "experiences": [
                ("Technical recruiter", "Cedar Search", date(2019, 9, 1), None, "Roles on platform, infrastructure, and developer-tools teams."),
            ],
            "educations": [("University of Washington", "BA", "Communications", 2011, 2015)],
            "skills": ["Sourcing", "Interview design", "Hiring plans"],
        },
        "hannah": {
            "experiences": [
                ("Product manager", "Kitbridge", date(2020, 3, 1), None, "Developer tools for people who ship internal software."),
            ],
            "educations": [("Reed College", "BA", "Economics", 2010, 2014)],
            "skills": ["Roadmapping", "Discovery", "Developer tools"],
        },
        "samir": {
            "experiences": [
                ("UX researcher", "Lowell Studio", date(2018, 1, 1), None, "Studies of handoff, review, and the quiet work between them."),
            ],
            "educations": [("Boston University", "MA", "Applied social research", 2014, 2016)],
            "skills": ["Interviews", "Field studies", "Research synthesis"],
        },
    }
    for key, section in sections.items():
        user = people[key]
        for position, (title, company, start, end, description) in enumerate(section["experiences"]):
            db.add(
                Experience(
                    user_id=user.id,
                    title=title,
                    company=company,
                    start_date=start,
                    end_date=end,
                    description=description,
                    position=position,
                )
            )
        for position, (school, degree, field, start_year, end_year) in enumerate(section["educations"]):
            db.add(
                Education(
                    user_id=user.id,
                    school=school,
                    degree=degree,
                    field_of_study=field,
                    start_year=start_year,
                    end_year=end_year,
                    position=position,
                )
            )
        for name in section["skills"]:
            db.add(Skill(user_id=user.id, name=name))

    def connect(requester: str, addressee: str, status: str) -> None:
        db.add(
            Connection(
                requester_id=people[requester].id,
                addressee_id=people[addressee].id,
                status=status,
            )
        )

    connect("maya", "luis", ConnectionStatus.accepted.value)
    connect("priya", "maya", ConnectionStatus.accepted.value)
    connect("maya", "jonah", ConnectionStatus.accepted.value)
    connect("andre", "maya", ConnectionStatus.pending.value)
    connect("maya", "elena", ConnectionStatus.pending.value)

    now = datetime.now(timezone.utc)
    posts = [
        ("priya", "The best roadmap reviews start with what we are willing to drop.", 1),
        ("maya", "Shipped a quieter settings page this week. Fewer toggles, same control.", 5),
        ("luis", "A unique index on an unordered pair saved us from duplicate invites.", 26),
        ("jonah", "If the axis starts at zero, say so. If it does not, say that too.", 50),
        ("andre", "On-call notes are part of the product.", 8),
        ("hannah", "A spec is finished when someone else can disagree with it.", 12),
    ]
    for key, body, hours_ago in posts:
        db.add(
            Post(
                author_id=people[key].id,
                body=body,
                created_at=now - timedelta(hours=hours_ago),
            )
        )
