"""Extract clean, policy-safe description text from a Hyper Drive product page."""
import re
from bs4 import BeautifulSoup

PROMO = re.compile(r"(\$\s?\d|price ?beat|beat it by|free (delivery|shipping|fitting|pick ?up)|"
                   r"on sale|% off|cheapest|best price|buy now|xmas|christmas|black friday|"
                   r"limited time|flash sale|afterpay|zip pay|laybuy|finance|call us|phone|0800|09 580)", re.I)

def extract(html):
    html = re.sub(r'data:image[^"\')]+', '', html)
    soup = BeautifulSoup(html, 'lxml')
    box = soup.find(id='summary')
    if not box:
        return ''
    for bad in box.select('.hd-fit1, script, style, iframe, img, form, button'):
        bad.decompose()
    for tb in box.find_all('table'):
        if len(tb.find_all('tr')) > 9:   # long size/fitment tables: the offer title already has its size
            tb.decompose()
    parts = []
    for el in box.find_all(['h1', 'h2', 'h3', 'h4', 'p', 'li', 'dt', 'dd', 'tr']):
        if el.find(['p', 'li', 'tr']) and el.name not in ('tr',):
            continue  # container; its children are visited
        if el.name == 'tr':
            cells = [c.get_text(' ', strip=True) for c in el.find_all(['th', 'td'])]
            t = ': '.join(c for c in cells if c)
        else:
            t = el.get_text(' ', strip=True)
        t = re.sub(r'\s+', ' ', t).strip()
        if not t or PROMO.search(t) or t.lower().startswith('click a size'):
            continue
        if el.name in ('h1', 'h2', 'h3', 'h4'):
            t = t.rstrip(':') + ':' if el.name != 'h2' else t + '.'
        elif el.name == 'li':
            t = '- ' + t
        parts.append(t)
    if not parts:  # free text without block tags
        t = re.sub(r'\s+', ' ', box.get_text(' ', strip=True))
        parts = [s for s in re.split(r'(?<=[.!?])\s+', t) if s and not PROMO.search(s)]
    out, seen = [], set()
    for p in parts:
        if p in seen:
            continue
        seen.add(p); out.append(p)
    text = '\n'.join(out)
    # questions headings followed by answers read fine; collapse
    return text.strip()

def cap(text, n=3000):
    if len(text) <= n:
        return text
    cut = text[:n]
    k = max(cut.rfind('\n'), cut.rfind('. '))
    return cut[:k + 1].strip() if k > n * 0.6 else cut.strip()
