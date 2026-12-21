"""Build a Google product review feed (schema 2.5) from the reviews on hyperdrive.co.nz.

Usage: reviews.py ITEMS_JSON STATE_JSON_GZ OUT_XML [workers] [probe_days]

Reviews belong to a product group (/product/{group}/...). We find review counts
from the category listings (fast), probe groups the listings don't cover
(roof racks, suspension) every `probe_days` days, and fetch all review pages
for groups whose count changed. State is kept in STATE_JSON_GZ between runs.
"""
import gzip, html, json, os, re, sys, time, urllib.request, datetime, random
from concurrent.futures import ThreadPoolExecutor
from xml.sax.saxutils import escape, quoteattr

SITE = 'https://www.hyperdrive.co.nz'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 HyperDriveFeedBuilder'
LIST_CATS = [227, 228, 219, 218, 225, 1827, 2008, 2060, 2061, 2292, 1725, 2169, 260,
             258, 248, 2387, 2119, 2166, 2109]
TAG = re.compile(r'\s*\((?:Xmas )?(?:Sale|Special|Specials|Clearance)\)\s*', re.I)


def get(url, ajax=False):
    h = {'User-Agent': UA}
    if ajax:
        h['X-Requested-With'] = 'XMLHttpRequest'
    err = None
    for a in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=180) as r:
                return r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return ''
            err = e
        except Exception as e:
            err = e
        time.sleep(3 + a * 7)
    raise err


def listing_counts():
    out = {}
    for c in LIST_CATS:
        try:
            t = get(f'{SITE}/products/category/{c}/x?isScrollChunk=true&chunkNumber=2000')
        except Exception as e:
            print('listing', c, 'failed', e, flush=True)
            continue
        for card in re.split(r'<a[^>]+href="/product/', t)[1:]:
            m = re.match(r'(\d+)/', card)
            if not m:
                continue
            r = re.search(r'product-list-reviews[^>]*>(.*?)</div>', card, re.S)
            k = re.search(r'(\d+) reviews?', r.group(1)) if r else None
            g = m.group(1)
            out[g] = max(out.get(g, 0), int(k.group(1)) if k else 0)
    return out


def parse_reviews(t):
    revs = []
    for it in t.split('class="review-item"')[1:]:
        rid = re.search(r'/products/review-detail/(\d+)', it)
        if not rid:
            continue
        name = re.search(r'itemprop="name">(.*?)</span>', it, re.S)
        rating = re.search(r'itemprop="ratingValue" content="([\d.]+)"', it)
        date = re.search(r'itemprop="datePublished" content="([\d-]+)"', it)
        text = re.search(r'itemprop="description"[^>]*>(.*?)</span>', it, re.S)
        revs.append({
            'id': rid.group(1),
            'name': html.unescape(name.group(1)).strip() if name else '',
            'rating': float(rating.group(1)) if rating else None,
            'date': date.group(1) if date else '',
            'text': html.unescape(re.sub(r'<[^>]+>', ' ', text.group(1))).strip() if text else '',
        })
    return revs


def fetch_group(g):
    revs, seen, p = [], set(), 1
    while p < 200:
        t = get(f'{SITE}/product/{g}/x?pgNmbr={p}', ajax=True)
        page = [r for r in parse_reviews(t) if r['id'] not in seen]
        for r in page:
            seen.add(r['id'])
        revs += page
        if len(page) < 10 or f'?pgNmbr={p + 1}"' not in t:
            break
        p += 1
    return g, revs


def clean(s):
    return re.sub(r'\s+', ' ', TAG.sub(' ', s or '')).strip()


def main():
    items_path, state_path, out_path = sys.argv[1:4]
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    probe_days = int(sys.argv[5]) if len(sys.argv) > 5 else 7
    today = datetime.date.today().isoformat()
    items = json.load(open(items_path))
    groups = {}
    for r in items:
        groups.setdefault(r.get('item_group_id') or r['id'], []).append(r)

    state = {'counts': {}, 'checked': {}, 'reviews': {}}
    if os.path.exists(state_path):
        state = json.load(gzip.open(state_path, 'rt', encoding='utf-8'))

    counts = listing_counts()
    print('listing groups', len(counts), 'with reviews', sum(1 for v in counts.values() if v), flush=True)

    # Groups to fetch: listing count differs from what we hold.
    todo = [g for g, n in counts.items() if g in groups and n != len(state['reviews'].get(g, []))]
    # Groups the listings don't cover: probe a share each night so every one is seen every probe_days.
    unlisted = [g for g in groups if g not in counts]
    cutoff = (datetime.date.today() - datetime.timedelta(days=probe_days)).isoformat()
    stale = [g for g in unlisted if state['checked'].get(g, '') < cutoff]
    random.shuffle(stale)
    per_night = max(1, len(unlisted) // probe_days + 1) if state['checked'] else len(stale)
    todo += stale[:per_night]
    print('fetching', len(todo), 'groups', flush=True)

    done = 0
    with ThreadPoolExecutor(workers) as ex:
        for g, revs in ex.map(fetch_group, todo):
            state['checked'][g] = today
            if revs:
                state['reviews'][g] = revs
            else:
                state['reviews'].pop(g, None)
            done += 1
            if done % 500 == 0:
                print(' ', done, flush=True)

    # Drop groups no longer in the feed.
    for g in list(state['reviews']):
        if g not in groups:
            del state['reviews'][g]
    with gzip.open(state_path, 'wt', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False)

    write_xml(groups, state['reviews'], out_path)


MAX_PRODUCTS = 200  # Merchant Center rejected reviews of ~130 KB+ ("Item too big")
SKIP_CATS = {'Fitting And Balancing', 'Installer Services', 'Service'}  # service reviews, not products


def product_xml(its):
    link = re.sub(r'/(\d+)/?$', '', its[0]['link'])  # group page, no size preselected
    brand = clean(its[0].get('brand'))
    name = clean(its[0].get('title'))
    mpns = sorted({i['mpn'].strip() for i in its if i.get('mpn', '').strip()})[:50]
    ids = [i['id'] for i in its][:200]
    x = ['<product><product_ids>']
    if mpns:
        x.append('<mpns>' + ''.join(f'<mpn>{escape(m)}</mpn>' for m in mpns) + '</mpns>')
    if brand:
        x.append(f'<brands><brand>{escape(brand)}</brand></brands>')
    x.append('<offer_ids>' + ''.join(f'<offer_id>{escape(i)}</offer_id>' for i in ids) + '</offer_ids>')
    x.append(f'</product_ids><product_name>{escape(name)}</product_name>'
             f'<product_url>{escape(link)}</product_url></product>')
    return ''.join(x)


def write_xml(groups, reviews, out_path):
    # A review shown on several product pages (e.g. one Thule part used in many
    # vehicle fit kits) is written once, listing every product it appears on.
    by_id, prods = {}, {}
    for g in sorted(reviews, key=lambda x: int(x) if x.isdigit() else 0):
        if groups[g][0].get('custom_label_0') in SKIP_CATS:
            continue
        for r in reviews[g]:
            by_id.setdefault(r['id'], r)
            prods.setdefault(r['id'], []).append(g)
    cache, n = {}, 0
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<feed xmlns:vc="http://www.w3.org/2007/XMLSchema-versioning" '
                'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
                'xsi:noNamespaceSchemaLocation="http://www.google.com/shopping/reviews/schema/product/2.5/product_reviews.xsd">\n'
                '<version>2.5</version>\n<publisher><name>Hyper Drive</name>'
                '<favicon>https://www.hyperdrive.co.nz/favicon.ico</favicon></publisher>\n<reviews>\n')
        for rid in sorted(by_id, key=int):
            r = by_id[rid]
            text = re.sub(r'\s+', ' ', r['text']).strip()
            if not text or r['rating'] is None or not r['date']:
                continue
            rating = min(5.0, max(1.0, r['rating']))
            rating = ('%.1f' % rating).rstrip('0').rstrip('.')
            nm = re.sub(r'\s+', ' ', r['name']).strip()
            reviewer = (f'<name>{escape(nm)}</name>' if nm else
                        '<name is_anonymous="true">Anonymous</name>')
            gs = prods[rid]
            if len(gs) > MAX_PRODUCTS:  # Google drops reviews that are too big; keep in-stock products first
                gs = sorted(gs, key=lambda g: not any(i.get('availability') == 'in stock' for i in groups[g]))[:MAX_PRODUCTS]
            px = ''.join(cache.setdefault(g, product_xml(groups[g])) for g in gs)
            f.write(f'<review><review_id>{rid}</review_id><reviewer>{reviewer}</reviewer>'
                    f'<review_timestamp>{r["date"]}T00:00:00Z</review_timestamp>'
                    f'<content>{escape(text)}</content>'
                    f'<review_url type="singleton">{SITE}/products/review-detail/{rid}</review_url>'
                    f'<ratings><overall min="1" max="5">{rating}</overall></ratings>'
                    f'<products>{px}</products></review>\n')
            n += 1
        f.write('</reviews>\n</feed>\n')
    print('reviews written', n, 'products', len(cache), flush=True)


if __name__ == '__main__':
    main()
