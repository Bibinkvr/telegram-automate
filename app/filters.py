import re
from urllib.parse import urlsplit

PROMO = re.compile(r'join our|paid promotion|sponsored|referral bonus|subscribe now|contact admin', re.I)
def eligible(text, domains):
    if PROMO.search(text or ""):
        return False
    urls = re.findall(r'https?://[^\s<>]+', text or "")
    return bool(urls) and all((urlsplit(u).hostname or "").lower() in domains for u in urls)
