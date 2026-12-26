import json,hashlib
from fastapi import HTTPException
from sqlalchemy import select
from models import *
from .security import check_access
from .common import get,audit
from .integration import hr_status

def revise(db,user,inspection,findings,evidence):
    if not findings.strip(): raise HTTPException(422,'Inspection findings required')
    inspection.current_revision+=1; inspection.status='pending_signature'
    rev=InspectionRevision(inspection_id=inspection.id,number=inspection.current_revision,findings=findings,evidence=evidence,author_id=user.id); db.add(rev); audit(db,user,'inspection.revised',rev,inspection.project_id); return rev

def new_inspection(db,user,data):
    pid=int(data['project_id']); check_access(db,user,pid,True)
    reservation=get(db,Reservation,int(data['reservation_id'])); spec=get(db,SpecialistProfile,reservation.specialist_id)
    if reservation.project_id!=pid or reservation.status!='confirmed' or spec.person_id!=user.id: raise HTTPException(403,'Active assignment required')
    if not hr_status(db,user.id)['active']: raise HTTPException(403,'Inactive employment')
    project=get(db,Project,pid)
    cert=db.scalar(select(Certification).where(Certification.specialist_id==spec.id,Certification.qualification==project.required_skill,Certification.active==True,Certification.valid_until>=now()))
    acceptance=db.scalar(select(ClientAcceptance).where(ClientAcceptance.specialist_id==spec.id,ClientAcceptance.project_id==pid,ClientAcceptance.approved==True,ClientAcceptance.valid_until>=now()))
    if not cert or not acceptance: raise HTTPException(409,'Current certification and client acceptance required')
    v=get(db,DocumentVersion,int(data['version_id'])); var=get(db,ResourceVariant,v.variant_id); r=get(db,KnowledgeResource,var.resource_id)
    from routes.knowledge import visible
    if not visible(db,user,r) or (r.project_id is not None and r.project_id!=pid): raise HTTPException(403,'Guidance access denied')
    authorised=db.scalar(select(ExceptionAuthorisation).where(ExceptionAuthorisation.version_id==v.id,ExceptionAuthorisation.status=='authorised',ExceptionAuthorisation.expires_at>=now()))
    if v.status!='approved' and not authorised: raise HTTPException(409,'Guidance is no longer approved; review required')
    if not str(data.get('title','')).strip(): raise HTTPException(422,'Title required')
    i=Inspection(project_id=pid,specialist_id=spec.id,reservation_id=reservation.id,version_id=v.id,title=str(data['title']),current_revision=0); db.add(i); db.flush(); revise(db,user,i,str(data.get('findings','')),str(data.get('evidence',''))); return i

def sync(db,user,data):
    sid=str(data.get('submission_id','')).strip()
    if not sid or len(sid)>100: raise HTTPException(422,'Unique submission ID required')
    old=db.scalar(select(OfflineSubmission).where(OfflineSubmission.submission_id==sid))
    payload=json.dumps(data,sort_keys=True)
    if old:
        if old.person_id!=user.id or old.payload!=payload: raise HTTPException(409,'Submission ID already used with different data')
        return {'status':'duplicate','original_status':old.status,'inspection_id':old.inspection_id}
    pid=int(data['project_id']); check_access(db,user,pid,True)
    i=get(db,Inspection,int(data['inspection_id'])) if data.get('inspection_id') else None
    if i and (i.project_id!=pid or get(db,SpecialistProfile,i.specialist_id).person_id!=user.id): raise HTTPException(403,'Inspection access denied')
    sub=OfflineSubmission(submission_id=sid,person_id=user.id,inspection_id=i.id if i else None,base_revision=int(data.get('base_revision',0)),payload=payload); db.add(sub); db.flush()
    if i and i.current_revision!=sub.base_revision:
        sub.status='conflict'; c=SyncConflict(submission_id=sub.id,server_revision=i.current_revision,reason='Stale base revision'); db.add(c); audit(db,user,'sync.conflict',c,pid); return {'status':'conflict','conflict_id':c.id}
    if i: revise(db,user,i,str(data.get('findings','')),str(data.get('evidence','')))
    else: i=new_inspection(db,user,data)
    sub.inspection_id=i.id; sub.status='accepted'; audit(db,user,'sync.accepted',sub,pid); return {'status':'accepted','inspection_id':i.id}

def sign(db,user,inspection,signature):
    if not signature.strip(): raise HTTPException(422,'Signature required')
    rev=db.scalar(select(InspectionRevision).where(InspectionRevision.inspection_id==inspection.id,InspectionRevision.number==inspection.current_revision))
    if db.scalar(select(SignedInspectionSnapshot).where(SignedInspectionSnapshot.revision_id==rev.id)): raise HTTPException(409,'Revision already signed')
    snapshot=json.dumps({'inspection':inspection.as_dict(),'revision':rev.as_dict(),'signature':signature,'signer':user.id},sort_keys=True)
    s=SignedInspectionSnapshot(revision_id=rev.id,signer_id=user.id,signature=signature,snapshot=snapshot,digest=hashlib.sha256(snapshot.encode()).hexdigest()); db.add(s); inspection.status='signed'; audit(db,user,'inspection.signed',s,inspection.project_id); return s
