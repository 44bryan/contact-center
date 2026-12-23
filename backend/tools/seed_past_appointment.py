"""Create one booked synthetic appointment that started an hour ago, for the attendance browser test. TEST databases only.

Prints the appointment reference. Refuses to run unless the database URL contains 'test' or APP_ENV is not production.
"""
import os
import sys
import uuid
from datetime import timedelta

from app.core.config import get_settings
from app.db.models import Appointment, AppointmentSlot, Contact, Department
from app.db.session import SessionLocal
from app.services.common import local_now

if get_settings().app_mode == "production":
    sys.exit("refusing to run in production mode")
tag = uuid.uuid4().hex[:8]
with SessionLocal() as db:
    dep = db.query(Department).first()
    contact = Contact(phone=f"+2376{int(tag, 16) % 10**8:08d}", display_name=f"Attendance {tag}", is_synthetic=True)
    db.add(contact)
    slot = AppointmentSlot(department_id=dep.id, specialist=f"Dr {tag}", start_at=local_now() - timedelta(hours=1), capacity=1)
    db.add(slot)
    db.flush()
    appt = Appointment(ref=f"APT-{tag.upper()}", slot_id=slot.id, contact_id=contact.id, patient_name=contact.display_name, status="booked",
                       idempotency_key=f"seed-{tag}", source="agent", is_synthetic=True)
    db.add(appt)
    db.commit()
    print(appt.ref)
