import time
import secrets
from datetime import datetime
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone


'''  Защита от взлоумышленников ) проверям все по ip  '''


def get_client_ip(request):
    """IP клиента.

    X-Forwarded-For — это заголовок, который клиент может подставить
    произвольно, поэтому доверяем ему только когда запрос пришёл от
    известного прокси из settings.TRUSTED_PROXY_IPS.
    """
    remote = request.META.get('REMOTE_ADDR') or '0.0.0.0'
    trusted = getattr(settings, 'TRUSTED_PROXY_IPS', ()) or ()

    if remote not in trusted:
        return remote

    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if not forwarded:
        return remote

    # Идём справа налево: последний адрес добавлен нашим прокси, а
    # первый (самый левый) может быть подделан клиентом.
    for hop in reversed([part.strip() for part in forwarded.split(',') if part.strip()]):
        if hop not in trusted:
            return hop
    return remote


def throttle(key, limit, window):
    cache_key = f'thr:{key}'
    now = time.time()
    data = cache.get(cache_key)
    if not data or now - data['start'] > window:
        data = {'count': 0, 'start': now}
    data['count'] += 1
    cache.set(cache_key, data, window)
    if data['count'] > limit:
        return False, max(1, int(window - (now - data['start'])))
    return True, 0


def gen_code():
    """6-значный код, криптостойкий."""
    return str(secrets.randbelow(900000) + 100000)


CODE_TTL = 600
MAX_CODE_ATTEMPTS = 5


def _to_epoch(ts):
    if ts is None:
        return None
    if isinstance(ts, (int, float)):
        return float(ts)
    try:
        t = datetime.fromisoformat(ts)
    except (TypeError, ValueError):
        return None
    if timezone.is_naive(t):
        t = timezone.make_aware(t, timezone.get_current_timezone())
    return t.timestamp()


def code_is_fresh(session, time_key):
    ts = _to_epoch(session.get(time_key))
    if ts is None:
        return False
    return (time.time() - ts) <= CODE_TTL


def bump_attempt(session, key):
    n = int(session.get(key, 0)) + 1
    session[key] = n
    session.modified = True
    return n