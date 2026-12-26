from fastapi import HTTPException
from sqlalchemy import select, text
from models import AuditEvent, AuditReference

def get(db,cls,id):
    obj=db.get(cls,id)
    if obj is None: raise HTTPException(404,'Record not found')
    return obj

def audit(db,user,action,obj,project_id=None,detail=''):
    db.flush()
    ev=AuditEvent(actor_id=user.id,action=action,detail=detail,project_id=project_id)
    db.add(ev); db.flush()
    db.add(AuditReference(event_id=ev.id,entity_type=type(obj).__name__,entity_id=obj.id))

def lock(db):
    # SQLite serialises writers; roll back the read transaction before acquiring lock.
    # No uncommitted business writes should precede this call.
    if db.bind.dialect.name=='sqlite':
        db.rollback(); db.execute(text('BEGIN IMMEDIATE'))

def rows(db,cls): return db.scalars(select(cls)).all()
