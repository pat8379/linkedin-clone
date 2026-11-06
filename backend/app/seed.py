import secrets
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.models import (
    Comment,
    Connection,
    ConnectionStatus,
    Education,
    Experience,
    Post,
    PostLike,
    Skill,
    User,
)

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
    db.flush()
    add_more_sample(db)


def add_more_sample(db: Session) -> None:
    """Add another cohort of people, posts, likes, and comments.

    Safe to run more than once. Existing emails, connection pairs, post
    bodies, likes, and comment bodies are left as they are.
    """
    db.flush()
    people = {user.email: user for user in db.scalars(select(User)).all()}

    for spec in _EXTRA_PEOPLE:
        if spec["email"] in people:
            continue
        user = _user(
            spec["email"],
            spec["full_name"],
            spec["headline"],
            spec["about"],
            spec["location"],
        )
        db.add(user)
        db.flush()
        for position, (title, company, start, end, description) in enumerate(spec["experiences"]):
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
        for position, (school, degree, field, start_year, end_year) in enumerate(spec["educations"]):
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
        for name in spec["skills"]:
            db.add(Skill(user_id=user.id, name=name))
        people[spec["email"]] = user
    db.flush()

    for requester_email, addressee_email in _EXTRA_CONNECTIONS:
        requester = people.get(requester_email)
        addressee = people.get(addressee_email)
        if requester is None or addressee is None or requester.id == addressee.id:
            continue
        if _pair_exists(db, requester.id, addressee.id):
            continue
        db.add(
            Connection(
                requester_id=requester.id,
                addressee_id=addressee.id,
                status=ConnectionStatus.accepted.value,
            )
        )
    db.flush()

    now = datetime.now(timezone.utc)
    for author_email, body, hours_ago in _EXTRA_POSTS:
        author = people.get(author_email)
        if author is None or _post_by_body(db, body) is not None:
            continue
        db.add(
            Post(
                author_id=author.id,
                body=body,
                created_at=now - timedelta(hours=hours_ago),
            )
        )
    db.flush()

    for liker_email, body, minutes_after in _EXTRA_LIKES:
        liker = people.get(liker_email)
        post = _post_by_body(db, body)
        if liker is None or post is None:
            continue
        if db.get(PostLike, (liker.id, post.id)) is not None:
            continue
        db.add(
            PostLike(
                user_id=liker.id,
                post_id=post.id,
                created_at=post.created_at + timedelta(minutes=minutes_after),
            )
        )

    for author_email, post_body, comment_body, minutes_after in _EXTRA_COMMENTS:
        author = people.get(author_email)
        post = _post_by_body(db, post_body)
        if author is None or post is None:
            continue
        existing = db.scalar(
            select(Comment.id).where(
                Comment.post_id == post.id,
                Comment.author_id == author.id,
                Comment.body == comment_body,
            )
        )
        if existing is not None:
            continue
        db.add(
            Comment(
                post_id=post.id,
                author_id=author.id,
                body=comment_body,
                created_at=post.created_at + timedelta(minutes=minutes_after),
            )
        )
    db.flush()


def _pair_exists(db: Session, left, right) -> bool:
    found = db.scalar(
        select(Connection.id).where(
            or_(
                and_(Connection.requester_id == left, Connection.addressee_id == right),
                and_(Connection.requester_id == right, Connection.addressee_id == left),
            )
        )
    )
    return found is not None


def _post_by_body(db: Session, body: str) -> Post | None:
    return db.scalar(select(Post).where(Post.body == body))


_EXTRA_PEOPLE = [
    {
        "email": "nora.ellis@example.com",
        "full_name": "Nora Ellis",
        "headline": "Technical writer for internal tools",
        "about": "I write the docs people open when the happy path is over.",
        "location": "Oakland, CA",
        "experiences": [
            (
                "Technical writer",
                "Northline",
                date(2019, 4, 1),
                None,
                "Release notes, runbooks, and the pages between them.",
            ),
            (
                "Editorial assistant",
                "City Desk",
                date(2015, 6, 1),
                date(2019, 3, 1),
                "Corrections, captions, and a weekly newsletter.",
            ),
        ],
        "educations": [("University of Oregon", "BA", "English", 2011, 2015)],
        "skills": ["Technical writing", "Editing", "Information architecture"],
    },
    {
        "email": "mateo.alvarez@example.com",
        "full_name": "Mateo Alvarez",
        "headline": "Site reliability engineer",
        "about": "I keep the paging quiet and the postmortems short.",
        "location": "Phoenix, AZ",
        "experiences": [
            (
                "Site reliability engineer",
                "Relay North",
                date(2018, 7, 1),
                None,
                "Alerts, capacity, and the runbooks that outlive the incident.",
            ),
        ],
        "educations": [("Arizona State University", "BS", "Computer science", 2012, 2016)],
        "skills": ["Incident response", "Observability", "Linux"],
    },
    {
        "email": "camille.brooks@example.com",
        "full_name": "Camille Brooks",
        "headline": "Customer engineer for developer platforms",
        "about": "I sit with the team that is stuck, then write down what actually unblocked them.",
        "location": "New York, NY",
        "experiences": [
            (
                "Customer engineer",
                "Kitbridge",
                date(2021, 2, 1),
                None,
                "Integrations, office hours, and the notes that follow.",
            ),
            (
                "Support engineer",
                "Bracket Mail",
                date(2017, 8, 1),
                date(2021, 1, 1),
                "The queue, the escalations, and a lot of reproduction steps.",
            ),
        ],
        "educations": [("New York University", "BA", "Computer science", 2013, 2017)],
        "skills": ["Integrations", "Debugging", "Customer notes"],
    },
    {
        "email": "owen.park@example.com",
        "full_name": "Owen Park",
        "headline": "Frontend engineer on design systems",
        "about": "I build the components other people stop restyling.",
        "location": "Minneapolis, MN",
        "experiences": [
            (
                "Frontend engineer",
                "Harbor Studio",
                date(2020, 5, 1),
                None,
                "Shared components and the pages that use them.",
            ),
        ],
        "educations": [("University of Minnesota", "BS", "Computer science", 2014, 2018)],
        "skills": ["TypeScript", "Design systems", "Accessibility"],
    },
    {
        "email": "fatima.ndiaye@example.com",
        "full_name": "Fatima Ndiaye",
        "headline": "Security engineer, access control",
        "about": "I review who can do what, and I prefer the role names to mean something.",
        "location": "Washington, DC",
        "experiences": [
            (
                "Security engineer",
                "Fieldnote",
                date(2019, 3, 1),
                None,
                "Access reviews, audit logs, and the exceptions we write down.",
            ),
        ],
        "educations": [("Howard University", "BS", "Information systems", 2011, 2015)],
        "skills": ["Access control", "Audit logging", "Threat modeling"],
    },
    {
        "email": "theo.lang@example.com",
        "full_name": "Theo Lang",
        "headline": "Support lead for a B2B product",
        "about": "I read the tickets that bounced and look for the missing fact.",
        "location": "Salt Lake City, UT",
        "experiences": [
            (
                "Support lead",
                "Lumen Freight",
                date(2017, 1, 1),
                None,
                "Queues, escalations, and the macros we keep deleting.",
            ),
            (
                "Support specialist",
                "Lumen Freight",
                date(2014, 6, 1),
                date(2016, 12, 1),
                "First responses and the cases that needed a person.",
            ),
        ],
        "educations": [("University of Utah", "BA", "Communications", 2009, 2013)],
        "skills": ["Support operations", "Escalations", "Writing"],
    },
]

_EXTRA_CONNECTIONS = [
    ("maya.chen@example.com", "nora.ellis@example.com"),
    ("mateo.alvarez@example.com", "maya.chen@example.com"),
    ("owen.park@example.com", "maya.chen@example.com"),
    ("maya.chen@example.com", "fatima.ndiaye@example.com"),
    ("camille.brooks@example.com", "maya.chen@example.com"),
    ("theo.lang@example.com", "maya.chen@example.com"),
    ("mateo.alvarez@example.com", "andre.okonkwo@example.com"),
    ("fatima.ndiaye@example.com", "priya.shah@example.com"),
    ("theo.lang@example.com", "luis.ortega@example.com"),
    ("camille.brooks@example.com", "hannah.kim@example.com"),
    ("nora.ellis@example.com", "owen.park@example.com"),
]

_EXTRA_POSTS = [
    (
        "nora.ellis@example.com",
        "The changelog is easier to trust when it names the person who asked for the fix.",
        2,
    ),
    (
        "mateo.alvarez@example.com",
        "We paged on the symptom, then wrote the runbook for the cause.",
        6,
    ),
    (
        "camille.brooks@example.com",
        "A good support note says what the customer tried before they wrote in.",
        9,
    ),
    (
        "owen.park@example.com",
        "Replaced three one-off buttons with the shared one. The page got quieter.",
        15,
    ),
    (
        "fatima.ndiaye@example.com",
        "Access reviews go faster when the role name matches the job, not the team that created it.",
        20,
    ),
    (
        "theo.lang@example.com",
        "The ticket that bounced three times was missing the account id, not the priority.",
        30,
    ),
    (
        "luis.ortega@example.com",
        "The webhook handler now records the attempt before it does the work. Retries got boring.",
        4,
    ),
    (
        "priya.shah@example.com",
        "We cut two roadmap items in the review and wrote down why. The list got shorter and clearer.",
        7,
    ),
    (
        "andre.okonkwo@example.com",
        "The failover worked. The alert that should have fired did not.",
        11,
    ),
    (
        "hannah.kim@example.com",
        "Sat with a customer who skipped the docs. The missing page was the one titled Overview.",
        18,
    ),
    (
        "jonah.blake@example.com",
        "Labeled the chart with the question it answers. The legend got shorter.",
        22,
    ),
]

_CHANGELOG = "The changelog is easier to trust when it names the person who asked for the fix."
_PAGING = "We paged on the symptom, then wrote the runbook for the cause."
_SUPPORT_NOTE = "A good support note says what the customer tried before they wrote in."
_BUTTONS = "Replaced three one-off buttons with the shared one. The page got quieter."
_ACCESS = "Access reviews go faster when the role name matches the job, not the team that created it."
_TICKET = "The ticket that bounced three times was missing the account id, not the priority."
_WEBHOOK = "The webhook handler now records the attempt before it does the work. Retries got boring."
_CUT_ITEMS = "We cut two roadmap items in the review and wrote down why. The list got shorter and clearer."
_FAILOVER = "The failover worked. The alert that should have fired did not."
_OVERVIEW = "Sat with a customer who skipped the docs. The missing page was the one titled Overview."
_CHART_QUESTION = "Labeled the chart with the question it answers. The legend got shorter."
_ROADMAP = "The best roadmap reviews start with what we are willing to drop."
_SETTINGS = "Shipped a quieter settings page this week. Fewer toggles, same control."
_UNIQUE_INDEX = "A unique index on an unordered pair saved us from duplicate invites."
_AXIS = "If the axis starts at zero, say so. If it does not, say that too."
_ON_CALL = "On-call notes are part of the product."
_SPEC = "A spec is finished when someone else can disagree with it."

_EXTRA_LIKES = [
    ("maya.chen@example.com", _BUTTONS, 40),
    ("nora.ellis@example.com", _BUTTONS, 80),
    ("hannah.kim@example.com", _BUTTONS, 120),
    ("andre.okonkwo@example.com", _PAGING, 30),
    ("luis.ortega@example.com", _PAGING, 70),
    ("maya.chen@example.com", _PAGING, 100),
    ("theo.lang@example.com", _SUPPORT_NOTE, 25),
    ("hannah.kim@example.com", _SUPPORT_NOTE, 90),
    ("maya.chen@example.com", _CHANGELOG, 35),
    ("owen.park@example.com", _CHANGELOG, 60),
    ("samir.rahman@example.com", _CHANGELOG, 140),
    ("priya.shah@example.com", _ACCESS, 50),
    ("andre.okonkwo@example.com", _ACCESS, 110),
    ("camille.brooks@example.com", _TICKET, 20),
    ("luis.ortega@example.com", _TICKET, 75),
    ("mateo.alvarez@example.com", _WEBHOOK, 40),
    ("theo.lang@example.com", _WEBHOOK, 95),
    ("jonah.blake@example.com", _CUT_ITEMS, 30),
    ("fatima.ndiaye@example.com", _CUT_ITEMS, 80),
    ("mateo.alvarez@example.com", _FAILOVER, 25),
    ("priya.shah@example.com", _FAILOVER, 100),
    ("nora.ellis@example.com", _OVERVIEW, 45),
    ("camille.brooks@example.com", _OVERVIEW, 85),
    ("priya.shah@example.com", _CHART_QUESTION, 55),
    ("samir.rahman@example.com", _CHART_QUESTION, 130),
    ("owen.park@example.com", _SETTINGS, 60),
    ("nora.ellis@example.com", _SETTINGS, 180),
    ("hannah.kim@example.com", _ROADMAP, 40),
    ("jonah.blake@example.com", _ROADMAP, 90),
    ("andre.okonkwo@example.com", _UNIQUE_INDEX, 70),
    ("mateo.alvarez@example.com", _ON_CALL, 50),
    ("elena.vasquez@example.com", _ON_CALL, 200),
    ("samir.rahman@example.com", _AXIS, 80),
    ("camille.brooks@example.com", _SPEC, 60),
]

_EXTRA_COMMENTS = [
    (
        "owen.park@example.com",
        _CHANGELOG,
        "We started putting the request next to the fix. Fewer follow-up questions.",
        50,
    ),
    (
        "maya.chen@example.com",
        _CHANGELOG,
        "Same with settings changes. The name of the person helps.",
        120,
    ),
    (
        "andre.okonkwo@example.com",
        _PAGING,
        "The runbook for the cause is the one people can find at 2am.",
        40,
    ),
    (
        "luis.ortega@example.com",
        _PAGING,
        "We did the reverse last quarter and paged on a cause nobody could see.",
        150,
    ),
    (
        "theo.lang@example.com",
        _SUPPORT_NOTE,
        "If the note skips what they tried, the next person starts over.",
        35,
    ),
    (
        "hannah.kim@example.com",
        _SUPPORT_NOTE,
        "I have been asking for that line in the handoff template.",
        110,
    ),
    (
        "maya.chen@example.com",
        _BUTTONS,
        "The quieter page was the point. Glad the shared button held up.",
        45,
    ),
    (
        "nora.ellis@example.com",
        _BUTTONS,
        "I will update the component page so it matches what shipped.",
        160,
    ),
    (
        "priya.shah@example.com",
        _ACCESS,
        "We renamed two roles last month for this reason. The review took half the time.",
        70,
    ),
    (
        "andre.okonkwo@example.com",
        _ACCESS,
        "The old names described the team that filed the ticket.",
        200,
    ),
    (
        "camille.brooks@example.com",
        _TICKET,
        "The account id was in the signature and still got dropped. We are fixing the form.",
        40,
    ),
    (
        "luis.ortega@example.com",
        _TICKET,
        "If it is missing, the API should say so before the third bounce.",
        180,
    ),
    (
        "mateo.alvarez@example.com",
        _WEBHOOK,
        "Recording the attempt first made our retries readable.",
        30,
    ),
    (
        "theo.lang@example.com",
        _WEBHOOK,
        "Support can finally tell a retry from a new failure.",
        90,
    ),
    (
        "jonah.blake@example.com",
        _CUT_ITEMS,
        "Writing down why we dropped them kept the chart honest.",
        25,
    ),
    (
        "fatima.ndiaye@example.com",
        _CUT_ITEMS,
        "The dropped items were the ones with fuzzy access, which helped.",
        100,
    ),
    (
        "mateo.alvarez@example.com",
        _FAILOVER,
        "I will add the missing alert to the on-call notes today.",
        35,
    ),
    (
        "priya.shah@example.com",
        _FAILOVER,
        "Please put that in the review. A quiet alert is a product bug.",
        140,
    ),
    (
        "nora.ellis@example.com",
        _OVERVIEW,
        "Overview is where those pages go to disappear. I will split it.",
        55,
    ),
    (
        "camille.brooks@example.com",
        _OVERVIEW,
        "They were looking for the error they actually hit.",
        130,
    ),
    (
        "priya.shah@example.com",
        _CHART_QUESTION,
        "The question on the chart saved us a paragraph in the review.",
        40,
    ),
    (
        "samir.rahman@example.com",
        _CHART_QUESTION,
        "People were answering a different question than the one we plotted.",
        170,
    ),
    (
        "hannah.kim@example.com",
        _ROADMAP,
        "We list the drop before the add now.",
        30,
    ),
    (
        "jonah.blake@example.com",
        _ROADMAP,
        "Worth saying which metric we are willing to let move.",
        80,
    ),
    (
        "owen.park@example.com",
        _SETTINGS,
        "Fewer toggles only works if the remaining ones are obvious.",
        50,
    ),
    (
        "nora.ellis@example.com",
        _SETTINGS,
        "I cut a paragraph from the settings help to match.",
        140,
    ),
    (
        "andre.okonkwo@example.com",
        _UNIQUE_INDEX,
        "Unordered pairs are where the duplicate invites were hiding.",
        60,
    ),
    (
        "mateo.alvarez@example.com",
        _ON_CALL,
        "If it is not in the notes, the next shift invents a new fix.",
        40,
    ),
    (
        "elena.vasquez@example.com",
        _ON_CALL,
        "Candidates ask about this more than they ask about the stack.",
        160,
    ),
    (
        "camille.brooks@example.com",
        _SPEC,
        "I can disagree with it faster when the rejected options are still in the doc.",
        45,
    ),
    (
        "samir.rahman@example.com",
        _SPEC,
        "The disagreement usually shows up in the handoff, not the review.",
        120,
    ),
]
