"""Reserve a single outbound request in a dedicated transaction before provider I/O."""
import hashlib
import json

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.db.models import Message, OutgoingSendClaim


def reserve(db, conversation_id, kind, request_id, content):
    # Call before staging other writes. A crash leaves a claim for reconciliation.
    key = hashlib.sha256(json.dumps([conversation_id, kind, request_id]).encode()).hexdigest()
    payload = hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()
    claim = OutgoingSendClaim(key=key, payload=payload)
    db.add(claim)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        previous = db.get(OutgoingSendClaim, key)
        if not previous:
            raise
        if previous.payload != payload:
            raise HTTPException(409, "Key already used for different content")
        existing = db.get(Message, previous.message_id) if previous.message_id else None
        if not existing or existing.conversation_id != conversation_id:
            raise HTTPException(409, "Delivery in progress or uncertain. Reconcile before resending.")
        return None, existing
    return claim, None
