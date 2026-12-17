from fastapi import FastAPI

from app.database import Base, engine, SessionLocal
from app.api import router
from app.models import Plan


app = FastAPI(title="API абонементов фитнес-клуба")

app.include_router(router)

Base.metadata.create_all(bind=engine)


with SessionLocal() as db:
    if db.query(Plan).count() == 0:
        plans = [
            Plan(id=1, name="Разовое", visits_count=1, duration_days=7, price=1000),
            Plan(id=2, name="8 занятий", visits_count=8, duration_days=30, price=6000),
            Plan(id=3, name="Безлимит", visits_count=None, duration_days=30, price=9000),
        ]

        db.add_all(plans)
        db.commit()
