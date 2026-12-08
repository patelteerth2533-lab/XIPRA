from typing import Dict, List, Optional
from pydantic import BaseModel, Field, field_validator
import re


def _strip_internal_tags(value: str) -> str:
    if not value:
        return value
    cleaned = re.sub(r"\[(?:Hindi|Gujarati|Hinglish|English|EASY|MEDIUM|HARD|EXPERT)[^\]]*\]\s*", "", value, flags=re.IGNORECASE)
    return cleaned.strip()


class LocalizedBlockSchema(BaseModel):
    question_explanation: str = ""
    simple_answer: str = ""
    real_life_example: str = ""
    important_points: List[str] = Field(default_factory=list)


class GeneratedQuestionSchema(BaseModel):
    title: str = Field(min_length=6)
    question_explanation: str = Field(min_length=8)
    simple_answer: str = Field(min_length=12)
    interview_answer_en: str = Field(min_length=12)
    detailed_answer: str = Field(default="")
    simple_explanation: str = Field(default="")
    technical_explanation: str = Field(default="")
    real_world_example: str = Field(min_length=8)
    practical_example: str = Field(default="")
    code_example: Optional[str] = None
    common_mistakes: str = Field(default="")
    interview_tips: str = Field(default="")
    important_points: List[str] = Field(default_factory=list)
    related_topics: List[str] = Field(default_factory=list)
    related_skills: List[str] = Field(default_factory=list)
    technology: str = Field(default="")
    topic: str = Field(default="")
    localized_content: Dict[str, LocalizedBlockSchema] = Field(default_factory=dict)
    mcq_options: Optional[List[dict]] = None

    @field_validator(
        "title",
        "question_explanation",
        "simple_answer",
        "interview_answer_en",
        "detailed_answer",
        "real_world_example",
        mode="before",
    )
    @classmethod
    def clean_text(cls, v):
        if isinstance(v, str):
            return _strip_internal_tags(v)
        return v


class GeneratedQuestionBatchSchema(BaseModel):
    questions: List[GeneratedQuestionSchema]


class ResumeAnalysisSchema(BaseModel):
    extracted_name: str = ""
    education: List[str] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    technical_skills: List[str] = Field(default_factory=list)
    work_experience: List[str] = Field(default_factory=list)
    projects: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    suggested_roles: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    improvement_suggestions: List[str] = Field(default_factory=list)


class WrittenAnswerEvaluationSchema(BaseModel):
    accuracy_score: float = Field(ge=0, le=10)
    technical_correctness_score: float = Field(ge=0, le=10)
    completeness_score: float = Field(ge=0, le=10)
    relevance_score: float = Field(ge=0, le=10)
    clarity_score: float = Field(ge=0, le=10)
    practical_understanding_score: float = Field(ge=0, le=10)
    overall_score: float = Field(ge=0, le=10)
    factual_vs_style_notes: str
    feedback: str
    suggested_improvements: List[str] = Field(default_factory=list)
    better_sample_answer: str
