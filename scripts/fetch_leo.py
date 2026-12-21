"""Extracts the statewide projections that sit behind the Edunomics Lab LEO map into data/edunomics_leo_statewide.json.
The map at https://edunomicslab.org/leo/ is an embedded app (iframe); its page carries one record per state with
"k" = projected K-12 enrollment for 2025-26 through 2036-37. Run from the repo root."""
import json, re, urllib.request
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120).read().decode('utf8', 'replace')
page = get('https://edunomicslab.org/leo/')
src = re.search(r'<iframe[^>]*src="([^"]+)"', page).group(1)
t = get(src)
out = {}
for k, st, n, sw in re.findall(r'\{"k":\[([^\]]*)\],"st":"([A-Z]{2})","n":"([^"]*)","sw":(true|false)', t):
    if sw == 'true': out[st] = dict(name=n, series=[None if x == 'null' else int(x) for x in k.split(',')])
json.dump(dict(source=f'{src} (embedded in https://edunomicslab.org/leo/)', note='series[0] is 2025-26, series[5] is 2030-31', states=out), open('data/edunomics_leo_statewide.json', 'w'), indent=0)
print(len(out), 'states; MA', out['MA']['series'][:6])
