from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, UniqueConstraint
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.sql import func
from config import DB_URL

Base = declarative_base()
engine = create_engine(DB_URL, future=True)
SessionLocal = sessionmaker(bind=engine, future=True)

class TradeLog(Base):
    __tablename__ = "trades"
    id = Column(Integer, primary_key=True)
    signal_id = Column(String, nullable=False)       # gabungan aset+bar time+aksi
    aksi = Column(String, nullable=False)            # BUY/SELL/CLOSE
    aset = Column(String, nullable=False)
    entry_px = Column(Float)
    sl = Column(Float)
    tp = Column(Float)
    qty = Column(Float)
    note = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (UniqueConstraint("signal_id", name="uq_signal"),)

def init_db():
    Base.metadata.create_all(engine)
