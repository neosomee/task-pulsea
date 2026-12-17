from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.database import Base


class Plan(Base):
    __tablename__ = "plans"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    visits_count = Column(Integer, nullable=True)
    duration_days = Column(Integer, nullable=False)
    price = Column(Integer, nullable=False)

    memberships = relationship("Membership", back_populates="plan")


class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    phone = Column(String, unique=True, nullable=False)

    memberships = relationship("Membership", back_populates="client")
    visits = relationship("Visit", back_populates="client")


class Membership(Base):
    __tablename__ = "memberships"

    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    plan_id = Column(Integer, ForeignKey("plans.id"), nullable=False)
    purchased_at = Column(DateTime, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    remaining_visits = Column(Integer, nullable=True)

    client = relationship("Client", back_populates="memberships")
    plan = relationship("Plan", back_populates="memberships")
    visits = relationship("Visit", back_populates="membership")


class Visit(Base):
    __tablename__ = "visits"

    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    membership_id = Column(Integer, ForeignKey("memberships.id"), nullable=False)
    visited_at = Column(DateTime, nullable=False)
    remaining_visits = Column(Integer, nullable=True)

    client = relationship("Client", back_populates="visits")
    membership = relationship("Membership", back_populates="visits")
