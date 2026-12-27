import os, re, hmac, hashlib, secrets, time
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, String, Integer, DateTime, Text, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session, sessionmaker

PRODUCTS = {
    "azimio": ("Azimio la kazi", 3000),
    "andalio": ("Andalio la somo", 3000),
    "ratiba_shule": ("Ratiba ya shule", 6000),
    "ratiba_darasa": ("Ratiba ya darasa", 2500),
    "ratiba_somo": ("Ratiba ya somo", 2500),
    "ratiba_mwalimu": ("Ratiba ya mwalimu", 3000),
}
PAYMENT_NUMBER = os.getenv("PAYMENT_NUMBER", "0765438439")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
SECRET_KEY = os.getenv("SECRET_KEY", "")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./jailosmifumo_payments.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://") and "+psycopg" not in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
if not SECRET_KEY:
    # Development fallback only. Set a long random SECRET_KEY in production.
    SECRET_KEY = secrets.token_urlsafe(48)

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

class Base(DeclarativeBase): pass
class Payment(Base):
    __tablename__ = "payments"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    product: Mapped[str] = mapped_column(String(40), index=True)
    amount: Mapped[int] = mapped_column(Integer)
    payer_name: Mapped[str] = mapped_column(String(120))
    payer_phone: Mapped[str] = mapped_column(String(30))
    transaction_ref: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    code_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    code_plain: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    admin_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

Base.metadata.create_all(engine)
app = FastAPI(title="JAILOSMIFUMO Payment API", version="1.0.0")
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "*").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False, allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["Content-Type", "Authorization"])

def db_session():
    db = SessionLocal()
    try: yield db
    finally: db.close()

def code_digest(code: str) -> str:
    return hmac.new(SECRET_KEY.encode(), code.strip().upper().encode(), hashlib.sha256).hexdigest()

def make_admin_token() -> str:
    expiry = str(int(time.time()) + 8 * 60 * 60)
    body = "admin:" + expiry
    sig = hmac.new(SECRET_KEY.encode(), body.encode(), hashlib.sha256).hexdigest()
    return body + ":" + sig

def require_admin(authorization: Optional[str] = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Tafadhali ingia kama msimamizi.")
    token = authorization[7:]
    try:
        role, expiry, sig = token.split(":", 2)
        body = role + ":" + expiry
        good = hmac.compare_digest(sig, hmac.new(SECRET_KEY.encode(), body.encode(), hashlib.sha256).hexdigest())
        if role != "admin" or int(expiry) < int(time.time()) or not good: raise ValueError()
    except Exception:
        raise HTTPException(401, "Kikao kimeisha. Ingia tena.")

class PaymentRequest(BaseModel):
    product: str
    payer_name: str = Field(min_length=2, max_length=120)
    payer_phone: str = Field(min_length=9, max_length=30)
    transaction_ref: str = Field(min_length=4, max_length=100)
class LoginRequest(BaseModel): password: str
class ReviewRequest(BaseModel): note: str = ""
class RedeemRequest(BaseModel): payment_id: str; code: str

@app.get("/api/health")
def health(): return {"ok": True, "service": "JAILOSMIFUMO payments", "payment_number": PAYMENT_NUMBER, "products": {k: {"name": v[0], "amount": v[1]} for k,v in PRODUCTS.items()}}

@app.post("/api/payment-requests")
def create_payment(data: PaymentRequest, db: Session = Depends(db_session)):
    if data.product not in PRODUCTS: raise HTTPException(400, "Kipengele hakitambuliki.")
    if not re.fullmatch(r"[A-Za-z0-9\-_/]{4,100}", data.transaction_ref.strip()):
        raise HTTPException(400, "Namba ya muamala si sahihi.")
    phone = re.sub(r"[\s()+-]", "", data.payer_phone)
    if not re.fullmatch(r"(?:0\d{9}|255\d{9}|\+255\d{9})", phone):
        raise HTTPException(400, "Weka namba sahihi ya simu.")
    ref = data.transaction_ref.strip().upper()
    if db.scalar(select(Payment).where(Payment.transaction_ref == ref)):
        raise HTTPException(409, "Namba hii ya muamala imeshatumika.")
    name, amount = PRODUCTS[data.product]
    row = Payment(id=secrets.token_urlsafe(18), product=data.product, amount=amount,
                  payer_name=data.payer_name.strip(), payer_phone=phone,
                  transaction_ref=ref, status="pending")
    db.add(row); db.commit()
    return {"payment_id": row.id, "status": row.status, "product": name, "amount": amount,
            "payment_number": PAYMENT_NUMBER, "message": "Ombi limepokelewa; linasubiri uhakiki wa msimamizi."}

@app.get("/api/payment-requests/{payment_id}")
def payment_status(payment_id: str, db: Session = Depends(db_session)):
    row = db.get(Payment, payment_id)
    if not row: raise HTTPException(404, "Ombi halijapatikana.")
    result = {"status": row.status, "product": row.product, "amount": row.amount}
    if row.status == "approved" and row.code_plain:
        result["code"] = row.code_plain
        result["message"] = "Malipo yamethibitishwa. Tumia code hii kufungua uchapishaji."
    elif row.status == "rejected": result["message"] = row.admin_note or "Malipo hayajathibitishwa."
    else: result["message"] = "Ombi linasubiri uhakiki."
    return result

@app.post("/api/redeem")
def redeem(data: RedeemRequest, db: Session = Depends(db_session)):
    row = db.get(Payment, data.payment_id)
    if not row or row.status != "approved" or not row.code_hash:
        raise HTTPException(403, "Malipo hayajathibitishwa au code si halali.")
    if not hmac.compare_digest(row.code_hash, code_digest(data.code)):
        raise HTTPException(403, "Code uliyoingiza si sahihi.")
    expiry = str(int(time.time()) + 24 * 60 * 60)
    body = f"{row.product}:{row.id}:{expiry}"
    sig = hmac.new(SECRET_KEY.encode(), body.encode(), hashlib.sha256).hexdigest()
    return {"unlocked": True, "product": row.product, "access_token": body + ":" + sig,
            "expires_in": 86400, "message": "Uchapishaji umefunguliwa kwa saa 24 kwenye kifaa hiki."}

@app.post("/api/admin/login")
def admin_login(data: LoginRequest):
    if not ADMIN_PASSWORD or not hmac.compare_digest(data.password, ADMIN_PASSWORD):
        raise HTTPException(401, "Nenosiri si sahihi.")
    return {"access_token": make_admin_token(), "token_type": "bearer", "expires_in": 28800}

@app.get("/api/admin/payments", dependencies=[Depends(require_admin)])
def admin_payments(db: Session = Depends(db_session)):
    rows = db.scalars(select(Payment).order_by(Payment.created_at.desc()).limit(500)).all()
    return [{"id": r.id, "product": r.product, "product_name": PRODUCTS[r.product][0], "amount": r.amount,
             "payer_name": r.payer_name, "payer_phone": r.payer_phone, "transaction_ref": r.transaction_ref,
             "status": r.status, "created_at": r.created_at.isoformat(), "admin_note": r.admin_note} for r in rows]

@app.post("/api/admin/payments/{payment_id}/approve", dependencies=[Depends(require_admin)])
def approve(payment_id: str, data: ReviewRequest, db: Session = Depends(db_session)):
    row = db.get(Payment, payment_id)
    if not row: raise HTTPException(404, "Ombi halijapatikana.")
    if row.status == "approved" and row.code_plain: return {"status": "approved", "code": row.code_plain}
    if row.status != "pending": raise HTTPException(409, "Ombi hili limeshakaguliwa.")
    code = "JAIL-" + secrets.token_hex(4).upper()
    row.status = "approved"; row.code_plain = code; row.code_hash = code_digest(code)
    row.reviewed_at = datetime.now(timezone.utc); row.admin_note = data.note[:1000]
    db.commit()
    return {"status": "approved", "code": code, "payment_id": row.id}

@app.post("/api/admin/payments/{payment_id}/reject", dependencies=[Depends(require_admin)])
def reject(payment_id: str, data: ReviewRequest, db: Session = Depends(db_session)):
    row = db.get(Payment, payment_id)
    if not row: raise HTTPException(404, "Ombi halijapatikana.")
    if row.status != "pending": raise HTTPException(409, "Ombi hili limeshakaguliwa.")
    row.status = "rejected"; row.reviewed_at = datetime.now(timezone.utc)
    row.admin_note = data.note.strip()[:1000] or "Malipo hayajathibitishwa."
    db.commit(); return {"status": "rejected"}

@app.get("/", response_class=HTMLResponse)
def root():
    return '<h2>JAILOSMIFUMO Payment API</h2><p>API iko tayari. Tumia <a href="/docs">/docs</a> kwa nyaraka za API.</p>'
