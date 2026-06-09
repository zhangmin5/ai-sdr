from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import date

from app.database import get_db
from app.models.team import Team, TeamMember, TeamPlan, TeamMemberRole
from app.schemas.team import (
    TeamCreate, TeamUpdate, TeamResponse, TeamDetailResponse,
    TeamMemberCreate, TeamMemberUpdate, TeamMemberResponse, TeamUsageResponse,
)
from app.models.lead import Lead

router = APIRouter()


@router.post("/", response_model=TeamResponse)
def create_team(data: TeamCreate, db: Session = Depends(get_db)):
    existing = db.query(Team).filter(Team.slug == data.slug).first()
    if existing:
        raise HTTPException(status_code=400, detail="Team slug already exists")
    team = Team(
        name=data.name,
        slug=data.slug,
        plan=TeamPlan(data.plan),
        max_members=data.max_members,
        max_leads=data.max_leads,
    )
    db.add(team)
    db.commit()
    db.refresh(team)
    return team


@router.get("/", response_model=list[TeamResponse])
def list_teams(db: Session = Depends(get_db)):
    return db.query(Team).order_by(Team.id.desc()).all()


@router.get("/{team_id}", response_model=TeamDetailResponse)
def get_team(team_id: int, db: Session = Depends(get_db)):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    return team


@router.put("/{team_id}", response_model=TeamResponse)
def update_team(team_id: int, data: TeamUpdate, db: Session = Depends(get_db)):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    update_data = data.model_dump(exclude_unset=True)
    if "slug" in update_data and update_data["slug"] != team.slug:
        existing = db.query(Team).filter(Team.slug == update_data["slug"]).first()
        if existing:
            raise HTTPException(status_code=400, detail="Team slug already exists")
    for key, value in update_data.items():
        if key == "plan":
            value = TeamPlan(value)
        setattr(team, key, value)
    db.commit()
    db.refresh(team)
    return team


@router.delete("/{team_id}")
def delete_team(team_id: int, db: Session = Depends(get_db)):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    db.delete(team)
    db.commit()
    return {"ok": True}


@router.post("/{team_id}/members", response_model=TeamMemberResponse)
def add_team_member(team_id: int, data: TeamMemberCreate, db: Session = Depends(get_db)):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    # Check member limit
    current_count = db.query(TeamMember).filter(TeamMember.team_id == team_id).count()
    if current_count >= team.max_members:
        raise HTTPException(status_code=400, detail="Team member limit reached")
    member = TeamMember(
        team_id=team_id,
        user_name=data.user_name,
        email=data.email,
        role=TeamMemberRole(data.role),
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


@router.get("/{team_id}/members", response_model=list[TeamMemberResponse])
def list_team_members(team_id: int, db: Session = Depends(get_db)):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    return db.query(TeamMember).filter(TeamMember.team_id == team_id).all()


@router.delete("/{team_id}/members/{member_id}")
def remove_team_member(team_id: int, member_id: int, db: Session = Depends(get_db)):
    member = db.query(TeamMember).filter(
        TeamMember.id == member_id, TeamMember.team_id == team_id
    ).first()
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found")
    db.delete(member)
    db.commit()
    return {"ok": True}


@router.put("/{team_id}/members/{member_id}", response_model=TeamMemberResponse)
def update_team_member(
    team_id: int, member_id: int, data: TeamMemberUpdate, db: Session = Depends(get_db)
):
    member = db.query(TeamMember).filter(
        TeamMember.id == member_id, TeamMember.team_id == team_id
    ).first()
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if key == "role":
            value = TeamMemberRole(value)
        setattr(member, key, value)
    db.commit()
    db.refresh(member)
    return member


@router.get("/{team_id}/usage", response_model=TeamUsageResponse)
def get_team_usage(team_id: int, db: Session = Depends(get_db)):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    member_count = db.query(TeamMember).filter(TeamMember.team_id == team_id).count()
    lead_count = db.query(Lead).count()
    return TeamUsageResponse(
        member_count=member_count,
        max_members=team.max_members,
        lead_count=lead_count,
        max_leads=team.max_leads,
    )
