"""Crawl product group pages and cache extracted descriptions.
usage: python3 -I crawl.py ITEMS_JSON CACHE_JSONL [max_groups] [workers]"""
import sys, json, os, time, re, threading, queue, urllib.request, ssl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract import extract
items = json.load(open(sys.argv[1])); cache = sys.argv[2]
maxg = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
workers = int(sys.argv[4]) if len(sys.argv) > 4 else 6
PRI = ['Tyres','Wheels','Audio','Batteries','Accessories','Oil & Fluids','Car Care','Motorcycle Tyres',
       'Suspension','Safety & Security','Atv & Utv Tyres','Tinting','Truck & Bus Tyres','Roof Racks & Outdoors']
done = {}
if os.path.exists(cache):
    for line in open(cache):
        try: r = json.loads(line); done[r['g']] = r.get('t', '2000-01-01')
        except Exception: pass
REFRESH = int(os.environ.get('REFRESH', '0'))   # re-read this many cached pages older than 30 days (oldest first)
cutoff = time.strftime('%Y-%m-%d', time.localtime(time.time() - 30 * 86400))
stale = sorted((t, g) for g, t in done.items() if t < cutoff)[:REFRESH]
for _, g in stale: done.pop(g)
groups = {}
for d in items:
    g = d['item_group_id']
    if g in done or g in groups: continue
    url = re.sub(r'/\d+$', '', d['link'])  # group page
    groups[g] = (PRI.index(d['custom_label_0']) if d['custom_label_0'] in PRI else 99, url)
todo = sorted(groups.items(), key=lambda kv: kv[1][0])[:maxg]
print('todo', len(todo), 'cached', len(done), flush=True)
q = queue.Queue(); [q.put(x) for x in todo]
lock = threading.Lock(); out = open(cache, 'a'); n = [0, 0]
ctx = ssl.create_default_context(cafile=os.path.expanduser('~/.ccr/ca-bundle.crt')) if os.path.exists(os.path.expanduser('~/.ccr/ca-bundle.crt')) else None
def work():
    while True:
        try: g, (_, url) = q.get_nowait()
        except queue.Empty: return
        rec = {'g': g, 'url': url, 't': time.strftime('%Y-%m-%d')}
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130 HyperDriveFeedBuilder'})
                with urllib.request.urlopen(req, timeout=90, context=ctx) as r:
                    html = r.read().decode('utf-8', 'ignore')
                rec['s'] = 200; rec['d'] = extract(html); break
            except urllib.error.HTTPError as e:
                rec['s'] = e.code; rec['d'] = ''
                if e.code in (404, 410): break
                time.sleep(5 * (attempt + 1))
            except Exception as e:
                rec['s'] = 0; rec['e'] = str(e)[:100]; rec['d'] = ''; time.sleep(5 * (attempt + 1))
        with lock:
            if rec['s'] in (200, 404, 410):
                out.write(json.dumps(rec) + '\n'); out.flush()
            n[0] += 1; n[1] += bool(rec.get('d'))
            if n[0] % 100 == 0: print(time.strftime('%H:%M:%S'), n[0], 'with copy', n[1], flush=True)
ts = [threading.Thread(target=work) for _ in range(workers)]
[t.start() for t in ts]; [t.join() for t in ts]
print('done', n, flush=True)
