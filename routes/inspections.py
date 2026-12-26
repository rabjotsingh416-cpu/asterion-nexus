import json
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select
from models import *
from services.security import db_session,current_user,require,can_access,check_access
from services.common import get,rows,audit,lock
from services.synchronisation import new_inspection,revise,sync,sign
router=APIRouter(prefix='/api',tags=['Field Operations'])
@router.get('/inspections')
def list_inspections(db=Depends(db_session),user=Depends(current_user)):
    return [i.as_dict() for i in rows(db,Inspection) if can_access(db,user,i.project_id)]
@router.get('/inspections/{iid}')
def detail(iid:int,db=Depends(db_session),user=Depends(current_user)):
    i=get(db,Inspection,iid); check_access(db,user,i.project_id); rs=[]
    for rev in db.scalars(select(InspectionRevision).where(InspectionRevision.inspection_id==iid).order_by(InspectionRevision.number)):
        s=db.scalar(select(SignedInspectionSnapshot).where(SignedInspectionSnapshot.revision_id==rev.id)); rs.append({**rev.as_dict(),'signed_snapshot':s.as_dict() if s else None})
    return {**i.as_dict(),'revisions':rs}
@router.post('/inspections')
def create(data:dict,db=Depends(db_session),user=Depends(current_user)):
    require(user,'specialist'); lock(db); i=new_inspection(db,user,data); db.commit(); return i.as_dict()
@router.post('/inspections/{iid}/revise')
def update(iid:int,data:dict,db=Depends(db_session),user=Depends(current_user)):
    require(user,'specialist','manager'); lock(db); i=get(db,Inspection,iid); check_access(db,user,i.project_id,True)
    if user.role=='specialist' and get(db,SpecialistProfile,i.specialist_id).person_id!=user.id: raise HTTPException(403,'Not your assignment')
    if int(data.get('base_revision',-1))!=i.current_revision: raise HTTPException(409,'Revision has changed')
    rev=revise(db,user,i,str(data.get('findings','')),str(data.get('evidence',''))); db.commit(); return rev.as_dict()
@router.post('/inspections/{iid}/sign')
def signature(iid:int,data:dict,db=Depends(db_session),user=Depends(current_user)):
    require(user,'client'); lock(db); i=get(db,Inspection,iid); check_access(db,user,i.project_id,True)
    if int(data.get('base_revision',-1))!=i.current_revision: raise HTTPException(409,'Review latest revision before signing')
    s=sign(db,user,i,str(data.get('signature',''))); db.commit(); return s.as_dict()
@router.post('/sync')
def synchronise(data:dict,db=Depends(db_session),user=Depends(current_user)):
    require(user,'specialist'); lock(db); result=sync(db,user,data); db.commit(); return result
@router.get('/sync/conflicts')
def conflicts(db=Depends(db_session),user=Depends(current_user)):
    result=[]
    for c in rows(db,SyncConflict):
        s=get(db,OfflineSubmission,c.submission_id); p=json.loads(s.payload)
        if can_access(db,user,p['project_id']) and (user.role=='manager' or s.person_id==user.id): result.append({**c.as_dict(),'payload':p})
    return result
@router.post('/sync/conflicts/{cid}/resolve')
def resolve(cid:int,data:dict,db=Depends(db_session),user=Depends(current_user)):
    require(user,'manager'); lock(db); c=get(db,SyncConflict,cid); s=get(db,OfflineSubmission,c.submission_id); i=get(db,Inspection,s.inspection_id); check_access(db,user,i.project_id,True)
    if c.status!='open': raise HTTPException(409,'Already resolved')
    resolution=str(data.get('resolution','')).strip()
    if not resolution: raise HTTPException(422,'Resolution note required')
    if data.get('findings'): revise(db,user,i,str(data['findings']),str(data.get('evidence','')))
    c.status='resolved'; c.resolution=resolution; s.status='resolved'; audit(db,user,'sync.resolved',c,i.project_id); db.commit(); return c.as_dict()
