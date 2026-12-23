from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class QuoteRequest(Base):
    """Demande de devis (assistant en 4 étapes)."""

    __tablename__ = "quote_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    status: Mapped[str] = mapped_column(String(20), server_default="new")

    besoin: Mapped[str] = mapped_column(String(40))
    pose: Mapped[bool] = mapped_column(Boolean, server_default="false")

    marque: Mapped[str] = mapped_column(String(60))
    modele: Mapped[str] = mapped_column(String(60))
    modele_autre: Mapped[str | None] = mapped_column(String(200))
    annee: Mapped[int] = mapped_column(Integer)
    vin: Mapped[str | None] = mapped_column(String(32))
    reference: Mapped[str | None] = mapped_column(String(100))
    km: Mapped[int | None] = mapped_column(Integer)
    symptomes: Mapped[list[str]] = mapped_column(ARRAY(String(40)), server_default="{}")

    nom: Mapped[str] = mapped_column(String(200))
    tel: Mapped[str] = mapped_column(String(30))
    email: Mapped[str] = mapped_column(String(254))
    cp: Mapped[str | None] = mapped_column(String(5))
    message: Mapped[str | None] = mapped_column(Text)


class ContactMessage(Base):
    """Message du formulaire de contact."""

    __tablename__ = "contact_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    status: Mapped[str] = mapped_column(String(20), server_default="new")

    nom: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(254))
    tel: Mapped[str | None] = mapped_column(String(30))
    cp: Mapped[str | None] = mapped_column(String(10))
    objet: Mapped[str] = mapped_column(String(100))
    message: Mapped[str] = mapped_column(Text)
