from sqlalchemy import String, Boolean, ForeignKey, UniqueConstraint, Text
from sqlalchemy.orm import Mapped, mapped_column as C
from .base import Entity

class Organisation(Entity):
    __tablename__='organisations'
    name: Mapped[str] = C(String(150), unique=True)
    region: Mapped[str] = C(String(80))
    kind: Mapped[str] = C(String(30), default='internal')

class PersonIdentity(Entity):
    __tablename__='persons'
    name: Mapped[str] = C(String(120))
    username: Mapped[str] = C(String(80), unique=True)
    password_hash: Mapped[str] = C(String(250))
    organisation_id: Mapped[int] = C(ForeignKey('organisations.id'))
    role: Mapped[str] = C(String(50))
    active: Mapped[bool] = C(Boolean, default=True)

class Project(Entity):
    __tablename__='projects'
    name: Mapped[str] = C(String(150))
    client: Mapped[str] = C(String(150))
    description: Mapped[str] = C(Text)
    restricted: Mapped[bool] = C(Boolean, default=False)
    required_skill: Mapped[str] = C(String(100))
    min_experience: Mapped[int] = C(default=2)
    decisions: Mapped[str] = C(Text, default='[]')

class ProjectMembership(Entity):
    __tablename__='memberships'
    __table_args__=(UniqueConstraint('person_id','project_id'),)
    person_id: Mapped[int] = C(ForeignKey('persons.id'))
    project_id: Mapped[int] = C(ForeignKey('projects.id'))
    role: Mapped[str] = C(String(50))
    active: Mapped[bool] = C(Boolean, default=True)

class AccessGrant(Entity):
    __tablename__='access_grants'
    person_id: Mapped[int] = C(ForeignKey('persons.id'))
    project_id: Mapped[int] = C(ForeignKey('projects.id'))
    permission: Mapped[str] = C(String(40), default='read')
    valid_from: Mapped[str] = C(String(30))
    valid_until: Mapped[str] = C(String(30))
    active: Mapped[bool] = C(Boolean, default=True)
