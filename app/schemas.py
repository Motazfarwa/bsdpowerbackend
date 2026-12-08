"""Validation des demandes : mêmes règles que src/components/forms/rules.js."""

import re
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

RX_TEL = re.compile(r"^(?:(?:\+|00)33[\s.-]?|0)[1-9](?:[\s.-]?\d{2}){4}$")
RX_MAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
RX_VIN = re.compile(r"^[A-HJ-NPR-Z0-9]{17}$")
RX_CP = re.compile(r"^(?:0[1-9]|[1-8]\d|9[0-8])\d{3}$")

ONSITE = {"reparation", "remplacement", "diagnostic"}
OTHER = "autre"

Besoin = Literal["achat-neuve", "achat-reconditionnee", "reparation", "remplacement", "diagnostic", "question"]
Symptome = Literal["voyant", "conso", "thermique", "jauge", "puissance", "ventilo"]


class _Form(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    @model_validator(mode="before")
    @classmethod
    def _blank_to_none(cls, data):
        """Le formulaire envoie '' pour les champs vides : on les traite comme absents."""
        if not isinstance(data, dict):
            return data
        out = {}
        for k, v in data.items():
            if isinstance(v, str):
                v = v.strip() or None
            out[k] = v
        return out


def _check_tel(v: str | None) -> str | None:
    if v is not None and not RX_TEL.match(v):
        raise ValueError("Numéro français invalide (ex. 06 12 34 56 78).")
    return v


def _check_mail(v: str) -> str:
    if not RX_MAIL.match(v):
        raise ValueError("Adresse e-mail invalide.")
    return v


def _check_rgpd(v: bool) -> bool:
    if v is not True:
        raise ValueError("Votre accord est nécessaire pour traiter la demande.")
    return v


class QuoteIn(_Form):
    besoin: Besoin
    pose: bool = False

    marque: Annotated[str, Field(max_length=60)]
    modele: Annotated[str, Field(max_length=60)]
    modele_autre: Annotated[str | None, Field(alias="modeleAutre", max_length=200)] = None
    annee: int
    vin: str | None = None
    reference: Annotated[str | None, Field(max_length=100)] = None
    km: int | None = None
    symptomes: list[Symptome] = []

    nom: Annotated[str, Field(min_length=2, max_length=200)]
    tel: Annotated[str, Field(max_length=30)]
    email: Annotated[str, Field(max_length=254)]
    cp: str | None = None
    message: Annotated[str | None, Field(max_length=5000)] = None
    rgpd: bool

    @field_validator("annee")
    @classmethod
    def _annee(cls, v: int) -> int:
        top = date.today().year + 1
        if not 1997 <= v <= top:
            raise ValueError(f"Année entre 1997 et {top}.")
        return v

    @field_validator("vin", mode="before")
    @classmethod
    def _vin(cls, v):
        if v is None:
            return v
        v = re.sub(r"\s", "", str(v)).upper()
        if not RX_VIN.match(v):
            raise ValueError("Le VIN compte 17 caractères (sans I, O ni Q).")
        return v

    @field_validator("km", mode="before")
    @classmethod
    def _km(cls, v):
        if v is None or isinstance(v, int):
            return v
        v = re.sub(r"\s", "", str(v))
        if not re.fullmatch(r"\d{1,7}", v):
            raise ValueError("Kilométrage en chiffres uniquement.")
        return int(v)

    @field_validator("cp")
    @classmethod
    def _cp(cls, v):
        if v is not None and not RX_CP.match(v):
            raise ValueError("Code postal à 5 chiffres.")
        return v

    _tel = field_validator("tel")(_check_tel)
    _mail = field_validator("email")(_check_mail)
    _rgpd = field_validator("rgpd")(_check_rgpd)

    @model_validator(mode="after")
    def _cross(self):
        if self.modele == OTHER and not self.modele_autre:
            raise ValueError("Précisez le véhicule.")
        if self.besoin in ONSITE and not self.cp:
            raise ValueError("Code postal requis pour une intervention.")
        return self


class ContactIn(_Form):
    nom: Annotated[str, Field(min_length=2, max_length=200)]
    email: Annotated[str, Field(max_length=254)]
    tel: Annotated[str | None, Field(max_length=30)] = None
    objet: Annotated[str, Field(max_length=100)] = "Question technique"
    message: Annotated[str, Field(min_length=10, max_length=5000)]
    rgpd: bool

    _tel = field_validator("tel")(_check_tel)
    _mail = field_validator("email")(_check_mail)
    _rgpd = field_validator("rgpd")(_check_rgpd)


class Created(BaseModel):
    sent: bool = True
    id: int


class QuoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    status: str
    besoin: str
    pose: bool
    marque: str
    modele: str
    modele_autre: str | None
    annee: int
    vin: str | None
    reference: str | None
    km: int | None
    symptomes: list[str]
    nom: str
    tel: str
    email: str
    cp: str | None
    message: str | None


class ContactOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    status: str
    nom: str
    email: str
    tel: str | None
    objet: str
    message: str
