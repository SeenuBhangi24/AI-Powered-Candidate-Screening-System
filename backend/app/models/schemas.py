from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime

class CandidateCreate(BaseModel):
    name: str
    email: str
    phone: str
    skills: List[str]
    primary_stack: str
    experience_level: str
    domain_exposure: List[str]
    resume_path: Optional[str] = None

class CandidateResponse(BaseModel):
    id: str = Field(..., alias="_id")
    name: str
    email: str
    phone: str
    skills: List[str]
    primary_stack: str
    experience_level: str
    domain_exposure: List[str]
    resume_path: Optional[str] = None
    created_at: datetime

    class Config:
        populate_by_name = True

class StartSessionRequest(BaseModel):
    candidate_id: str
    target_role: str

class QuestionMetadata(BaseModel):
    topic: str
    difficulty_level: str
    expected_concepts: List[str]
    retrieved_source_chunk: str
    similarity_score: float
    reference_book: str
    chapter: Optional[str] = None
    page_number: Optional[int] = None

class QuestionResponse(BaseModel):
    question_id: str
    content: str
    metadata: QuestionMetadata
    question_index: int
    total_questions: int

class SubmitAnswerRequest(BaseModel):
    session_id: str
    answer: str

class AnswerFeedback(BaseModel):
    score: int = Field(..., description="Score from 1 to 10")
    feedback: str
    missing_concepts: List[str]
    concepts_covered: List[str]

class AnswerSubmissionResponse(BaseModel):
    feedback: AnswerFeedback
    next_question: Optional[QuestionResponse] = None
    is_completed: bool

class SkillRating(BaseModel):
    skill: str
    rating: int = Field(..., description="Rating out of 100")

class TopicCoverage(BaseModel):
    topic: str
    covered: bool

class InterviewSummary(BaseModel):
    overall_score: int = Field(..., description="Overall interview score out of 100")
    readiness_level: str = Field(..., description="Ready, Needs Improvement, Not Ready")
    strengths: List[str]
    weaknesses: List[str]
    skills_analysis: List[SkillRating]
    topic_coverage: List[TopicCoverage]
    confidence_level: int = Field(..., description="Confidence percentage out of 100")
    learning_recommendations: List[str]
    timeline: List[Dict[str, Any]]

class InterviewReportResponse(BaseModel):
    session_id: str
    candidate: CandidateCreate
    target_role: str
    summary: InterviewSummary
    transcript: List[Dict[str, Any]]
    created_at: datetime
