from sqlalchemy import String, Text, ForeignKey, UniqueConstraint, event
from sqlalchemy.orm import Mapped, mapped_column as C
from .base import Entity, now

class Inspection(Entity):
    __tablename__='inspections'
    project_id: Mapped[int] = C(ForeignKey('projects.id'))
    specialist_id: Mapped[int] = C(ForeignKey('specialists.id'))
    version_id: Mapped[int] = C(ForeignKey('versions.id'))
    reservation_id: Mapped[int] = C(ForeignKey('reservations.id'))
    title: Mapped[str] = C(String(150))
    current_revision: Mapped[int] = C(default=0)
    status: Mapped[str] = C(String(40),default='pending_signature')

class InspectionRevision(Entity):
    __tablename__='revisions'
    __table_args__=(UniqueConstraint('inspection_id','number'),)
    inspection_id: Mapped[int] = C(ForeignKey('inspections.id'))
    number: Mapped[int] = C()
    findings: Mapped[str] = C(Text)
    evidence: Mapped[str] = C(Text,default='')
    author_id: Mapped[int] = C(ForeignKey('persons.id'))
    recorded_at: Mapped[str] = C(String(30),default=now)

class SignedInspectionSnapshot(Entity):
    __tablename__='snapshots'
    revision_id: Mapped[int] = C(ForeignKey('revisions.id'),unique=True)
    signer_id: Mapped[int] = C(ForeignKey('persons.id'))
    signature: Mapped[str] = C(Text)
    snapshot: Mapped[str] = C(Text)
    digest: Mapped[str] = C(String(64))
    signed_at: Mapped[str] = C(String(30),default=now)

@event.listens_for(SignedInspectionSnapshot,'before_update')
@event.listens_for(SignedInspectionSnapshot,'before_delete')
def immutable(*args):
    raise ValueError('Signed evidence is immutable')

class OfflineSubmission(Entity):
    __tablename__='submissions'
    submission_id: Mapped[str] = C(String(100),unique=True)
    person_id: Mapped[int] = C(ForeignKey('persons.id'))
    inspection_id: Mapped[int|None] = C(ForeignKey('inspections.id'),nullable=True)
    base_revision: Mapped[int] = C(default=0)
    payload: Mapped[str] = C(Text)
    status: Mapped[str] = C(String(30),default='pending')
    received_at: Mapped[str] = C(String(30),default=now)

class SyncConflict(Entity):
    __tablename__='sync_conflicts'
    submission_id: Mapped[int] = C(ForeignKey('submissions.id'))
    server_revision: Mapped[int] = C()
    reason: Mapped[str] = C(Text)
    status: Mapped[str] = C(String(30),default='open')
    resolution: Mapped[str|None] = C(Text,nullable=True)
