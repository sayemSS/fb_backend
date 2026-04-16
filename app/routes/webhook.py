"""
Facebook Webhook Endpoint
=========================
GET  /api/webhook  — Facebook hub challenge verification
POST /api/webhook  — Receive comment events from Facebook
"""
import logging
from fastapi import APIRouter, Request, Response, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AppSettings
from app.schemas_reply import FacebookCommentEntry
from app.services.reply_service import ReplyService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhook", tags=["Webhook"])


# ── GET: Facebook hub verification ───────────────────────
@router.get("/")
def verify_webhook(
    hub_mode: str = Query(alias="hub.mode"),
    hub_challenge: str = Query(alias="hub.challenge"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
    db: Session = Depends(get_db),
):
    """
    Facebook calls this endpoint to verify the webhook.
    Returns hub.challenge if verify_token matches.
    """
    settings = db.query(AppSettings).filter(AppSettings.id == 1).first()
    expected_token = settings.verify_token if settings else "mytoken123"

    if hub_mode == "subscribe" and hub_verify_token == expected_token:
        logger.info("Webhook verified successfully.")
        return Response(content=hub_challenge, media_type="text/plain")

    logger.warning("Webhook verification failed. Token mismatch.")
    raise HTTPException(status_code=403, detail="Verification token mismatch")


# ── POST: Receive Facebook comment events ─────────────────
@router.post("/")
async def receive_webhook(request: Request, db: Session = Depends(get_db)):
    """
    Facebook posts all page events here.
    We filter for comment events and trigger the reply pipeline.
    """
    body = await request.json()
    logger.info("Webhook received: %s", body)

    # Facebook always expects a 200 OK quickly — process async
    object_type = body.get("object")

    if object_type != "page":
        return {"status": "ignored", "reason": "not_a_page_event"}

    service = ReplyService(db)
    results = []

    for entry in body.get("entry", []):
        page_id = entry.get("id", "")

        for change in entry.get("changes", []):
            # Only handle new comments
            if change.get("field") != "feed":
                continue

            value = change.get("value", {})
            item_type = value.get("item")
            verb = value.get("verb")

            if item_type != "comment" or verb != "add":
                continue

            comment_id    = value.get("comment_id", "")
            post_id       = value.get("post_id", "").split("_")[-1]
            comment_text  = value.get("message", "")
            commenter_name = value.get("from", {}).get("name", "")
            commenter_id   = value.get("from", {}).get("id", "")

            if not comment_text or not comment_id:
                continue

            event = FacebookCommentEntry(
                page_id=page_id,
                post_id=post_id,
                comment_id=comment_id,
                comment_text=comment_text,
                commenter_name=commenter_name,
                commenter_id=commenter_id,
            )

            result = await service.process_comment(event)
            results.append(result)
            logger.info("Comment processed: %s", result)

    return {"status": "ok", "processed": len(results), "results": results}


# ── POST: Manual trigger (for testing without Facebook) ───
@router.post("/test")
async def test_reply(event: FacebookCommentEntry, db: Session = Depends(get_db)):
    """
    Test endpoint — send a comment event manually and see what
    payload gets built and what the AI API returns.
    No actual Facebook reply is posted.
    """
    service = ReplyService(db)

    page = service._get_page(event.page_id)
    if not page:
        raise HTTPException(status_code=404, detail=f"Page '{event.page_id}' not found in DB")

    post = service._get_post(event.post_id, page.id)

    # Build payload only — show what will be sent to AI API
    payload = service._build_ai_payload(event, page, post)

    # Call AI API
    ai_reply = await service._call_ai_api(payload)

    return {
        "ai_payload_sent": payload.model_dump(),
        "ai_reply_received": ai_reply.model_dump() if ai_reply else None,
        "note": "Facebook reply was NOT posted (test mode)",
    }
