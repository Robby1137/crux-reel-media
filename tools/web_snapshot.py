# Daily website snapshot for the Crux dashboard's "All-time visitors" panel.
# Netlify keeps only 24 hours of request data on this plan, so each day's numbers are saved here before they expire.
# Usage: python3 web_snapshot.py DATE HISTORY_IN HISTORY_OUT visitors1.json[,visitors2.json] practice1.json[,...] referrers.json [icons.json]
#   icons.json (from Dec 21): addresses that loaded a site icon. When given, only addresses that loaded an icon or a
#   practice script count as people, since scanners and bare-page scrapers load neither.
#   DATE: the Eastern-time day the Netlify answers cover (YYYY-MM-DD); *.json: raw Netlify get-topk answers,
#   or plain {key: count} maps of their items.
# Same rules as the dashboard's "People, not page loads": addresses with 15+ page loads in the window, and well-known
# cloud/hosting ranges, are crawlers; the rest are people. Addresses are stored only as salted hashes, so the history
# can count unique people across days without keeping anyone's address.
import hashlib, json, re, sys
from urllib.parse import urlparse

SALT = 'crux-web-history-v1'
CRAWL = 15
CLOUD = re.compile(r'^(57\.141\.|153\.63\.199\.|164\.90\.(12[89]|1[3-9][0-9]|2[0-5][0-9])\.|136\.65\.232\.|206\.81\.([0-9]|[12][0-9]|3[01])\.|169\.(4[4-9]|5[0-9]|6[0-3])\.|121\.237\.36\.|66\.249\.|146\.70\.134\.|199\.247\.([0-9]|[12][0-9]|3[01])\.|143\.244\.(12[89]|1[3-9][0-9]|2[0-5][0-9])\.|20\.|40\.|13\.|4\.|104\.248\.|157\.245\.|165\.22\.|167\.99\.|66\.42\.|172\.236\.|209\.54\.|94\.74\.|166\.108\.|110\.238\.|119\.13\.|121\.37\.|101\.4[234]\.|82\.156\.|49\.233\.|62\.234\.|113\.44\.|81\.71\.|175\.178\.|124\.198\.|111\.119\.|62\.109\.|43\.|49\.51\.|150\.109\.|170\.106\.|101\.3[23]\.|119\.28\.|119\.45\.|106\.53\.|162\.14\.|118\.194\.|152\.32\.|113\.31\.|129\.226\.|124\.156\.|139\.59\.|146\.190\.|159\.203\.|138\.68\.|147\.182\.|64\.176\.|35\.|34\.|3\.|18\.|44\.|52\.|54\.|100\.53\.|205\.169\.39\.)')

def items(paths):
    out = {}
    for p in paths.split(','):
        a = json.load(open(p))
        if isinstance(a, str): a = json.loads(a)
        if 'data' not in a and 'error' not in a:   # plain {key: count} map copied from a Netlify answer
            for k, n in a.items(): out[k] = out.get(k, 0) + n
            continue
        if a.get('error'): raise SystemExit(f'Netlify error in {p}: {a["error"]}')
        for it in a['data'][0]['attributes'].get('items') or []: out[it['key']] = out.get(it['key'], 0) + it['count']
    return out

date, hin, hout, vis_p, prac_p, ref_p = sys.argv[1:7]
vis, prac, refs = items(vis_p), items(prac_p), items(ref_p)
icons = items(sys.argv[7]) if len(sys.argv) > 7 else None   # addresses that loaded a site icon (real browsers do)
crawl = {a for a, n in vis.items() if n >= CRAWL}
bot = lambda a: a in crawl or bool(CLOUD.match(a))
full = (set(icons) | set(prac)) if icons is not None else None
people = {a: n for a, n in vis.items() if not bot(a) and (full is None or a in full)}
starters = {a for a in prac if not bot(a) and a in vis}   # self-named bots load scripts but are not in the browser list
h = lambda a: hashlib.sha256((SALT + a).encode()).hexdigest()[:16]
host = lambda u: (urlparse(u).hostname or '') if u else ''
social = sum(n for r, n in refs.items() if re.search(r'(^|\.)(instagram\.com|youtube\.com|youtu\.be)$', host(r)))
row = {'date': date, 'people': len(people), 'people_views': sum(people.values()), 'all_views': sum(vis.values()),
       'crawlers': len(crawl), 'strict': icons is not None, 'practice': len(starters), 'from_social': social,
       'people_ids': sorted(h(a) for a in people), 'practice_ids': sorted(h(a) for a in starters)}
try: hist = json.load(open(hin))
except Exception: hist = []
hist = [r for r in hist if r['date'] != date] + [row]
hist.sort(key=lambda r: r['date'])
json.dump(hist, open(hout, 'w'), separators=(',', ':'))
print(json.dumps({k: v for k, v in row.items() if not k.endswith('_ids')}))
