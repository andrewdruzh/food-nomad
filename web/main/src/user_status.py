from django.core.cache import cache
from django.utils.translation import gettext_lazy as _


def set_user_status(user_id, status="offline", timeout=None):
    assert (status in ["online", "offline", "inactive"]), _(f"Invalid status -> {status}: Please, provide 'online', 'offline' or 'inactive' instead.")

    if status == "offline":
        cache.delete(f"user_status_{user_id}")
        return

    # Timeout in seconds for inactive status
    cache.set(f"user_status_{user_id}", status, timeout)


# Get user status from Redis
def get_user_status(user_id):
    return cache.get(f"user_status_{user_id}", None)


# Check if user is inactive
def mark_user_inactive(user_id):
    set_user_status(user_id, 'inactive', timeout=300)  # 5 minutes for example
