from fastapi import APIRouter,Depends
from sqlalchemy import select
from models import *
from services.security import db_session,current_user,can_access,require
from services.common import rows
from routes.knowledge import visible
router=APIRouter(prefix='/api',tags=['Audit and Reporting'])
@router.get('/audit')
def history(db=Depends(db_session),user=Depends(current_user)):
    require(user,'steward','manager','lead','specialist')
    return [{**e.as_dict(),'references':[r.as_dict() for r in db.scalars(select(AuditReference).where(AuditReference.event_id==e.id))]} for e in db.scalars(select(AuditEvent).order_by(AuditEvent.id.desc())) if (e.project_id is not None and can_access(db,user,e.project_id)) or (e.project_id is None and user.role in ('steward','lead'))]
@router.get('/dashboard')
def dashboard(db=Depends(db_session),user=Depends(current_user)):
    pids={p.id for p in rows(db,Project) if can_access(db,user,p.id)}
    return {'resources':sum(visible(db,user,r) for r in rows(db,KnowledgeResource)),'projects':len(pids),'reservations':sum(r.project_id in pids and r.status=='confirmed' for r in rows(db,Reservation)),'inspections':sum(i.project_id in pids for i in rows(db,Inspection))}
