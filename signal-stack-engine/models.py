from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from database import Base

class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    url = Column(String)
    industry = Column(String, nullable=True)
    initial_profile = Column(Text, nullable=True)

    sources = relationship("Source", back_populates="company", cascade="all, delete-orphan")
    briefs = relationship("Brief", back_populates="company", cascade="all, delete-orphan")
    interview_sessions = relationship("InterviewSession", back_populates="company", cascade="all, delete-orphan")

class Source(Base):
    __tablename__ = "sources"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"))
    category = Column(String)
    source_url = Column(String)
    reason = Column(Text)
    credibility_score = Column(Float, default=0.95)
    is_active = Column(Boolean, default=True)

    company = relationship("Company", back_populates="sources")
    signals = relationship("Signal", back_populates="source", cascade="all, delete-orphan")

class Signal(Base):
    __tablename__ = "signals"

    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("sources.id"))
    title = Column(String)
    content_snippet = Column(Text)
    url = Column(String)
    verification_status = Column(String, default="Verified")
    impact = Column(String, default="High")
    urgency = Column(String, default="Medium")

    source = relationship("Source", back_populates="signals")

class Brief(Base):
    __tablename__ = "briefs"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"))
    week_date = Column(String)
    brief_content = Column(Text)

    company = relationship("Company", back_populates="briefs")

class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"))
    question_index = Column(Integer)
    question_text = Column(Text)
    user_answer = Column(Text, nullable=True)

    company = relationship("Company", back_populates="interview_sessions")