"""Calibers, products, and barcode <-> product assignment (admin site)."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .. import config, lookup, security
from ..codes import is_magazine_code, normalize_code
from ..db import get_db, utcnow
from ..models import Barcode, BarcodePhoto, BatchItem, Caliber, CaliberGroup, Magazine, PackCode, Product, Transaction, UpcLookup
from .photos import process_image, store_photo
from ..services import (brand_spellings, canonical_brand, canonical_case, inventory_by_product, minimums, missing_details, photo_codes,
                        product_dict, set_minimum, spec_text)

router = APIRouter(prefix="/api", dependencies=[Depends(security.require_auth)])


# ------------------------------------------------------------------ calibers
MIN_ROUNDS = Field(default=None, ge=0, le=1_000_000)  # low-stock level; empty or 0 means none


class CaliberIn(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    active: bool = True


class CaliberPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    active: bool | None = None
    group_id: int | None = None  # sent as null to take it out of its group
    min_rounds: int | None = MIN_ROUNDS  # sent as null to clear it


class ReorderIn(BaseModel):
    ids: list[int]


def _caliber_dict(c: Caliber, count: int = 0, floor: int | None = None) -> dict:
    return {"id": c.id, "name": c.name, "active": c.active, "sort_order": c.sort_order, "products": count,
            "min_rounds": floor, "group_id": c.group_id, "group": c.group.name if c.group else None}


@router.get("/calibers")
def list_calibers(db: Session = Depends(get_db)):
    counts = dict(db.execute(select(Product.caliber_id, func.count(Product.id)).group_by(Product.caliber_id)).all())
    mins = minimums(db)
    rows = db.scalars(select(Caliber).order_by(Caliber.sort_order, Caliber.name))
    return [_caliber_dict(c, counts.get(c.id, 0), mins.get(("caliber", c.id))) for c in rows]


@router.post("/calibers")
def create_caliber(body: CaliberIn, db: Session = Depends(get_db)):
    name = body.name.strip()
    if db.scalar(select(Caliber).where(func.lower(Caliber.name) == name.lower())):
        raise HTTPException(409, "That caliber already exists")
    top = db.scalar(select(func.coalesce(func.max(Caliber.sort_order), 0))) or 0
    c = Caliber(name=name, active=body.active, sort_order=top + 10)
    db.add(c)
    db.commit()
    return _caliber_dict(c)


@router.patch("/calibers/{cid}")
def update_caliber(cid: int, body: CaliberPatch, db: Session = Depends(get_db)):
    c = db.get(Caliber, cid)
    if not c:
        raise HTTPException(404, "Caliber not found")
    if body.name is not None:
        name = body.name.strip()
        dup = db.scalar(
            select(Caliber).where(func.lower(Caliber.name) == name.lower(), Caliber.id != cid)
        )
        if dup:
            raise HTTPException(409, "That caliber already exists")
        c.name = name
    if body.active is not None:
        c.active = body.active
    if "group_id" in body.model_fields_set:
        if body.group_id is not None and not db.get(CaliberGroup, body.group_id):
            raise HTTPException(400, "Unknown group")
        c.group_id = body.group_id
    if "min_rounds" in body.model_fields_set:
        set_minimum(db, "caliber", cid, body.min_rounds)
    db.commit()
    return _caliber_dict(c, floor=minimums(db).get(("caliber", cid)))


@router.post("/calibers/reorder")
def reorder_calibers(body: ReorderIn, db: Session = Depends(get_db)):
    for pos, cid in enumerate(body.ids):
        c = db.get(Caliber, cid)
        if c:
            c.sort_order = (pos + 1) * 10
    db.commit()
    return {"ok": True}


@router.delete("/calibers/{cid}")
def delete_caliber(cid: int, db: Session = Depends(get_db)):
    c = db.get(Caliber, cid)
    if not c:
        raise HTTPException(404, "Caliber not found")
    if db.scalar(select(func.count(Product.id)).where(Product.caliber_id == cid)) or db.scalar(
            select(func.count(Magazine.serial)).where(Magazine.caliber_id == cid)):
        raise HTTPException(409, "Products or magazines use this caliber. Mark it inactive instead, or move them first.")
    set_minimum(db, "caliber", cid, None)
    db.delete(c)
    db.commit()
    return {"ok": True}


# ------------------------------------------------------------------ caliber groups
class GroupIn(BaseModel):
    name: str = Field(min_length=1, max_length=64)


def _group_name(db: Session, text: str, skip: int | None = None) -> str:
    name = " ".join((text or "").split())
    if not name:
        raise HTTPException(422, "Name is required")
    dup = select(CaliberGroup).where(func.lower(CaliberGroup.name) == name.lower())
    if skip is not None:
        dup = dup.where(CaliberGroup.id != skip)
    if db.scalar(dup):
        raise HTTPException(409, "That group already exists")
    return name


def _group_dict(db: Session, g: CaliberGroup) -> dict:
    members = db.scalar(select(func.count(Caliber.id)).where(Caliber.group_id == g.id))
    mags = db.scalar(select(func.count(Magazine.serial)).join(Caliber, Magazine.caliber_id == Caliber.id).where(Caliber.group_id == g.id))
    return {"id": g.id, "name": g.name, "calibers": members, "magazines": mags}


@router.get("/caliber-groups")
def list_groups(db: Session = Depends(get_db)):
    return [_group_dict(db, g) for g in db.scalars(select(CaliberGroup).order_by(func.lower(CaliberGroup.name)))]


@router.post("/caliber-groups")
def create_group(body: GroupIn, db: Session = Depends(get_db)):
    g = CaliberGroup(name=_group_name(db, body.name))
    db.add(g)
    db.commit()
    return _group_dict(db, g)


@router.patch("/caliber-groups/{gid}")
def rename_group(gid: int, body: GroupIn, db: Session = Depends(get_db)):
    g = db.get(CaliberGroup, gid)
    if not g:
        raise HTTPException(404, "Group not found")
    g.name = _group_name(db, body.name, gid)
    db.commit()
    return _group_dict(db, g)


@router.delete("/caliber-groups/{gid}")
def delete_group(gid: int, db: Session = Depends(get_db)):
    g = db.get(CaliberGroup, gid)
    if not g:
        raise HTTPException(404, "Group not found")
    for c in db.scalars(select(Caliber).where(Caliber.group_id == gid)):
        c.group_id = None
    db.flush()
    db.delete(g)
    db.commit()
    return {"ok": True}


# ------------------------------------------------------------------ products
class ProductIn(BaseModel):
    caliber_id: int
    brand: str = Field(default="", max_length=80)
    name: str = Field(default="", max_length=120)
    bullet_weight_gr: float | None = Field(default=None, ge=0, le=5000)  # 0 = N/A (no traditional bullet weight)
    bullet_type: str = Field(default="", max_length=40)
    rounds_per_box: int = Field(gt=0, le=10000)
    cost_per_box: float | None = Field(default=None, ge=0)
    notes: str = ""
    indoor_safe: bool = True
    case_material: str = Field(default="", max_length=40)
    is_blank: bool = False

    @field_validator("case_material")
    @classmethod
    def _case(cls, v: str) -> str:
        return canonical_case(v)

    min_rounds: int | None = MIN_ROUNDS


def _product_full(db: Session, p: Product, photos: set[str] | None = None, mins: dict | None = None) -> dict:
    photos = photo_codes(db) if photos is None else photos
    mins = minimums(db) if mins is None else mins
    d = product_dict(p)
    d["min_rounds"] = mins.get(("product", p.id))
    d["spec"] = spec_text(p)
    d["codes"] = [b.code for b in sorted(p.barcodes, key=lambda b: b.code)]
    d["photo_codes"] = [c for c in d["codes"] if c in photos]
    return d


@router.get("/brands")
def list_brands(db: Session = Depends(get_db)):
    """Brands already used on products, most-used first, for the type-ahead on the product form."""
    uses: dict[str, int] = {}
    spell = brand_spellings(db)
    for b in db.scalars(select(Product.brand)):
        if (b or "").strip():
            k = b.strip().lower()
            uses[k] = uses.get(k, 0) + 1
    return [spell[k] for k in sorted(uses, key=lambda k: (-uses[k], spell[k].lower()))]


@router.get("/needs-details")
def needs_details(db: Session = Depends(get_db)):
    """Everything that still needs filling in: scanned codes with no product, and products missing a
    cost, manufacturer, bullet type or bullet weight, and products whose price should be confirmed after a purchase."""
    items, unidentified = inventory_by_product(db)
    boxes = {i["id"]: i["boxes"] for i in items}
    photos = photo_codes(db)
    mins = minimums(db)
    products, review = [], []
    for p in db.scalars(select(Product)):
        missing = missing_details(p)
        if missing or p.price_review_at:
            d = _product_full(db, p, photos, mins)
            d["boxes"] = boxes.get(p.id, 0)
            if missing:
                products.append({**d, "missing": missing})
            if p.price_review_at:
                review.append(d)
    products.sort(key=lambda d: ((d["caliber"] or "").lower(), d["label"].lower()))
    review.sort(key=lambda d: d["price_review_at"], reverse=True)
    unidentified.sort(key=lambda u: u["last_activity"] or u["first_seen_at"], reverse=True)
    flagged = len({d["id"] for d in products} | {d["id"] for d in review})
    return {"unidentified": unidentified, "products": products, "review": review, "count": len(unidentified) + flagged}


@router.get("/products")
def list_products(caliber_id: int | None = None, q: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Product)
    if caliber_id:
        stmt = stmt.where(Product.caliber_id == caliber_id)
    out = []
    photos = photo_codes(db)
    mins = minimums(db)
    for p in db.scalars(stmt):
        d = _product_full(db, p, photos, mins)
        if q:
            hay = " ".join([d["label"], d["caliber"] or "", d["bullet_type"], *d["codes"]]).lower()
            if q.lower() not in hay:
                continue
        out.append(d)
    out.sort(key=lambda d: ((d["caliber"] or "").lower(), d["bullet_weight_gr"] or 0, d["label"].lower()))
    return out


def _check_caliber(db: Session, cid: int) -> None:
    if not db.get(Caliber, cid):
        raise HTTPException(400, "Unknown caliber")


@router.post("/products")
def create_product(body: ProductIn, db: Session = Depends(get_db)):
    _check_caliber(db, body.caliber_id)
    fields = body.model_dump(exclude={"min_rounds"})
    fields["brand"] = canonical_brand(db, body.brand)
    p = Product(**fields)
    if p.cost_per_box is not None:
        p.price_updated = utcnow()
    db.add(p)
    db.flush()
    set_minimum(db, "product", p.id, body.min_rounds)
    db.commit()
    return _product_full(db, p)


@router.put("/products/{pid}")
def update_product(pid: int, body: ProductIn, db: Session = Depends(get_db)):
    p = db.get(Product, pid)
    if not p:
        raise HTTPException(404, "Product not found")
    _check_caliber(db, body.caliber_id)
    fields = body.model_dump(exclude={"min_rounds"})
    fields["brand"] = canonical_brand(db, body.brand, pid)
    if fields["cost_per_box"] != p.cost_per_box:
        p.price_updated = utcnow() if fields["cost_per_box"] is not None else None
        p.price_review_at = None
    for k, v in fields.items():
        setattr(p, k, v)
    set_minimum(db, "product", pid, body.min_rounds)
    db.commit()
    return _product_full(db, p)


class PriceIn(BaseModel):
    cost_per_box: float | None = Field(default=None, ge=0, le=1e7)


@router.put("/products/{pid}/price")
def set_price(pid: int, body: PriceIn, db: Session = Depends(get_db)):
    """Set a product's cost per box, or with no value confirm the current one, and stamp the date."""
    p = db.get(Product, pid)
    if not p:
        raise HTTPException(404, "Product not found")
    if body.cost_per_box is not None:
        p.cost_per_box = round(body.cost_per_box, 2)
    elif p.cost_per_box is None:
        raise HTTPException(400, "Enter a price")
    p.price_updated, p.price_review_at = utcnow(), None
    db.commit()
    return _product_full(db, p)


@router.delete("/products/{pid}/price-review")
def dismiss_price_review(pid: int, db: Session = Depends(get_db)):
    p = db.get(Product, pid)
    if not p:
        raise HTTPException(404, "Product not found")
    p.price_review_at = None
    db.commit()
    return {"ok": True}


@router.delete("/products/{pid}")
def delete_product(pid: int, db: Session = Depends(get_db)):
    """Delete a product; its codes become unidentified and keep their history, and its pack labels are removed."""
    p = db.get(Product, pid)
    if not p:
        raise HTTPException(404, "Product not found")
    for b in p.barcodes:
        b.product_id = None
    set_minimum(db, "product", pid, None)
    db.execute(delete(PackCode).where(PackCode.product_id == pid))
    db.delete(p)
    db.commit()
    return {"ok": True}


# ------------------------------------------------------------------ barcodes
class AssignIn(BaseModel):
    product_id: int | None


class CodeIn(BaseModel):
    code: str


def _norm(code: str) -> str:
    try:
        return normalize_code(code)
    except ValueError:
        raise HTTPException(400, "Invalid code")


@router.put("/barcodes/{code}")
def assign_barcode(code: str, body: AssignIn, db: Session = Depends(get_db)):
    """Point a code at a product (or at nothing, to make it unidentified again)."""
    code = _norm(code)
    bc = db.get(Barcode, code)
    if not bc:
        raise HTTPException(404, "Code not found")
    if body.product_id is not None and not db.get(Product, body.product_id):
        raise HTTPException(400, "Unknown product")
    bc.product_id = body.product_id
    db.commit()
    return {"ok": True}


@router.post("/products/{pid}/barcodes")
def add_barcode(pid: int, body: CodeIn, db: Session = Depends(get_db)):
    """Register a code to a product ahead of its first scan."""
    if not db.get(Product, pid):
        raise HTTPException(404, "Product not found")
    code = _norm(body.code)
    if db.get(PackCode, code):
        raise HTTPException(409, "That code is a pack label")
    bc = db.get(Barcode, code)
    if bc and bc.product_id not in (None, pid):
        raise HTTPException(409, "That code already belongs to another product")
    if not bc:
        if is_magazine_code(code):
            raise HTTPException(409, "That code is reserved for magazines")
        bc = Barcode(code=code)
        db.add(bc)
    bc.product_id = pid
    db.commit()
    return {"ok": True, "code": code}


@router.get("/lookup/{code}")
def lookup_code(code: str, db: Session = Depends(get_db)):
    """Ask UPCitemdb what a retail barcode is, with a guess at the product details."""
    code = _norm(code)
    if not config.UPC_LOOKUP:
        return {"enabled": False, "found": False}
    if not lookup.is_lookupable(code):
        return {"enabled": True, "found": False, "reason": "not a retail barcode"}
    try:
        row = lookup.lookup(db, code)
    except lookup.LookupFailed as e:
        raise HTTPException(503, lookup.MESSAGES.get(e.reason, "The lookup failed."))
    if not row.found:
        return {"enabled": True, "found": False}
    return {"enabled": True, "found": True, "title": row.title, "brand": row.brand,
            "image": row.image_url, "suggestion": lookup.guess(db, row)}


@router.post("/lookup/{code}/photo")
def lookup_photo(code: str, db: Session = Depends(get_db)):
    """Save the online listing's photo as this code's box photo when it is a real product photo
    and the code has no photo yet."""
    code = _norm(code)
    if not config.UPC_LOOKUP:
        return {"saved": False, "reason": "disabled"}
    if not db.get(Barcode, code):
        raise HTTPException(404, "Code not found")
    if db.get(BarcodePhoto, code):
        return {"saved": False, "reason": "has_photo"}
    row = db.get(UpcLookup, code)
    if not row or not row.found or not row.image_url:
        return {"saved": False, "reason": "no_image"}
    try:
        data = lookup.fetch_image(row.image_url)
    except lookup.LookupFailed:
        return {"saved": False, "reason": "unavailable"}
    if not lookup.looks_like_product_photo(data):
        return {"saved": False, "reason": "not_a_photo"}
    full, thumb = process_image(data)
    store_photo(db, code, full, thumb)
    return {"saved": True}


@router.delete("/barcodes/{code}")
def delete_barcode(code: str, erase_history: bool = False, db: Session = Depends(get_db)):
    """Remove a code. One that has history is only removed when erase_history is set, and only while it has no
    product (a code that belongs to a product is unassigned from it first, which keeps its history)."""
    code = _norm(code)
    bc = db.get(Barcode, code)
    if not bc:
        raise HTTPException(404, "Code not found")
    if db.scalar(select(func.count(Transaction.id)).where(Transaction.code == code)):
        if bc.product_id is not None:
            raise HTTPException(409, "This code has history. Unassign it from the product instead.")
        if not erase_history:
            raise HTTPException(409, "This code has history. Removing it also erases that history.")
        db.execute(delete(Transaction).where(Transaction.code == code))
    db.execute(delete(BatchItem).where(BatchItem.code == code))  # a half-built batch that scanned it
    photo = db.get(BarcodePhoto, code)
    if photo:
        db.delete(photo)
    db.delete(bc)
    db.commit()
    return {"ok": True}
