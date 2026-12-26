from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column as C
from .base import Entity, now

class AuditEvent(Entity):
    __tablename__='audit_events'
    actor_id: Mapped[int] = C(ForeignKey('persons.id'))
    action: Mapped[str] = C(String(100))
    detail: Mapped[str] = C(Text)
    timestamp: Mapped[str] = C(String(30),default=now)
    project_id: Mapped[int|None] = C(ForeignKey('projects.id'),nullable=True)

class AuditReference(Entity):
    __tablename__='audit_references'
    event_id: Mapped[int] = C(ForeignKey('audit_events.id'))
    entity_type: Mapped[str] = C(String(80))
    entity_id: Mapped[int] = C()
