from pydantic import BaseModel
from typing import Optional

class HistoryItemBase(BaseModel):
    era: str
    category: str  # 정치, 경제, 사회, 문화·사상 등
    title: str
    summary: str
    source_url: Optional[str] = None
    exam_url: Optional[str] = None

class HistoryItem(HistoryItemBase):
    id: int

    class Config:
        from_attributes = True

class StudyNoteCreate(BaseModel):
    item_id: int
    note_content: str

class StudyNote(StudyNoteCreate):
    id: int

    class Config:
        from_attributes = True

from pydantic import Field
class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    keyword: str = Field(min_length=1, max_length=100)
    choice: str = Field(pattern="^[12]$")
    
class ExamScheduleRequest(BaseModel):
    exam_round: str      # 예: "제77회"
    apply_period: str    # 예: "2026.01.06 ~ 01.13"
    exam_date: str       # 예: "2026.02.07 (토)"
    result_date: str     # 예: "2026.02.20"
    grade: str           # 예: "심화·기본"


