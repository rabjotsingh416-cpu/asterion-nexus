from datetime import datetime, timezone
from sqlalchemy import select
from models import Certification, AvailabilitySlot, Reservation, Project, SpecialistProfile, now
from .common import get
from .integration import hr_status, client_status
from fastapi import HTTPException

def timestamp(value):
    try:
        d=datetime.fromisoformat(value)
        if d.tzinfo: d=d.astimezone(timezone.utc).replace(tzinfo=None)
        return d.isoformat(timespec='seconds')
    except (ValueError,TypeError): raise HTTPException(422,'Use valid ISO date and time values')

def eligibility(db,specialist_id,project_id,start,end,exclude=None):
    spec=get(db,SpecialistProfile,specialist_id); project=get(db,Project,project_id)
    reasons=[]
    if start>=end or start<now(): reasons.append('Booking must be a future, positive interval')
    if not hr_status(db,spec.person_id)['active']: reasons.append('Inactive employment')
    if project.required_skill.lower() not in spec.skills.lower() or spec.experience_years<project.min_experience: reasons.append('Insufficient required skill or experience')
    cert=db.scalar(select(Certification).where(Certification.specialist_id==spec.id,Certification.active==True,Certification.qualification==project.required_skill,Certification.valid_from<=start,Certification.valid_until>=end))
    if not cert: reasons.append('Certification does not cover the assignment')
    if not client_status(db,spec.id,project.id,end)['accepted']: reasons.append('Client acceptance missing or expired')
    available=db.scalar(select(AvailabilitySlot).where(AvailabilitySlot.specialist_id==spec.id,AvailabilitySlot.starts_at<=start,AvailabilitySlot.ends_at>=end))
    if not available: reasons.append('Outside specialist availability')
    q=select(Reservation).where(Reservation.specialist_id==spec.id,Reservation.status=='confirmed',Reservation.starts_at<end,Reservation.ends_at>start)
    if exclude: q=q.where(Reservation.id!=exclude)
    if db.scalar(q): reasons.append('Overlapping confirmed reservation')
    return {'eligible':not reasons,'reasons':reasons}
