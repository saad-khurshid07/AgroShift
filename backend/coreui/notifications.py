"""Deliver opted-in canal reminders via standard Web Push."""

import json
import logging
from datetime import timedelta
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from pywebpush import WebPushException, webpush
from requests import Session

from .models import PushSubscription, ReminderDelivery, WaterSettings
from .water import turns

LOGGER = logging.getLogger(__name__)
EXACT_PUSH_HOSTS = {"fcm.googleapis.com", "updates.push.services.mozilla.com", "web.push.apple.com"}


def allowed_endpoint(endpoint):
    """Allow only established browser push-service hosts and TLS endpoints."""
    try:
        url = urlsplit(endpoint)
        hostname = url.hostname or ""
        return (
            url.scheme == "https" and not url.username and not url.password and url.port in (None, 443)
            and not url.fragment and (hostname in EXACT_PUSH_HOSTS or hostname.endswith(".notify.windows.com")
                                     or hostname.endswith(".push.apple.com"))
        )
    except ValueError:
        return False


def ready():
    return bool(settings.WEB_PUSH_PUBLIC_KEY and settings.WEB_PUSH_PRIVATE_KEY and settings.CONTACT_EMAIL)


def schedule(now):
    """Create at most one delivery per enabled browser and current/upcoming turn."""
    active = WaterSettings.objects.filter(weekday__isnull=False, start__isnull=False).select_related("field__farm")
    for water in active.iterator():
        if water.field.water_access not in ("canal", "both"):
            continue
        local_now = now.astimezone(ZoneInfo(water.field.farm.timezone))
        info = turns(local_now - timedelta(minutes=5), water.weekday, water.start, water.duration_min, water.reminder_min)
        turn_start = info["next_start"]
        due = turn_start - timedelta(minutes=water.reminder_min)
        if not due <= local_now < turn_start + timedelta(minutes=5):
            continue
        for subscription in PushSubscription.objects.filter(user_id=water.field.farm.owner_id):
            ReminderDelivery.objects.get_or_create(
                subscription=subscription, water=water, turn_start=turn_start,
                defaults={"next_attempt": now},
            )


def send_due():
    """Send a bounded batch; defer retryable failures and retire expired endpoints."""
    if not ready():
        return
    now = timezone.now()
    schedule(now)
    ids = list(ReminderDelivery.objects.filter(
        state="pending", attempts__lt=3, next_attempt__lte=now, turn_start__gte=now - timedelta(minutes=5),
    ).order_by("next_attempt").values_list("pk", flat=True)[:10])
    for pk in ids:
        with transaction.atomic():
            row = ReminderDelivery.objects.select_for_update(skip_locked=True, of=("self",)).filter(
                pk=pk, state="pending", next_attempt__lte=now,
            ).select_related("subscription", "water__field__farm").first()
            if not row:
                continue
            row.attempts += 1
            row.next_attempt = now + timedelta(seconds=30 * row.attempts)
            row.save(update_fields=["attempts", "next_attempt"])
        field = row.water.field
        if row.subscription.user_id != field.farm.owner_id or not allowed_endpoint(row.subscription.endpoint):
            ReminderDelivery.objects.filter(pk=pk).update(state="failed")
            continue
        local_start = row.turn_start.astimezone(ZoneInfo(field.farm.timezone))
        if (field.water_access not in ("canal", "both") or row.water.weekday != local_start.weekday()
                or row.water.start != local_start.time()):
            ReminderDelivery.objects.filter(pk=pk).update(state="cancelled")
            continue
        payload = {"title": "AgroShift canal turn",
                   "body": f"{field.name}: {local_start.strftime('%a %H:%M')} ({field.farm.timezone})",
                   "url": "/#water", "tag": f"canal-{row.water_id}-{row.turn_start.isoformat()}"}
        try:
            with Session() as session:
                session.max_redirects = 0
                webpush(subscription_info={"endpoint": row.subscription.endpoint, "keys": row.subscription.keys},
                        data=json.dumps(payload), vapid_private_key=settings.WEB_PUSH_PRIVATE_KEY,
                        vapid_claims={"sub": f"mailto:{settings.CONTACT_EMAIL}"}, timeout=6, ttl=300,
                        requests_session=session)
            ReminderDelivery.objects.filter(pk=pk).update(state="sent")
        except WebPushException as exc:
            code = exc.response.status_code if exc.response is not None else 0
            if code in (404, 410):
                row.subscription.delete()
            elif (code and code not in (408, 429) and code < 500) or row.attempts >= 3:
                ReminderDelivery.objects.filter(pk=pk).update(state="failed")
        except Exception:
            LOGGER.warning("Canal reminder delivery attempt failed (delivery %s)", pk)
            if row.attempts >= 3:
                ReminderDelivery.objects.filter(pk=pk).update(state="failed")
