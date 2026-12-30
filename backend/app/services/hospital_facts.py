"""The hospital's own details, as given by MICEI, applied once at start-up: opening hours, the three consultation prices and how booking works are
published; the surgery preparation guide is a DRAFT that a clinician must approve. The example (sample) opening-hours text and the
illustrative example prices that came with the demonstration data are retired so they cannot contradict the real ones."""
from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.db.models import Document, HospitalService, ServicePrice
from app.services.common import get_setting, local_now, set_setting
from app.services.hospital import checksum, index_document

log = logging.getLogger("micei.facts")
FLAG = "hospital_facts_v1"
PRICES = (("Standard", 5000), ("Fast Track/Express", 20000), ("VIP", 50000))

HOURS = [
    ("Opening hours", "Opening hours", "en", "published",
     "The hospital is open Monday to Friday from 7:30 to 15:30, and on Saturday from 7:30 to 12:00. Patients should arrive early enough to be registered and seen before closing. For anything urgent outside these hours, contact the hospital or go to the nearest emergency service."),
    ("Horaires d'ouverture", "Opening hours", "fr", "published",
     "L'hôpital est ouvert du lundi au vendredi de 7h30 à 15h30, et le samedi de 7h30 à 12h00. Les patients doivent arriver assez tôt pour être enregistrés et reçus avant la fermeture. Pour toute urgence en dehors de ces horaires, contactez l'hôpital ou rendez-vous au service d'urgence le plus proche."),
]

DOCS = [
    *HOURS,
    ("How to book an appointment", "Appointment procedures", "en", "published",
     "You can book in four ways. 1) On WhatsApp: write to us, tell us the department and the day you prefer, and the assistant shows the available times and books for you. 2) By phone: +237 679 993 789. "
     "3) By email: info@micei.org. 4) In person at the hospital reception, in Obak village on the road to Okola.\n"
     "After booking you receive a reference number and a reminder before your visit. To change or cancel, write to us on WhatsApp with your reference number. "
     "Consultations are offered as Standard, Fast Track and VIP. Ask the assistant for the current prices. Please bring an identity document and any previous medical reports or glasses."),
    ("Comment prendre rendez-vous", "Appointment procedures", "fr", "published",
     "Vous pouvez prendre rendez-vous de quatre façons. 1) Sur WhatsApp : écrivez-nous, indiquez le service et le jour souhaité, et l'assistant vous montre les horaires disponibles et réserve pour vous. 2) Par téléphone : +237 679 993 789. "
     "3) Par e-mail : info@micei.org. 4) Sur place, à l'accueil de l'hôpital, au village d'Obak sur la route d'Okola.\n"
     "Après la réservation, vous recevez un numéro de référence et un rappel avant votre visite. Pour modifier ou annuler, écrivez-nous sur WhatsApp avec votre numéro de référence. "
     "Les consultations existent en Standard, Fast Track et VIP. Demandez à l'assistant les tarifs en vigueur. Merci d'apporter une pièce d'identité, vos rapports médicaux et vos lunettes actuelles."),
    ("Preparing for eye surgery", "Approved patient preparation instructions", "en", "draft",
     "These are general guidelines. Always follow the instructions given to you by your surgeon and anaesthetist; they come first.\n"
     "Before the day: bring your identity document, your registration card, previous medical reports and the glasses you use now. Tell the team about your medicines, allergies, diabetes, high blood pressure, blood thinners and any pregnancy. Do not stop regular medicines unless the team tells you to. Arrange for an adult to come with you and take you home.\n"
     "Eating and drinking: if you will have general anaesthesia or sedation, the usual international guidance is no solid food for 6 hours and no clear liquids for 2 hours before surgery. For surgery under local anaesthesia (drops or an injection around the eye) the team will tell you whether you may eat a light meal. Ask the team if you are not sure.\n"
     "On the day: wear comfortable clothes, no make-up, no jewellery and no contact lenses. Arrive at the time you were given.\n"
     "After surgery: protect the eye with the shield you are given, do not rub or press it, use your eye drops exactly as prescribed and come to your check-up visits. Contact the hospital right away if you have strong pain, sudden loss of vision, increasing redness or discharge.\n"
     "For costs and medical questions, our team will answer you directly."),
    ("Préparer une chirurgie des yeux", "Approved patient preparation instructions", "fr", "draft",
     "Ce sont des consignes générales. Suivez toujours les instructions de votre chirurgien et de votre anesthésiste ; elles passent avant tout.\n"
     "Avant le jour J : apportez votre pièce d'identité, votre carte d'enregistrement, vos rapports médicaux et les lunettes que vous utilisez. Informez l'équipe de vos médicaments, allergies, diabète, hypertension, anticoagulants et d'une éventuelle grossesse. N'arrêtez pas vos médicaments habituels sauf indication de l'équipe. Prévoyez un adulte pour vous accompagner et vous ramener.\n"
     "Boire et manger : en cas d'anesthésie générale ou de sédation, la règle internationale habituelle est de ne pas manger d'aliments solides pendant 6 heures et de ne pas boire de liquides clairs pendant 2 heures avant l'opération. Pour une chirurgie sous anesthésie locale (gouttes ou injection autour de l'œil), l'équipe vous dira si vous pouvez prendre un repas léger. Demandez à l'équipe en cas de doute.\n"
     "Le jour même : portez des vêtements confortables, sans maquillage, sans bijoux et sans lentilles de contact. Arrivez à l'heure indiquée.\n"
     "Après l'opération : protégez l'œil avec la coque remise, ne le frottez pas et ne appuyez pas dessus, utilisez vos collyres exactement comme prescrit et venez aux visites de contrôle. Contactez l'hôpital immédiatement en cas de forte douleur, de perte brutale de la vue, de rougeur qui augmente ou d'écoulement.\n"
     "Pour les coûts et les questions médicales, notre équipe vous répondra directement."),
]


LOCATION = [
    ("Where the hospital is and how to get there", "Hospital locations and directions", "en",
     "The Magrabi ICO Cameroon Eye Institute (MICEI) is in Obak village, on the road to Okola, Centre region, Cameroon. Directions on Google Maps: https://maps.app.goo.gl/FXWueG5VpsciZtXA8 . "
     "You can call the hospital on +237 679 993 789 or write to info@micei.org if you are lost on the way."),
    ("Où se trouve l'hôpital et comment s'y rendre", "Hospital locations and directions", "fr",
     "L'Institut ophtalmologique Magrabi ICO Cameroun (MICEI) se trouve au village d'Obak, sur la route d'Okola, région du Centre, Cameroun. Itinéraire sur Google Maps : https://maps.app.goo.gl/FXWueG5VpsciZtXA8 . "
     "Vous pouvez appeler l'hôpital au +237 679 993 789 ou écrire à info@micei.org si vous vous perdez en chemin."),
]


def add_location(db: Session) -> None:
    """The address and map link, so "where is the hospital" and "I need directions" are answered from an approved document."""
    if get_setting(db, "hospital_location_v3"):
        return
    for title, category, lang, content in LOCATION:
        digest = checksum(content)
        if db.scalar(select(Document.id).where(Document.checksum == digest, Document.status != "archived")):
            continue
        doc = Document(title=title, category=category, language=lang, access_level="public", content=content, checksum=digest, status="published", source_filename="hospital details")
        db.add(doc)
        db.flush()
        index_document(db, doc)
    set_setting(db, "hospital_location_v3", {"at": utcnow().isoformat()})
    db.commit()


def update_hours(db: Session) -> None:
    """The days were added later: replace the hours text published by an earlier start-up."""
    if get_setting(db, "hospital_hours_v2"):
        return
    for title, category, lang, status, content in HOURS:
        digest = checksum(content)
        if db.scalar(select(Document.id).where(Document.checksum == digest, Document.status != "archived")):
            continue
        for old in db.scalars(select(Document).where(Document.source_filename == "hospital details", Document.category == "Opening hours", Document.language == lang, Document.status != "archived")):
            old.status = "archived"
        doc = Document(title=title, category=category, language=lang, access_level="public", content=content, checksum=digest, status=status, source_filename="hospital details")
        db.add(doc)
        db.flush()
        index_document(db, doc)
    set_setting(db, "hospital_hours_v2", {"at": utcnow().isoformat()})
    db.commit()


def apply(db: Session) -> dict:
    if get_setting(db, FLAG):
        update_hours(db)
        add_location(db)
        return {"applied": False}
    made = retired = 0
    for sample in db.scalars(select(Document).where(Document.is_sample.is_(True), Document.category == "Opening hours", Document.status != "archived")):
        sample.status = "archived"  # the example hours said 7:30 to 16:00
    for title, category, lang, status, content in DOCS:
        digest = checksum(content)
        if db.scalar(select(Document.id).where(Document.checksum == digest)):
            continue
        doc = Document(title=title, category=category, language=lang, access_level="public", content=content, checksum=digest, status=status, source_filename="hospital details")
        db.add(doc)
        db.flush()
        index_document(db, doc)
        made += 1
    svc = db.scalar(select(HospitalService).where(HospitalService.name_en == "General eye consultation"))
    if svc is not None:
        for p in db.scalars(select(ServicePrice).where(ServicePrice.is_illustrative.is_(True), ServicePrice.status == "approved")):
            p.status = "retired"  # example amounts that were never the hospital's
            retired += 1
        for category, amount in PRICES:
            db.add(ServicePrice(service_id=svc.id, category=category, amount_xaf=amount, price_type="fixed", status="approved", effective_from=local_now().date(), is_illustrative=False))
    add_location(db)
    set_setting(db, "hospital_hours_v2", {"at": utcnow().isoformat()})
    set_setting(db, FLAG, {"at": utcnow().isoformat(), "documents": made, "retired_example_prices": retired})
    db.commit()
    log.info("Hospital details applied: %s documents, %s example prices retired", made, retired)
    return {"applied": True, "documents": made, "retired": retired}
