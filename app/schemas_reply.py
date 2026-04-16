from typing import Optional, List
from pydantic import BaseModel


# ── Incoming Facebook Webhook raw comment event ───────────
class FacebookCommentEntry(BaseModel):
    page_id: str
    post_id: str
    comment_id: str
    comment_text: str
    commenter_name: str
    commenter_id: Optional[str] = None


# ── Sub-schemas for AI payload ────────────────────────────
class QuestionAnswer(BaseModel):
    question: str
    answer: str


class PageInfoPayload(BaseModel):
    page_id: str
    page_name: str
    pageDescription: Optional[str] = ""
    pageAbout: Optional[str] = ""
    pageCategory: Optional[str] = ""
    page_phone: Optional[str] = ""
    website: Optional[str] = ""
    address: Optional[str] = ""
    payment_method: Optional[str] = ""
    additional_info: Optional[str] = ""
    question_answer: List[QuestionAnswer] = []


class PostInfoPayload(BaseModel):
    post_id: str
    post_content: Optional[str] = ""
    code: int = 200
    isImageOrVideo: str = "false"
    photos: List[str] = []
    payment_method: Optional[str] = ""
    additional_info: Optional[str] = ""
    question_answer: List[QuestionAnswer] = []


class CommentInfoPayload(BaseModel):
    comment_id: str
    comment_text: str
    commenter_name: str


class AIRequestData(BaseModel):
    page_info: PageInfoPayload
    post_info: PostInfoPayload
    comment_info: CommentInfoPayload


# Final payload sent to the AI bot API
class AIRequestPayload(BaseModel):
    data: AIRequestData


# Response expected back from the AI bot API
class AIReplyResponse(BaseModel):
    reply: str
    code: Optional[int] = 200
