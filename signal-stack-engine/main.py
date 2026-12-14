import os
from datetime import date
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session
from google import genai
from database import engine, Base, get_db
import models

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Signal Stack Engine")

# Add CORS Middleware to allow Next.js frontend requests
origins = [
    "https://ai-signal-stack-engine.vercel.app",
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Gemini client (automatically reads GEMINI_API_KEY from environment)
client = genai.Client()


# Inline Pydantic Schemas
class CompanySetupRequest(BaseModel):
    name: str
    url: str


class InterviewAnswerRequest(BaseModel):
    company_id: int
    question_index: int
    user_answer: str


@app.post("/api/company/setup")
def setup_company(payload: CompanySetupRequest, db: Session = Depends(get_db)):
    industry = "SaaS / Technology"
    if "university" in payload.name.lower() or "edu" in payload.url.lower():
        industry = "EdTech / Admissions"

    company = models.Company(name=payload.name, url=payload.url, industry=industry)
    db.add(company)
    db.commit()
    db.refresh(company)

    return {
        "message": "Company registered successfully!",
        "company_id": company.id,
        "name": company.name,
        "industry": company.industry,
    }


@app.post("/api/interview/answer")
def submit_interview_answer(payload: InterviewAnswerRequest, db: Session = Depends(get_db)):
    company = db.query(models.Company).filter(models.Company.id == payload.company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    if "EdTech" in company.industry:
        questions = [
            "What is your primary value proposition for students and applicants?",
            "What are your highest-value student customer segments and demographic targets?",
            "What are the major pain points students face when applying through your platform?",
            "Why do students choose your platform over traditional consultants?",
            "Who are your main competitors in the study-abroad or admissions market?",
            "What macro policy or regulatory shifts impact your student pipeline?",
            "What are your primary growth and expansion goals for the next 6-12 months?",
            "Are there internal operational bottlenecks slowing down your lead conversions?",
            "How do you currently track customer satisfaction and counselor performance?",
            "What early warning signals do you need most from a market intelligence system?",
        ]
    else:
        questions = [
            "What is your core software product and primary value proposition?",
            "What are your target customer segments (SMB, Mid-Market, Enterprise)?",
            "What are the primary workflow pain points your software solves?",
            "Why do enterprise buyers choose your platform over alternatives?",
            "Who are your primary competitors in the SaaS market?",
            "What macro technology or security trends impact your product roadmap?",
            "What are your main ARR and customer acquisition goals for this year?",
            "Do you face internal engineering or customer onboarding bottlenecks?",
            "How do you track product usage, churn risk, and customer health?",
            "What critical market alerts do you need from an intelligence platform?",
        ]

    if payload.question_index < 0 or payload.question_index >= len(questions):
        raise HTTPException(status_code=400, detail="Invalid question index.")

    current_question_text = questions[payload.question_index]

    session_record = (
        db.query(models.InterviewSession)
        .filter(
            models.InterviewSession.company_id == company.id,
            models.InterviewSession.question_index == payload.question_index,
        )
        .first()
    )

    if session_record:
        session_record.user_answer = payload.user_answer
    else:
        session_record = models.InterviewSession(
            company_id=company.id,
            question_index=payload.question_index,
            question_text=current_question_text,
            user_answer=payload.user_answer,
        )
        db.add(session_record)

    db.commit()

    next_index = payload.question_index + 1
    if next_index < len(questions):
        return {
            "message": f"Answer recorded for question {payload.question_index}.",
            "completed": False,
            "next_question_index": next_index,
            "next_question": questions[next_index],
        }
    else:
        return {
            "message": "Interview sequence completed successfully!",
            "completed": True,
            "next_question_index": None,
            "next_question": None,
        }


@app.post("/api/signal-stack/generate/{company_id}")
def generate_signal_stack(company_id: int, db: Session = Depends(get_db)):
    company = db.query(models.Company).filter(models.Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    default_sources = [
        {"category": "Customer", "name": f"{company.name} User Reviews", "url": f"{company.url}/reviews"},
        {"category": "Competitor", "name": "Market Competitor Tracker", "url": "https://competitor-tracker.example.com"},
        {"category": "Market", "name": "Industry Regulatory Feed", "url": "https://regulatory-news.example.com"},
        {"category": "Internal", "name": "Internal CRM Analytics", "url": "https://internal-metrics.example.com"},
    ]

    for src in default_sources:
        existing = (
            db.query(models.Source)
            .filter(models.Source.company_id == company.id, models.Source.category == src["category"])
            .first()
        )
        if not existing:
            new_source = models.Source(
                company_id=company.id,
                category=src["category"],
                name=src["name"],
                url=src["url"],
            )
            db.add(new_source)

    db.commit()
    return {
        "message": f"Signal stack successfully generated for {company.name} ({company.industry})",
        "new_sources_added": 4,
    }


@app.post("/api/crawl-and-analyze/{company_id}")
def crawl_and_analyze(company_id: int, db: Session = Depends(get_db)):
    sources = db.query(models.Source).filter(models.Source.company_id == company_id).all()
    if not sources:
        raise HTTPException(status_code=404, detail="No sources found. Generate signal stack first.")

    for source in sources:
        existing_signal = db.query(models.Signal).filter(models.Signal.source_id == source.id).first()
        if not existing_signal:
            signal = models.Signal(
                source_id=source.id,
                title=f"Sample Signal from {source.category}",
                content_snippet=f"Analyzed latest data feed from {source.name} with key strategic metrics.",
                impact="High",
                urgency="Medium",
            )
            db.add(signal)

    db.commit()
    return {"message": "Crawl and multi-source analysis complete!", "signals_extracted": len(sources)}


@app.post("/api/brief/generate/{company_id}")
def generate_brief(company_id: int, db: Session = Depends(get_db)):
    company = db.query(models.Company).filter(models.Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    # 1. Fetch all recorded interview Q&As ordered by index
    sessions = (
        db.query(models.InterviewSession)
        .filter(models.InterviewSession.company_id == company.id)
        .order_by(models.InterviewSession.question_index)
        .all()
    )
    interview_context = "\n".join(
        [
            f"Q{s.question_index + 1}: {s.question_text}\nAnswer: {s.user_answer or 'Not answered'}"
            for s in sessions
        ]
    )

    # 2. Fetch extracted signals for this company
    signals = (
        db.query(models.Signal)
        .join(models.Source)
        .filter(models.Source.company_id == company.id)
        .all()
    )
    signals_context = "\n".join(
        [
            f"- [{sig.source.category}] {sig.title}: {sig.content_snippet} (Impact: {sig.impact}, Urgency: {sig.urgency})"
            for sig in signals
        ]
    )

    # 3. Construct the structured prompt for Gemini
    prompt = f"""
You are a senior strategic intelligence analyst preparing a 10-Part Monday Morning Executive Brief for {company.name} ({company.url}).
Detected Industry: {company.industry}

Use the following stakeholder interview answers and extracted market signals to write a sharp, concrete, executive-ready brief. Directly reference specific pain points, competitors, metrics, and priorities mentioned in the answers.

### STAKEHOLDER INTERVIEW TRANSCRIPT:
{interview_context if interview_context else "No interview responses recorded yet."}

### EXTRACTED SIGNAL STACK ALERTS:
{signals_context if signals_context else "No signals extracted yet."}

### REQUIRED OUTPUT FORMAT (10 SECTIONS):
1. Executive Summary
2. Customer Signals
3. Competitor Intelligence
4. Market & Regulatory Intelligence
5. Internal & Operational Intelligence
6. Strategic Opportunities Identified
7. Key Risks & Threats
8. Recommended Tactical Actions (This Week)
9. Leading Indicators to Watch (Next Quarter)
10. Source & Interview Confidence Appendix
"""

    candidate_models = ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.8-flash"]
    brief_text = None
    used_model = None
    last_error = None

    for model_name in candidate_models:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            brief_text = response.text
            used_model = model_name
            break
        except Exception as e:
            last_error = str(e)
            continue

    if not brief_text:
        raise HTTPException(
            status_code=500,
            detail=f"LLM synthesis failed across all fallback models: {last_error}",
        )

    # 4. Save the synthesized brief to SQLite
    brief = models.Brief(
        company_id=company.id,
        week_date=date.today().isoformat(),
        brief_content=brief_text,
    )
    db.add(brief)
    db.commit()
    db.refresh(brief)

    return {
        "message": "Live LLM executive brief generated successfully!",
        "model_used": used_model,
        "company": company.name,
        "industry": company.industry,
        "interview_responses_used": len([s for s in sessions if s.user_answer]),
        "brief_content": brief_text,
    }