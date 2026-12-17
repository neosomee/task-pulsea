from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Client, Membership, Plan, Visit
from app.schemas import (
    ClientCreate,
    ClientResponse,
    MembershipCreate,
    MembershipResponse,
    PlanResponse,
    VisitResponse,
)


router = APIRouter()


def get_current_time():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def get_active_membership(db: Session, client_id: int):
    memberships = db.query(Membership).filter(
        Membership.client_id == client_id
    ).all()

    for membership in memberships:
        if membership.expires_at <= get_current_time():
            continue

        if membership.remaining_visits is not None and membership.remaining_visits <= 0:
            continue

        return membership

    return None


@router.get("/plans", response_model=list[PlanResponse])
def get_plans(db: Session = Depends(get_db)):
    return db.query(Plan).order_by(Plan.id).all()


@router.post(
    "/clients",
    response_model=ClientResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_client(client_data: ClientCreate, db: Session = Depends(get_db)):
    if db.query(Client).filter(Client.phone == client_data.phone).first() is not None:
        raise HTTPException(
            status_code=409,
            detail="Клиент с таким телефоном уже существует",
        )

    client = Client(**client_data.model_dump())

    db.add(client)
    db.commit()
    db.refresh(client)

    return client


@router.get("/clients/{client_id}", response_model=ClientResponse)
def get_client(client_id: int, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id).first()

    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Клиент не найден",
        )

    return {
        "id": client.id,
        "name": client.name,
        "phone": client.phone,
        "active_membership": get_active_membership(db, client_id),
    }


@router.get("/clients", response_model=list[ClientResponse])
def get_clients(phone: str, db: Session = Depends(get_db)):
    phone = phone.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")

    client = db.query(Client).filter(Client.phone == phone).first()

    if client is None:
        return []

    return [{
        "id": client.id,
        "name": client.name,
        "phone": client.phone,
        "active_membership": get_active_membership(db, client.id)
    }]


@router.post(
    "/clients/{client_id}/memberships",
    response_model=MembershipResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_membership(
    client_id: int,
    membership_data: MembershipCreate,
    db: Session = Depends(get_db),
):
    if db.query(Client).filter(Client.id == client_id).first() is None:
        raise HTTPException(status_code=404, detail="Клиент не найден")

    plan = db.query(Plan).filter(Plan.id == membership_data.plan_id).first()

    if plan is None:
        raise HTTPException(status_code=404, detail="Тариф не найден")

    if get_active_membership(db, client_id) is not None:
        raise HTTPException(status_code=409, detail="У клиента уже есть активный абонемент")

    purchased_at = get_current_time()

    membership = Membership(
        client_id=client_id,
        plan_id=plan.id,
        purchased_at=purchased_at,
        expires_at=purchased_at + timedelta(days=plan.duration_days),
        remaining_visits=plan.visits_count,
    )

    db.add(membership)
    db.commit()
    db.refresh(membership)

    return membership


@router.post(
    "/clients/{client_id}/visits",
    response_model=VisitResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_visit(client_id: int, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id).first()

    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Клиент не найден",
        )

    membership = get_active_membership(db, client_id)

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нет активного абонемента",
        )

    if membership.remaining_visits is not None:
        membership.remaining_visits -= 1

    visit = Visit(
        client_id=client_id,
        membership_id=membership.id,
        visited_at=get_current_time(),
        remaining_visits=membership.remaining_visits,
    )

    db.add(visit)
    db.commit()
    db.refresh(visit)

    return visit


@router.get(
    "/clients/{client_id}/visits",
    response_model=list[VisitResponse],
)
def get_visits(client_id: int, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id).first()

    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Клиент не найден",
        )

    return db.query(Visit).filter(
        Visit.client_id == client_id
    ).order_by(
        Visit.visited_at.desc(),
        Visit.id.desc(),
    ).all()

