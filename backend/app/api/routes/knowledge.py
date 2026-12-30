from datetime import date

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import Page, get_or_404, require
from app.core.security import has_permission
from app.db.models import Document, User
from app.db.session import get_db
from app.rag.extract import MAX_BYTES, ExtractionError, extract_text
from app.services.common import audit
from app.services.hospital import checksum, index_document, load_retriever

router = APIRouter()

CATEGORIES = [
    "Hospital overview", "Hospital locations and directions", "Opening hours", "Consultation services",
    "Ophthalmological specialties", "Consultation categories", "Approved prices", "Insurance information",
    "Appointment procedures", "Cataract surgery information", "Retina services", "Glaucoma services",
    "Paediatric ophthalmology", "Diagnostic investigations", "Optical shop", "Pharmacy", "Laboratory",
    "Outreach programmes", "Approved patient preparation instructions", "Patient policies", "Frequently asked questions",
]
STATUSES = ("draft", "under_review", "approved", "published", "archived")
# status -> (allowed previous statuses, permission needed)
TRANSITIONS = {
    "under_review": (("draft",), "knowledge.manage"),
    "approved": (("under_review",), "knowledge.approve"),
    "published": (("approved",), "knowledge.approve"),
    "archived": (STATUSES, "knowledge.manage"),
    "draft": (("under_review", "approved", "published", "archived"), "knowledge.manage"),
}


def doc_out(d: Document, full: bool = False) -> dict:
    out = {"id": d.id, "title": d.title, "category": d.category, "language": d.language, "access_level": d.access_level,
           "status": d.status, "version": d.version, "source_filename": d.source_filename, "is_sample": d.is_sample,
           "expires_at": d.expires_at.isoformat() if d.expires_at else None, "updated_at": d.updated_at.isoformat(),
           "created_by": d.created_by, "approved_by": d.approved_by}
    if full:
        out["content"] = d.content
        out["chunks"] = len(d.chunks)
    return out


class DocIn(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    category: str = "Frequently asked questions"
    language: str = Field(default="en", pattern="^(en|fr)$")
    access_level: str = Field(default="public", pattern="^(public|internal|restricted)$")
    content: str = Field(min_length=10, max_length=400_000)
    expires_at: date | None = None


def _create(db: Session, user: User, data: DocIn, filename: str | None = None) -> Document:
    if data.category not in CATEGORIES:
        raise HTTPException(422, "Unknown category")
    digest = checksum(data.content)
    dup = db.scalar(select(Document).where(Document.checksum == digest, Document.status != "archived"))
    if dup:
        raise HTTPException(409, f"Duplicate content: identical to existing document '{dup.title}'")
    doc = Document(title=data.title, category=data.category, language=data.language, access_level=data.access_level,
                   content=data.content, expires_at=data.expires_at, checksum=digest, source_filename=filename, created_by=user.id)
    db.add(doc)
    db.flush()
    n = index_document(db, doc)
    audit(db, user, "knowledge.create", "document", doc.id, {"title": doc.title, "chunks": n})
    db.commit()
    return doc


@router.get("/knowledge/categories")
def categories(_: User = Depends(require("knowledge.view"))):
    return {"items": CATEGORIES, "statuses": STATUSES}


@router.get("/knowledge/documents")
def list_documents(status: str | None = None, category: str | None = None, page: Page = Depends(),
                   _: User = Depends(require("knowledge.view")), db: Session = Depends(get_db)):
    stmt = select(Document)
    if status:
        stmt = stmt.where(Document.status == status)
    if category:
        stmt = stmt.where(Document.category == category)
    rows = db.scalars(stmt.order_by(Document.updated_at.desc()).limit(page.limit).offset(page.offset)).all()
    return {"items": [doc_out(d) for d in rows]}


@router.post("/knowledge/documents")
def create_document(body: DocIn, user: User = Depends(require("knowledge.manage")), db: Session = Depends(get_db)):
    return doc_out(_create(db, user, body), full=True)


@router.post("/knowledge/upload")
async def upload_document(file: UploadFile = File(...), title: str = Form(""), category: str = Form("Frequently asked questions"),
                          language: str = Form("en"), access_level: str = Form("public"),
                          user: User = Depends(require("knowledge.manage")), db: Session = Depends(get_db)):
    from app.core import pilot
    import os
    rich_ok = os.getenv("ALLOW_RICH_UPLOADS", "").lower() in ("1", "true", "yes")  # the hospital opts in to PDF, Word, Excel and scans
    if pilot.controlled() and not rich_ok and not (file.filename or "").lower().endswith((".txt", ".md")):
        raise HTTPException(415, "Only plain text knowledge imports are enabled in the controlled environment. The administrator can allow other file types with ALLOW_RICH_UPLOADS=true")
    data = await file.read(MAX_BYTES + 1)
    name = (file.filename or "upload").replace("\\", "/").split("/")[-1][:200]
    try:
        text = extract_text(name, data)
    except ExtractionError as exc:
        raise HTTPException(422, str(exc)) from None
    try:
        body = DocIn(title=title.strip() or name.rsplit(".", 1)[0], category=category, language=language,
                     access_level=access_level, content=text[:400_000])
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    return doc_out(_create(db, user, body, filename=name), full=True)


class WebsiteIn(BaseModel):
    url: str = Field(min_length=8, max_length=300)
    max_pages: int = Field(default=25, ge=1, le=40)
    commit: bool = False
    confirm_own: bool = False


@router.post("/knowledge/import-website")
def import_website(body: WebsiteIn, user: User = Depends(require("knowledge.manage")), db: Session = Depends(get_db)):
    """Read the hospital's own website. Preview first (nothing saved), then save as DRAFT documents that staff must review and publish."""
    from app.services import web_import
    if body.commit and not body.confirm_own:
        raise HTTPException(422, "Confirm that this is the hospital's own website")
    try:
        pages = web_import.crawl(body.url.strip(), body.max_pages)
    except web_import.UnsafeAddress as exc:
        raise HTTPException(422, str(exc)) from None
    existing = {d.source_filename: d for d in db.scalars(select(Document).where(Document.source_filename.like("http%"), Document.status != "archived"))}
    out, made = [], 0
    for pg in pages:
        row = {"url": pg["url"], "title": pg["title"], "category": pg["category"], "language": pg["language"], "chars": len(pg["text"]), "status": "new"}
        if pg["url"][:200] in existing:
            row["status"] = "already imported"
        elif body.commit:
            try:
                _create(db, user, DocIn(title=pg["title"] if len(pg["title"]) >= 3 else "Website page", category=pg["category"], language=pg["language"], access_level="public",
                                        content=pg["text"]), filename=pg["url"][:200])
                made += 1
                row["status"] = "saved as draft"
            except HTTPException:
                row["status"] = "duplicate content"
        out.append(row)
    return {"pages": out, "created": made, "committed": body.commit}


@router.get("/knowledge/documents/{doc_id}")
def get_document(doc_id: str, _: User = Depends(require("knowledge.view")), db: Session = Depends(get_db)):
    return doc_out(get_or_404(db, Document, doc_id), full=True)


@router.patch("/knowledge/documents/{doc_id}")
def edit_document(doc_id: str, body: DocIn, user: User = Depends(require("knowledge.manage")), db: Session = Depends(get_db)):
    """Editing creates a new version and sends the document back to draft: changed text must be re-approved."""
    doc = get_or_404(db, Document, doc_id)
    if body.category not in CATEGORIES:
        raise HTTPException(422, "Unknown category")
    doc.title, doc.category, doc.language, doc.access_level = body.title, body.category, body.language, body.access_level
    doc.content, doc.expires_at, doc.checksum = body.content, body.expires_at, checksum(body.content)
    doc.version, doc.status, doc.approved_by, doc.is_sample = doc.version + 1, "draft", None, False
    index_document(db, doc)
    audit(db, user, "knowledge.edit", "document", doc.id, {"version": doc.version})
    db.commit()
    return doc_out(doc, full=True)


class StatusIn(BaseModel):
    status: str


@router.post("/knowledge/documents/{doc_id}/status")
def set_status(doc_id: str, body: StatusIn, user: User = Depends(require("knowledge.manage", "knowledge.approve")),
               db: Session = Depends(get_db)):
    doc = get_or_404(db, Document, doc_id)
    rule = TRANSITIONS.get(body.status)
    if rule is None or doc.status not in rule[0]:
        raise HTTPException(409, f"Cannot move a document from '{doc.status}' to '{body.status}'")
    granted = user.role.permissions or []
    if not has_permission(granted, rule[1]):
        raise HTTPException(403, f"This step requires the '{rule[1]}' permission")
    if body.status == "approved":
        if doc.created_by == user.id and "*" not in granted:
            raise HTTPException(403, "Four-eyes rule: a document cannot be approved by its author")
        doc.approved_by = user.id
    audit(db, user, "knowledge.status", "document", doc.id, {"from": doc.status, "to": body.status})
    doc.status = body.status
    db.commit()
    return doc_out(doc)


class SearchIn(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    language: str | None = Field(default=None, pattern="^(en|fr)$")
    include_internal: bool = False


@router.post("/knowledge/search")
def retrieval_test(body: SearchIn, _: User = Depends(require("knowledge.view")), db: Session = Depends(get_db)):
    """Retrieval testing: shows exactly what the AI would retrieve (published documents only) and with what confidence."""
    retriever = load_retriever(db, include_internal=body.include_internal)
    access = ("public", "internal") if body.include_internal else ("public",)
    hits = retriever.search(body.query, language=body.language, allowed_access=access, k=5)
    return {"embedder": retriever.embedder.name, "indexed_chunks": len(retriever.chunks),
            "hits": [{"document_id": h.chunk.document_id, "title": h.chunk.title, "language": h.chunk.language,
                      "access_level": h.chunk.access_level, "score": h.score, "cosine": h.cosine, "coverage": h.coverage,
                      "text": h.chunk.text} for h in hits]}
