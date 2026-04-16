"""
ReplyService
============
Orchestrates the full comment-reply flow:

1. Receive Facebook comment event (page_id, post_id, comment_id, text, name)
2. Fetch Page record from Oracle DB by fb_id
3. Fetch Post record from Oracle DB by fb_id + page
4. Build the combined AI payload (matching the required JSON structure)
5. Call the external AI bot API
6. Post the generated reply back to Facebook via Graph API
"""
import httpx
import logging
from typing import Optional

from sqlalchemy.orm import Session

from app.models import Page, Post, AppSettings
from app.schemas_reply import (
    AIRequestPayload,
    AIRequestData,
    PageInfoPayload,
    PostInfoPayload,
    CommentInfoPayload,
    QuestionAnswer,
    AIReplyResponse,
    FacebookCommentEntry,
)

logger = logging.getLogger(__name__)

FACEBOOK_GRAPH_URL = "https://graph.facebook.com/v19.0"


class ReplyService:
    def __init__(self, db: Session):
        self.db = db

    # ── Public entry point ────────────────────────────────
    async def process_comment(self, event: FacebookCommentEntry) -> dict:
        """
        Full pipeline:
          fetch DB data → build payload → call AI API → post reply to Facebook
        Returns a status dict.
        """
        page = self._get_page(event.page_id)
        if not page:
            logger.warning("Page not found in DB: %s", event.page_id)
            return {"status": "skipped", "reason": "page_not_found"}

        if not page.is_active:
            return {"status": "skipped", "reason": "page_inactive"}

        post = self._get_post(event.post_id, page.id)
        # Post is optional — page-level fallback is used if post not found

        if post and not post.is_active:
            return {"status": "skipped", "reason": "post_inactive"}

        payload = self._build_ai_payload(event, page, post)

        ai_reply = await self._call_ai_api(payload)
        if not ai_reply:
            return {"status": "error", "reason": "ai_api_failed"}

        fb_result = await self._post_facebook_reply(
            comment_id=event.comment_id,
            reply_text=ai_reply.reply,
            access_token=page.access_token,
        )

        return {
            "status": "success",
            "comment_id": event.comment_id,
            "reply": ai_reply.reply,
            "facebook_response": fb_result,
        }

    # ── DB lookups ────────────────────────────────────────
    def _get_page(self, fb_page_id: str) -> Optional[Page]:
        return self.db.query(Page).filter(Page.fb_id == fb_page_id).first()

    def _get_post(self, fb_post_id: str, page_pk: str) -> Optional[Post]:
        return (
            self.db.query(Post)
            .filter(Post.fb_id == fb_post_id, Post.page_id == page_pk)
            .first()
        )

    def _get_bot_api_url(self) -> str:
        settings = self.db.query(AppSettings).filter(AppSettings.id == 1).first()
        return settings.bot_api_url if settings else "http://localhost:8000/generate-reply"

    # ── Payload builder ───────────────────────────────────
    def _build_ai_payload(
        self,
        event: FacebookCommentEntry,
        page: Page,
        post: Optional[Post],
    ) -> AIRequestPayload:
        """
        Merge DB data + incoming event into the exact JSON structure
        the AI bot API expects.
        """
        # Page-level FAQs: pages don't have their own FAQ table yet,
        # so we leave the list empty (extend later if needed).
        page_faqs: list[QuestionAnswer] = []

        # Post-level FAQs: stored as JSON list [{q, a}] in Oracle CLOB
        post_faqs: list[QuestionAnswer] = []
        if post and post.faqs:
            for faq in post.faqs:
                try:
                    post_faqs.append(QuestionAnswer(
                        question=faq.get("q", ""),
                        answer=faq.get("a", ""),
                    ))
                except Exception:
                    pass

        # Payment method: prefer post-specific, fall back to page default
        effective_payment = (
            (post.payment_info if post and post.payment_info else None)
            or page.payment_info
            or ""
        )

        # Additional info: same priority logic
        effective_additional = (
            (post.additional_info if post and post.additional_info else None)
            or page.additional_info
            or ""
        )

        page_info = PageInfoPayload(
            page_id=page.fb_id,
            page_name=page.name,
            pageDescription=page.description or "",
            pageAbout=page.about or "",
            pageCategory=page.category or "",
            page_phone=page.phone or "",
            website=page.website or "",
            address=page.address or "",
            payment_method=page.payment_info or "",
            additional_info=page.additional_info or "",
            question_answer=page_faqs,
        )

        post_info = PostInfoPayload(
            post_id=event.post_id,
            post_content=(post.content if post else "") or "",
            code=int(post.code) if post and post.code else 200,
            isImageOrVideo=str(post.has_media_bool).lower() if post else "false",
            photos=post.photos if post and post.photos else [],
            payment_method=effective_payment,
            additional_info=effective_additional,
            question_answer=post_faqs,
        )

        comment_info = CommentInfoPayload(
            comment_id=event.comment_id,
            comment_text=event.comment_text,
            commenter_name=event.commenter_name,
        )

        return AIRequestPayload(
            data=AIRequestData(
                page_info=page_info,
                post_info=post_info,
                comment_info=comment_info,
            )
        )

    # ── External API calls ────────────────────────────────
    async def _call_ai_api(self, payload: AIRequestPayload) -> Optional[AIReplyResponse]:
        """POST the combined payload to the AI bot API and return its reply."""
        bot_url = self._get_bot_api_url()
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    bot_url,
                    json=payload.model_dump(),
                    headers={"Content-Type": "application/json"},
                )
                response.raise_for_status()
                data = response.json()
                return AIReplyResponse(
                    reply=data.get("reply", ""),
                    code=data.get("code", 200),
                )
        except httpx.TimeoutException:
            logger.error("AI API timeout: %s", bot_url)
        except httpx.HTTPStatusError as e:
            logger.error("AI API error %s: %s", e.response.status_code, e.response.text)
        except Exception as e:
            logger.error("AI API unexpected error: %s", str(e))
        return None

    async def _post_facebook_reply(
        self,
        comment_id: str,
        reply_text: str,
        access_token: str,
    ) -> dict:
        """Post the generated reply to Facebook comment via Graph API."""
        url = f"{FACEBOOK_GRAPH_URL}/{comment_id}/comments"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    url,
                    json={"message": reply_text, "access_token": access_token},
                )
                return response.json()
        except Exception as e:
            logger.error("Facebook Graph API error: %s", str(e))
            return {"error": str(e)}
