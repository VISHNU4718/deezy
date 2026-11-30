"""FastAPI router for the job-hunt copilot."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from deezy.copilot.auth import (
    auth_configured,
    clear_session_cookie,
    get_current_user,
    hash_password,
    issue_token,
    normalize_email,
    set_session_cookie,
    valid_email,
    verify_password,
)
from deezy.copilot.db import get_session, schema_ready
from deezy.copilot.extract import extract_requirements
from deezy.copilot.models import Application, FitAssessment, JobRequirement, ProfileFact, User, utcnow
from deezy.copilot.schemas import (
    AnalyzeOut,
    AnalyzeRequest,
    ApplicationCreate,
    ApplicationOut,
    ApplicationUpdate,
    FactCreate,
    FactOut,
    FactUpdate,
    LoginRequest,
    RegisterRequest,
    UserOut,
)
from deezy.copilot.scoring import score_fit
from deezy.copilot.seed import seed_resume_facts

router = APIRouter(prefix="/api/copilot", tags=["copilot"])


def _require_ready() -> None:
    if not auth_configured() or not schema_ready():
        raise HTTPException(
            503,
            "The job-hunt copilot is not configured. Set DATABASE_URL and DEEZY_AUTH_SECRET.",
        )


def _application_query(session: Session, user_id: str):
    return (
        select(Application)
        .where(Application.user_id == user_id)
        .execution_options(populate_existing=True)
        .options(
            selectinload(Application.requirements),
            selectinload(Application.assessments).selectinload(FitAssessment.requirement),
        )
    )


def _get_owned_application(session: Session, user: User, application_id: str) -> Application:
    application = session.scalar(_application_query(session, user.id).where(Application.id == application_id))
    if application is None:
        raise HTTPException(404, "Application not found.")
    return application


def _serialize_application(application: Application) -> ApplicationOut:
    return ApplicationOut.model_validate(application)


@router.post("/auth/register", response_model=UserOut)
def register(payload: RegisterRequest, response: Response, session: Session = Depends(get_session)):
    _require_ready()
    email = normalize_email(payload.email)
    if not valid_email(email):
        raise HTTPException(422, "Enter a valid email address.")
    if session.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with that email already exists.")
    user = User(email=email, password_hash=hash_password(payload.password), name=payload.name.strip())
    session.add(user)
    session.flush()
    seed_resume_facts(session, user)
    session.flush()
    set_session_cookie(response, issue_token(user.id, user.email))
    return user


@router.post("/auth/login", response_model=UserOut)
def login(payload: LoginRequest, response: Response, session: Session = Depends(get_session)):
    _require_ready()
    email = normalize_email(payload.email)
    user = session.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password.")
    set_session_cookie(response, issue_token(user.id, user.email))
    return user


@router.post("/auth/logout")
def logout(response: Response):
    clear_session_cookie(response)
    return {"ok": True}


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.get("/profile/facts", response_model=list[FactOut])
def list_facts(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    facts = session.scalars(
        select(ProfileFact).where(ProfileFact.user_id == user.id).order_by(ProfileFact.category, ProfileFact.title)
    ).all()
    return facts


@router.post("/profile/facts", response_model=FactOut, status_code=201)
def create_fact(payload: FactCreate, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    fact = ProfileFact(
        user_id=user.id,
        category=payload.category,
        title=payload.title.strip(),
        content=payload.content.strip(),
        source=payload.source.strip() or "user",
    )
    session.add(fact)
    session.flush()
    return fact


@router.post("/profile/seed")
def seed_profile(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    inserted, skipped = seed_resume_facts(session, user)
    session.flush()
    return {"inserted": inserted, "already_present": skipped, "total": inserted + skipped}


@router.patch("/profile/facts/{fact_id}", response_model=FactOut)
def update_fact(
    fact_id: str,
    payload: FactUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    fact = session.scalar(select(ProfileFact).where(ProfileFact.id == fact_id, ProfileFact.user_id == user.id))
    if fact is None:
        raise HTTPException(404, "Profile fact not found.")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(fact, key, value)
    fact.updated_at = utcnow()
    session.flush()
    return fact


@router.delete("/profile/facts/{fact_id}")
def delete_fact(fact_id: str, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    fact = session.scalar(select(ProfileFact).where(ProfileFact.id == fact_id, ProfileFact.user_id == user.id))
    if fact is None:
        raise HTTPException(404, "Profile fact not found.")
    session.delete(fact)
    return {"ok": True}


@router.get("/applications", response_model=list[ApplicationOut])
def list_applications(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    rows = session.scalars(_application_query(session, user.id).order_by(Application.updated_at.desc())).unique().all()
    return rows


@router.post("/applications", response_model=ApplicationOut, status_code=201)
def create_application(
    payload: ApplicationCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    application = Application(
        user_id=user.id,
        company=payload.company.strip(),
        role=payload.role.strip(),
        status=payload.status,
        deadline=payload.deadline,
        location=payload.location.strip(),
        url=payload.url.strip(),
        jd=payload.jd.strip(),
    )
    session.add(application)
    session.flush()
    return _get_owned_application(session, user, application.id)


@router.get("/applications/{application_id}", response_model=ApplicationOut)
def get_application(
    application_id: str, user: User = Depends(get_current_user), session: Session = Depends(get_session)
):
    return _get_owned_application(session, user, application_id)


@router.patch("/applications/{application_id}", response_model=ApplicationOut)
def update_application(
    application_id: str,
    payload: ApplicationUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    application = _get_owned_application(session, user, application_id)
    data = payload.model_dump(exclude_unset=True)
    clear_deadline = data.pop("clear_deadline", False)
    for key, value in data.items():
        if isinstance(value, str) and key != "status":
            value = value.strip()
        setattr(application, key, value)
    if clear_deadline:
        application.deadline = None
    application.updated_at = utcnow()
    session.flush()
    return _get_owned_application(session, user, application.id)


@router.delete("/applications/{application_id}")
def delete_application(
    application_id: str, user: User = Depends(get_current_user), session: Session = Depends(get_session)
):
    application = _get_owned_application(session, user, application_id)
    session.delete(application)
    return {"ok": True}


@router.post("/applications/{application_id}/analyze", response_model=AnalyzeOut)
def analyze_application(
    application_id: str,
    payload: AnalyzeRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    application = _get_owned_application(session, user, application_id)
    if payload.jd is not None:
        application.jd = payload.jd.strip()
    if not application.jd:
        raise HTTPException(422, "Paste a job description before scoring fit.")
    facts = session.scalars(select(ProfileFact).where(ProfileFact.user_id == user.id)).all()
    fact_texts = [f"{fact.title}. {fact.content}" if fact.title not in fact.content else fact.content for fact in facts]
    if not fact_texts:
        raise HTTPException(422, "Add profile facts before scoring fit. You can load the built-in resume facts.")
    extraction = extract_requirements(application.jd)
    if not extraction.requirements:
        raise HTTPException(422, "No requirements could be extracted from that job description.")

    for row in list(application.assessments):
        session.delete(row)
    for row in list(application.requirements):
        session.delete(row)
    session.flush()

    result = score_fit(extraction.requirements, fact_texts, application.jd)
    for item in result.assessments:
        requirement = JobRequirement(application_id=application.id, text=item.text, kind=item.kind)
        session.add(requirement)
        session.flush()
        session.add(
            FitAssessment(
                application_id=application.id,
                requirement_id=requirement.id,
                status=item.status,
                evidence_quote=item.evidence_quote,
                notes=item.notes,
            )
        )

    application.fit_score = result.score
    application.fit_label = result.label
    application.analysis_mode = extraction.mode
    application.updated_at = utcnow()
    session.flush()
    application = _get_owned_application(session, user, application.id)
    return AnalyzeOut(
        application=_serialize_application(application),
        analysis_mode=extraction.mode,
        model=extraction.model,
        warning=extraction.warning,
        score=result.score,
        label=result.label,
        coverage=result.coverage,
        similarity=result.similarity,
        experience=result.experience,
    )
