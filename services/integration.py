"""Simulated corporate adapters. Local records are the authoritative demo sources."""
from sqlalchemy import select
from models import PersonIdentity, ProjectMembership, ClientAcceptance
from .security import can_access

def hr_status(db, person_id):
    person=db.get(PersonIdentity,person_id)
    return {'source':'HR (simulated)','active':bool(person and person.active)}

def project_status(db,user,project_id):
    return {'source':'Project Management (simulated)','authorised':can_access(db,user,project_id)}

def client_status(db,specialist_id,project_id,until):
    found=db.scalar(select(ClientAcceptance).where(ClientAcceptance.specialist_id==specialist_id,ClientAcceptance.project_id==project_id,ClientAcceptance.approved==True,ClientAcceptance.valid_until>=until))
    return {'source':'Client Authorisation (simulated)','accepted':bool(found)}
