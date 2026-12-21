"""Downloads the Census Bureau files used by the builds into data/census/. Run from the repo root.
All URLs are public. Vintage and release details are listed in DATA_SOURCES.md."""
import urllib.request
from pathlib import Path
FILES = {
 'NST-EST2026-ALLDATA.csv': 'https://www2.census.gov/programs-surveys/popest/datasets/2020-2026/state/totals/NST-EST2026-ALLDATA.csv',            # Vintage 2026 state totals and components
 'sc-est2020int-alldata6.csv': 'https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/intercensal/state/asrh/sc-est2020int-alldata6.csv',  # 2010-2019 intercensal, age/sex/race/origin
 'sub-est2025_25.csv': 'https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025_25.csv',                     # Vintage 2025 Massachusetts places
}
if __name__ == '__main__':
    Path('data/census').mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        Path('data/census', name).write_bytes(urllib.request.urlopen(req, timeout=120).read()); print('saved', name)
    print('Vintage 2025 age/race file (data/census_sc-est2025-alldata6.csv) comes from https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/state/asrh/sc-est2025-alldata6.csv')
