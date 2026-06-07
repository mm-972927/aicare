"""
Notification service — wraps AWS SNS for SMS.
Enforces 14-day cooldown on soft messages.
"""
import boto3
import os
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from app.models.base import NotificationLog, User
from app.core.config import SNS_REGION, SNS_SENDER_ID, TEMPLATE_SOFT, TEMPLATE_URGENT


def _get_sns():
    return boto3.client("sns", region_name=SNS_REGION)


def _last_sent_days(db: Session, user_id: str) -> int | None:
    """Returns days since last outgoing message, or None if never."""
    last = (
        db.query(NotificationLog)
        .filter(NotificationLog.user_id == user_id)
        .order_by(NotificationLog.sent_at.desc())
        .first()
    )
    if not last:
        return None
    sent = last.sent_at
    if sent.tzinfo is None:
        sent = sent.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - sent).days


def send_soft_notification(db: Session, donor: User, dry_run: bool = False) -> dict:
    """
    Soft willingness check. Skipped if last message < 14 days ago.
    """
    days_since = _last_sent_days(db, donor.id)
    if days_since is not None and days_since < 14:
        return {"skipped": True, "reason": f"Last contacted {days_since} days ago"}

    msg = TEMPLATE_SOFT.format(name=donor.name or "Donor")
    return _send(db, donor, msg, "soft", dry_run=dry_run)


def send_urgent_notification(db: Session, donor: User, blood_group: str,
                              location: str, dry_run: bool = False) -> dict:
    """Emergency alert — no cooldown check."""
    msg = TEMPLATE_URGENT.format(
        name=donor.name or "Donor",
        blood_group=blood_group,
        location=location,
    )
    return _send(db, donor, msg, "urgent", dry_run=dry_run)


def _send(db: Session, donor: User, message: str, template: str,
          request_id: int = None, dry_run: bool = False) -> dict:
    sns_id = None
    if not dry_run and donor.phone:
        try:
            client = _get_sns()
            resp = client.publish(
                PhoneNumber=donor.phone,
                Message=message,
                MessageAttributes={
                    "AWS.SNS.SMS.SenderID": {"DataType": "String", "StringValue": SNS_SENDER_ID},
                    "AWS.SNS.SMS.SMSType": {"DataType": "String", "StringValue": "Transactional"},
                },
            )
            sns_id = resp.get("MessageId")
        except Exception as e:
            return {"error": str(e)}

    log = NotificationLog(
        user_id=donor.id,
        request_id=request_id,
        template=template,
        message=message,
        sns_message_id=sns_id,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return {"log_id": log.id, "sns_id": sns_id, "dry_run": dry_run}


def record_response(db: Session, log_id: int, response: str) -> NotificationLog:
    """Record donor reply (YES/NO/LATER/CALL ME)."""
    log = db.query(NotificationLog).get(log_id)
    if log:
        log.response = response.upper()
        log.responded_at = datetime.now(timezone.utc)
        db.commit()
    return log
