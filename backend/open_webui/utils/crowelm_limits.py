"""CroweLM free-tier daily message cap.

Pro/Max group members and admins are unlimited; free users get
CROWELM_FREE_DAILY_LIMIT messages/day, then a 429 with an upgrade link.

Deliberately isolated so the change to the large middleware.py is a SINGLE
call (`await enforce_free_tier_cap(request, user)`) — trivial to roll back.

Deploys to: backend/open_webui/utils/crowelm_limits.py in the owui fork.
"""

import os

from fastapi import HTTPException, status

from open_webui.models.groups import Groups
from open_webui.utils.rate_limit import RateLimiter

FREE_DAILY_LIMIT = int(os.environ.get('CROWELM_FREE_DAILY_LIMIT', '15'))
PRO_GROUP_ID = os.environ.get('CROWELM_PRO_GROUP_ID', '1cdba797-c784-4b7c-8d95-e475449b9a90')
MAX_GROUP_ID = os.environ.get('CROWELM_MAX_GROUP_ID', '')
UPGRADE_URL = os.environ.get('CROWELM_UPGRADE_URL', 'https://pay.crowelogic.com/b/00w5kEgBnagn5GJauV3gk1s')
_PAID_GROUP_IDS = {g for g in (PRO_GROUP_ID, MAX_GROUP_ID) if g}

_limiter = None


def _get_limiter(request) -> RateLimiter:
    """One reusable limiter. Uses Redis if the app has it, else in-memory."""
    global _limiter
    if _limiter is None:
        redis = getattr(getattr(request.app, 'state', None), 'redis', None)
        # 24h window, hourly buckets => rolling daily cap.
        _limiter = RateLimiter(redis, limit=FREE_DAILY_LIMIT, window=86400, bucket_size=3600, enabled=True)
    return _limiter


async def enforce_free_tier_cap(request, user) -> None:
    """Raise 429 if a free user is over the daily cap. No-op for paid/admin.

    Never blocks chat on an internal error — fails open so a bug here can't
    take the whole product down (a paid user should never be wrongly blocked).
    """
    if user is None or getattr(user, 'role', None) == 'admin':
        return
    try:
        groups = await Groups.get_groups_by_member_id(user.id)
        if any(getattr(g, 'id', None) in _PAID_GROUP_IDS for g in (groups or [])):
            return  # Pro/Max = unlimited
    except Exception:
        return  # membership lookup failed -> do not block

    try:
        limiter = _get_limiter(request)
        limited = limiter.is_limited(f'crowelm_free:{user.id}')
    except Exception:
        return  # limiter failed -> do not block

    if limited:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            # Deliberately unbranded and unembellished. Two reasons: naming a Crowe
            # plan in this UI is co-branding, which the license prohibits below the
            # enterprise tier; and "sovereign AI (no data harvesting)" was not
            # defensible as written, because prompts route to third-party providers
            # whose data handling is set by their terms rather than ours.
            detail=(
                f"You've reached the free limit of {FREE_DAILY_LIMIT} messages today. "
                f'Upgrade for unlimited messages: {UPGRADE_URL}'
            ),
        )
