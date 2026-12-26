from sqlalchemy import String, Text, ForeignKey, Boolean, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column as C
from .base import Entity

class SpecialistProfile(Entity):
    __tablename__='specialists'
    person_id: Mapped[int] = C(ForeignKey('persons.id'),unique=True)
    skills: Mapped[str] = C(Text)
    experience_years: Mapped[int] = C()

class Certification(Entity):
    __tablename__='certifications'
    specialist_id: Mapped[int] = C(ForeignKey('specialists.id'))
    qualification: Mapped[str] = C(String(120))
    valid_from: Mapped[str] = C(String(30))
    valid_until: Mapped[str] = C(String(30))
    active: Mapped[bool] = C(Boolean,default=True)

class ClientAcceptance(Entity):
    __tablename__='acceptances'
    specialist_id: Mapped[int] = C(ForeignKey('specialists.id'))
    project_id: Mapped[int] = C(ForeignKey('projects.id'))
    valid_until: Mapped[str] = C(String(30))
    approved: Mapped[bool] = C(Boolean,default=True)

class AvailabilitySlot(Entity):
    __tablename__='availability'
    specialist_id: Mapped[int] = C(ForeignKey('specialists.id'))
    starts_at: Mapped[str] = C(String(30))
    ends_at: Mapped[str] = C(String(30))
    office: Mapped[str] = C(String(80))

class Reservation(Entity):
    __tablename__='reservations'
    __table_args__=(CheckConstraint('starts_at < ends_at'),)
    specialist_id: Mapped[int] = C(ForeignKey('specialists.id'))
    project_id: Mapped[int] = C(ForeignKey('projects.id'))
    requested_by: Mapped[int] = C(ForeignKey('persons.id'))
    starts_at: Mapped[str] = C(String(30))
    ends_at: Mapped[str] = C(String(30))
    status: Mapped[str] = C(String(30),default='confirmed')
