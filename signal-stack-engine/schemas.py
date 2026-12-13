from pydantic import BaseModel
from typing import Optional

class CompanyCreate(BaseModel):
    name: str
    url: str

class QuestionResponse(BaseModel):
    company_id: int
    question_index: int
    user_answer: str