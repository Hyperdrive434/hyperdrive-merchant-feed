"""Build the Hyper Drive Merchant Center supplemental file.
usage: python3 -I build.py ITEMS_JSON DESC_CACHE_JSONL STATIC_DIR OUT_TSV"""
import sys, os, json, re, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from catmap import gpc
from extract import cap
items_p, cache_p, static, out_p = sys.argv[1:5]

def tsv(name):
    p = os.path.join(static, name)
    return list(csv.DictReader(open(p, encoding='utf-8'), delimiter='\t')) if os.path.exists(p) else []
manus_cat = {r['id']: r['google_product_category'] for r in tsv('categories.tsv')}
mobile = {r['id']: r['custom_label_4'] for r in tsv('mobile.tsv')}
remed = {r['id']: r for r in tsv('remediation.tsv')}
sheet = {r['id']: r for r in tsv('sheet-titles.tsv')}   # Search Republic sheet export (id,title,custom_label_3)
desc = {}
if os.path.exists(cache_p):
    for line in open(cache_p):
        r = json.loads(line); desc[r['g']] = r

PROMO_TAG = re.compile(r'\s*\((?:sale|specials?|clearance|xmas special|black friday)\)', re.I)
PROMO_WORD = re.compile(r'\b(LAST SET|SALE|CLEARANCE)\b')
def clean_title(t):
    t = PROMO_TAG.sub('', t); t = PROMO_WORD.sub('', t)
    t = re.sub(r'\s+,', ',', re.sub(r'\s{2,}', ' ', t)).strip(' ,|')
    if len(t) > 150:
        c = t[:150]; k = c.rfind(', ')
        t = (c[:k] if k > 90 else c.rsplit(' ', 1)[0]).rstrip(' ,|-')
    return t
def clean_brand(b):
    return re.sub(r'\s{2,}', ' ', PROMO_TAG.sub('', b)).strip()

NOUN = {'Tyres': 'tyre', 'Motorcycle Tyres': 'motorcycle tyre', 'Wheels': 'wheel', 'Audio': 'car audio product',
        'Batteries': 'battery product', 'Suspension': 'suspension part', 'Roof Racks & Outdoors': 'roof rack and outdoor product',
        'Oil & Fluids': 'oil and fluid product', 'Car Care': 'car care product', 'Accessories': 'automotive accessory'}
KIND = {'Thule Packages': 'roof rack', 'Rhino-Rack Packages': 'roof rack', 'Roof Racks - Complete Kits': 'roof rack',
        'Roof Racks - Components': 'roof rack part', 'Accessories & Spare Parts': 'roof rack accessory', 'Shocks': 'shock absorber',
        'Springs': 'coil spring', 'Passenger': 'passenger car tyre', 'Light Truck/Van': 'light truck and van tyre',
        'Mag & Alloy Wheels': 'alloy wheel', 'Steel Wheels': 'steel wheel', 'Batteries': 'battery', 'Engine Oil': 'engine oil'}
def fallback(d, title, brand):
    l0, l1 = d['custom_label_0'], d['custom_label_1'].strip()
    s = [title + '.']
    kind = KIND.get(l1) or (l1 if l1 and not l1.startswith('X -') else NOUN.get(l0, 'automotive product'))
    s.append(f"{brand} {kind if kind[:1].islower() else kind.lower()} sold by Hyper Drive, a New Zealand owned automotive retailer based in Penrose, Auckland, shipping nationwide." if brand else
             f"{kind} sold by Hyper Drive, a New Zealand owned automotive retailer based in Penrose, Auckland, shipping nationwide.")
    m = re.search(r'\[\s*([^\]]+?)\s*\]', title)
    if l0 == 'Roof Racks & Outdoors' and m:
        s.append(f"Vehicle fitment: {title.split('[')[0].replace(brand, '', 1).strip()} ({m.group(1)}). Check your vehicle's model, year and roof type match before ordering.")
    if d.get('size'): s.append(f"Size: {d['size']}.")
    if d.get('mpn'): s.append(f"Manufacturer part number: {d['mpn']}.")
    return ' '.join(s)

rows, stats = [], {'copy': 0, 'fallback': 0, 'title_changed': 0, 'brand_changed': 0, 'gpc': 0}
for d in json.load(open(items_p)):
    i = d['id']
    title = clean_title(d['title'])
    st = sheet.get(i, {})
    if st.get('title') and d['custom_label_0'] not in ('Tyres',):   # keep agency oil titles; tyre titles from feed are richer
        title = clean_title(st['title'])
    brand = clean_brand(d['brand'])
    g = desc.get(d['item_group_id'])
    body = g['d'] if g and g.get('d') else ''
    if body and len(body) > 200:
        text = cap(title + '.\n' + body); stats['copy'] += 1
    else:
        text = fallback(d, title, brand); stats['fallback'] += 1
    cat = gpc(d['custom_label_0'], d['custom_label_1'], d['title'], manus_cat.get(i))
    r = {'id': i, 'title': title if title != d['title'] else '', 'brand': brand if brand != d['brand'] else '',
         'description': text, 'google_product_category': str(cat) if cat and str(cat) != d['google_product_category'] else '',
         'custom_label_3': st.get('custom_label_3', ''), 'custom_label_4': mobile.get(i, ''),
         'excluded_destination': remed.get(i, {}).get('excluded_destination', ''), 'link': remed.get(i, {}).get('link', '')}
    stats['title_changed'] += bool(r['title']); stats['brand_changed'] += bool(r['brand']); stats['gpc'] += bool(r['google_product_category'])
    rows.append(r)
cols = ['id', 'title', 'brand', 'description', 'google_product_category', 'custom_label_3', 'custom_label_4', 'excluded_destination', 'link']
with open(out_p, 'w', encoding='utf-8', newline='') as f:
    w = csv.writer(f, delimiter='\t', quoting=csv.QUOTE_MINIMAL, lineterminator='\n')
    w.writerow(cols)
    for r in rows:
        w.writerow([re.sub(r'\s*\n\s*', ' ', r[c]).replace('\t', ' ').replace('"', "''") for c in cols])
stats['rows'] = len(rows); print(json.dumps(stats))
