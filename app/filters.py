import re
from urllib.parse import urlsplit

PROMO=re.compile(r'join our|paid promotion|sponsored|referral bonus|subscribe now|contact admin|affiliate link|promo code|join channel|t\.me/\+|telegram\.me/joinchat',re.I)
URL=re.compile(r'https?://[^\s<>]+',re.I)

def eligible(text,domains):
    if not text or PROMO.search(text):
        return False
    urls=URL.findall(text)
    allowed={d.strip().lower() for d in domains if d.strip()}
    if not urls or not allowed:
        return False
    try:
        for url in urls:
            parsed=urlsplit(url)
            if parsed.scheme.lower()!="https" or parsed.username or parsed.password or parsed.port not in (None,443):
                return False
            if (parsed.hostname or "").lower() not in allowed:
                return False
        return True
    except ValueError:
        return False
