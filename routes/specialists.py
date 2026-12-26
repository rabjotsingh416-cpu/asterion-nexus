from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select
from models import *
from services.security import db_session,current_user,require,check_access,can_access
from services.common import get,rows,audit,lock
from services.eligibility import eligibility,timestamp
router=APIRouter(prefix='/api',tags=['Specialist Management'])
@router.get('/specialists')
def directory(q:str='',db=Depends(db_session),user=Depends(current_user)):
    require(user,'manager','specialist','steward','lead')
    out=[]
    for s in rows(db,SpecialistProfile):
        p=get(db,PersonIdentity,s.person_id)
        if not p.active or q.lower() not in (p.name+' '+s.skills).lower(): continue
        out.append({**s.as_dict(),'name':p.name,'certifications':[c.as_dict() for c in db.scalars(select(Certification).where(Certification.specialist_id==s.id))]})
    return out
@router.post('/specialists/{sid}/eligibility')
def verify(sid:int,data:dict,db=Depends(db_session),user=Depends(current_user)):
    require(user,'manager'); pid=int(data['project_id']); check_access(db,user,pid,True)
    return eligibility(db,sid,pid,timestamp(data.get('starts_at')),timestamp(data.get('ends_at')))
@router.get('/reservations')
def reservations(db=Depends(db_session),user=Depends(current_user)):
    return [r.as_dict() for r in rows(db,Reservation) if can_access(db,user,r.project_id)]
@router.post('/reservations')
def reserve(data:dict,db=Depends(db_session),user=Depends(current_user)):
    require(user,'manager'); lock(db); pid=int(data['project_id']); sid=int(data['specialist_id']); check_access(db,user,pid,True)
    start=timestamp(data.get('starts_at')); end=timestamp(data.get('ends_at')); check=eligibility(db,sid,pid,start,end)
    if not check['eligible']: raise HTTPException(409,check['reasons'])
    r=Reservation(specialist_id=sid,project_id=pid,requested_by=user.id,starts_at=start,ends_at=end); db.add(r); audit(db,user,'reservation.confirmed',r,pid); db.commit(); return r.as_dict()
@router.post('/reservations/{rid}/cancel')
def cancel(rid:int,db=Depends(db_session),user=Depends(current_user)):
    require(user,'manager'); r=get(db,Reservation,rid); check_access(db,user,r.project_id,True); r.status='cancelled'; audit(db,user,'reservation.cancelled',r,r.project_id); db.commit(); return r.as_dict()
