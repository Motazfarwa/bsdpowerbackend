"""Copie chaque demande BsdEpower dans les leads du back-office commun (tableau de bord VoltCare).

Le back-office lit la table partagée `leads` (site = 'bsdepower') : la demande y apparaît avec
son historique. En cas d'erreur (droits, table absente…), la demande reste enregistrée ici et
l'erreur est seulement notée dans les logs.
"""
import json
import logging

from sqlalchemy import text

from .database import SessionLocal

log = logging.getLogger("bsdepower")
SITE = "bsdepower"


def push_lead(*, name: str, email: str, phone: str, city: str, vehicle: str, source: str,
              title: str, detail: str, ref_type: str, ref_id: int, value: float = 0) -> None:
    email = (email or "").strip().lower()
    digits = "".join(c for c in (phone or "") if c.isdigit())[-8:]
    try:
        with SessionLocal() as db:
            lead_id = db.execute(
                text(
                    "SELECT id FROM leads WHERE site = :site AND ("
                    " (:email <> '' AND lower(email) = :email) OR"
                    " (:digits <> '' AND replace(replace(phone, ' ', ''), '.', '') LIKE :like))"
                    " ORDER BY id LIMIT 1"
                ),
                {"site": SITE, "email": email, "digits": digits, "like": f"%{digits}"},
            ).scalar()
            if lead_id is None:
                lead_id = db.execute(
                    text(
                        "INSERT INTO leads (name, email, phone, city, vehicle, source, status, value_estimate, tags, notes,"
                        " created_at, updated_at, site)"
                        " VALUES (:name, :email, :phone, :city, :vehicle, :source, 'nouveau', :value, CAST(:tags AS json), '',"
                        " now(), now(), :site) RETURNING id"
                    ),
                    {"name": name or phone or email or "Client", "email": email, "phone": phone or "", "city": city or "",
                     "vehicle": vehicle or "", "source": source, "value": value or 0, "tags": json.dumps([]), "site": SITE},
                ).scalar()
                kind, event_title = "created", f"Lead créé (site BsdEpower) · {title}"
            else:
                db.execute(text("UPDATE leads SET updated_at = now() WHERE id = :id"), {"id": lead_id})
                kind, event_title = "email_in", title
            db.execute(
                text(
                    "INSERT INTO lead_events (lead_id, kind, title, detail, ref_type, ref_id, created_at)"
                    " VALUES (:lead_id, :kind, :title, :detail, :ref_type, :ref_id, now())"
                ),
                {"lead_id": lead_id, "kind": kind, "title": event_title[:255], "detail": detail or "",
                 "ref_type": ref_type, "ref_id": ref_id},
            )
            db.commit()
    except Exception:  # noqa: BLE001
        log.exception("Demande %s #%s non copiée dans le back-office commun.", ref_type, ref_id)


def quote_to_lead(row_id: int, data: dict) -> None:
    vehicle = " ".join(str(x) for x in (data.get("marque"), data.get("modele_autre") or data.get("modele"), data.get("annee")) if x)
    lines = [f"Besoin : {data.get('besoin')}", f"Pose : {'oui' if data.get('pose') else 'non'}"]
    for key, label in (("vin", "VIN"), ("reference", "Référence"), ("km", "Kilométrage"), ("cp", "Code postal"), ("message", "Message")):
        if data.get(key):
            lines.append(f"{label} : {data[key]}")
    if data.get("symptomes"):
        lines.append("Symptômes : " + ", ".join(map(str, data["symptomes"])))
    push_lead(name=data.get("nom", ""), email=data.get("email", ""), phone=data.get("tel", ""), city=data.get("cp") or "",
              vehicle=vehicle, source="contact", title=f"Demande de devis DEV-{row_id:05d}", detail="\n".join(lines),
              ref_type="quote", ref_id=row_id)


def contact_to_lead(row_id: int, data: dict) -> None:
    push_lead(name=data.get("nom", ""), email=data.get("email", ""), phone=data.get("tel") or "", city=data.get("cp") or "", vehicle="",
              source="contact", title=f"Message de contact : {data.get('objet', '')}", detail=data.get("message", ""),
              ref_type="contact", ref_id=row_id)
