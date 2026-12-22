import secrets
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import ContactMessage, QuoteRequest
from ..crm_bridge import contact_to_lead, quote_to_lead
from ..notify import send_lead_email
from ..schemas import ContactIn, ContactOut, Created, QuoteIn, QuoteOut

router = APIRouter(prefix="/api/leads", tags=["leads"])

Db = Annotated[Session, Depends(get_db)]


def require_admin(x_api_key: Annotated[str | None, Header()] = None) -> None:
    """Les demandes contiennent des données personnelles : lecture réservée à la clé d'administration."""
    if not settings.admin_api_key:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "ADMIN_API_KEY non configurée.")
    if not x_api_key or not secrets.compare_digest(x_api_key.encode(), settings.admin_api_key.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Clé d'API invalide.")


@router.post("/quote", response_model=Created, status_code=status.HTTP_201_CREATED)
def create_quote(body: QuoteIn, db: Db, background_tasks: BackgroundTasks):
    row = QuoteRequest(**body.model_dump(exclude={"rgpd"}))
    db.add(row)
    db.commit()
    background_tasks.add_task(send_lead_email, f"Nouvelle demande de devis DEV-{row.id:05d} – {body.nom}", body.model_dump())
    background_tasks.add_task(quote_to_lead, row.id, body.model_dump(mode="json"))
    return Created(id=row.id)


@router.post("/contact", response_model=Created, status_code=status.HTTP_201_CREATED)
def create_contact(body: ContactIn, db: Db, background_tasks: BackgroundTasks):
    row = ContactMessage(**body.model_dump(exclude={"rgpd"}))
    db.add(row)
    db.commit()
    background_tasks.add_task(send_lead_email, f"Nouveau message de contact – {body.nom}", body.model_dump())
    background_tasks.add_task(contact_to_lead, row.id, body.model_dump(mode="json"))
    return Created(id=row.id)


Limit = Annotated[int, Query(ge=1, le=200)]
Offset = Annotated[int, Query(ge=0)]


@router.get("/quotes", response_model=list[QuoteOut], dependencies=[Depends(require_admin)])
def list_quotes(db: Db, limit: Limit = 50, offset: Offset = 0):
    q = select(QuoteRequest).order_by(QuoteRequest.created_at.desc(), QuoteRequest.id.desc())
    return db.scalars(q.limit(limit).offset(offset)).all()


@router.get("/contacts", response_model=list[ContactOut], dependencies=[Depends(require_admin)])
def list_contacts(db: Db, limit: Limit = 50, offset: Offset = 0):
    q = select(ContactMessage).order_by(ContactMessage.created_at.desc(), ContactMessage.id.desc())
    return db.scalars(q.limit(limit).offset(offset)).all()
