from sqlalchemy import String, Text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column as C
from .base import Entity, now

class KnowledgeResource(Entity):
    __tablename__='resources'
    title: Mapped[str] = C(String(180))
    description: Mapped[str] = C(Text)
    project_id: Mapped[int|None] = C(ForeignKey('projects.id'),nullable=True)
    classification: Mapped[str] = C(String(30),default='internal')
    created_by: Mapped[int] = C(ForeignKey('persons.id'))

class ResourceVariant(Entity):
    __tablename__='variants'
    resource_id: Mapped[int] = C(ForeignKey('resources.id'))
    region: Mapped[str] = C(String(80))
    equipment: Mapped[str] = C(String(100))

class DocumentVersion(Entity):
    __tablename__='versions'
    __table_args__=(UniqueConstraint('variant_id','number'),)
    variant_id: Mapped[int] = C(ForeignKey('variants.id'))
    number: Mapped[int] = C()
    content: Mapped[str] = C(Text)
    author_id: Mapped[int] = C(ForeignKey('persons.id'))
    status: Mapped[str] = C(String(30),default='pending')
    created_at: Mapped[str] = C(String(30),default=now)
    effective_from: Mapped[str|None] = C(String(30),nullable=True)
    effective_until: Mapped[str|None] = C(String(30),nullable=True)

class OwnershipAllocation(Entity):
    __tablename__='ownership'
    resource_id: Mapped[int] = C(ForeignKey('resources.id'))
    organisation_id: Mapped[int] = C(ForeignKey('organisations.id'))
    restriction: Mapped[str] = C(Text)
    status: Mapped[str] = C(String(30),default='active')

class ApprovalDecision(Entity):
    __tablename__='approvals'
    version_id: Mapped[int] = C(ForeignKey('versions.id'))
    reviewer_id: Mapped[int] = C(ForeignKey('persons.id'))
    decision: Mapped[str] = C(String(30))
    reason: Mapped[str] = C(Text)
    decided_at: Mapped[str] = C(String(30),default=now)

class ExceptionAuthorisation(Entity):
    __tablename__='exceptions'
    version_id: Mapped[int] = C(ForeignKey('versions.id'))
    requested_by: Mapped[int] = C(ForeignKey('persons.id'))
    reason: Mapped[str] = C(Text)
    status: Mapped[str] = C(String(30),default='pending')
    authorised_by: Mapped[int|None] = C(ForeignKey('persons.id'),nullable=True)
    expires_at: Mapped[str|None] = C(String(30),nullable=True)
