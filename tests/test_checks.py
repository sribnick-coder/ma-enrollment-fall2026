"""Validation checks. Run from anywhere:  python tests/test_checks.py   (or: python -m pytest tests)

Computes the key numbers independently from the files in data/, then checks that the committed HTML says the same
thing and that both builds reproduce the committed HTML byte for byte.
Year convention: DESE `sy` is the school-year END year, so fall 2026 is sy=2027. Census estimates are dated July 1.
"""
import json, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / 'data'
G = ['k'] + [f'g{i}' for i in range(1, 13)]
state = pd.read_csv(D / 'state_by_year.csv', index_col='sy')
OUTLOOK = (ROOT / 'site' / 'index.html').read_text(encoding='utf8')
BRIEF = (ROOT / 'ma_enrollment_fall2026.html').read_text(encoding='utf8')
text = lambda h: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)[^>]*>.*?</\1>', '', h, flags=re.S)))

def scenario_totals():
    k = state[G]; base = k.loc[2027].to_numpy(float)
    ratio = lambda ys: (k / k.shift(1).shift(1, axis=1)).loc[ys].mean().iloc[1:].to_numpy()
    out = {}
    for name, ys in (('A', [2027]), ('B', [2026]), ('C', [2019, 2020]), ('D', [2024, 2025, 2026])):
        r = ratio(ys); cur = base.copy(); tot = [cur.sum()]
        for _ in range(4):
            cur = np.r_[base[0], r * cur[:-1]]; tot.append(cur.sum())
        out[name] = tot
    return out

def test_acceptance_numbers():
    assert state.total_cnt[2027] == 881095
    assert state.total_cnt[2025] - state.total_cnt[2027] == 34837
    assert state[G].loc[2027].sum() == 848461
    s = scenario_totals()
    assert [round(s[x][4]) for x in 'ABCD'] == [794178, 806894, 827934, 834678]

def test_break_even_arithmetic():
    k = state[G]; s = scenario_totals()
    g12, new_k = k.g12[2027], k.k[2027]
    assert (g12, new_k) == (67692, 59055)
    breakeven = g12 - new_k                                           # net gain needed in continuing grades to hold K-12 flat in fall 2027
    r = (k / k.shift(1).shift(1, axis=1)).loc[2027].iloc[1:].to_numpy()
    cont = (k.loc[2027].iloc[:12].to_numpy() * r).sum() - k.loc[2027].iloc[:12].sum()   # new grades 1-12 minus prior K-11 under scenario A
    decline = s['A'][0] - s['A'][1]
    assert breakeven == 8637 and round(cont) == -7842 and round(decline) == 16479
    assert round(-breakeven + cont + decline) == 0                    # the two losses add up to the projected decline
    assert round(breakeven - cont) == 16479
    assert max(k.iloc[:, 1:].sum(axis=1).diff().dropna()) > 0         # sanity: series loaded
    within = {fy: state.loc[fy + 1, G[1:]].sum() - state.loc[fy, G[:-1]].sum() for fy in range(2012, 2027)}
    assert max(within.values()) == within[2024] == 8310
    o = text(OUTLOOK)
    assert 'net gain of about 8,600 students in continuing grades' in o and 'about 16,500 better' in o
    assert 'falling to about' not in o and '11,000 by 2030' not in o

def test_accounting_table():
    def acct(y):
        a = state.loc[y, 'k'] - state.loc[y - 1, 'g12']; b = state.loc[y, G[1:]].sum() - state.loc[y - 1, G[:-1]].sum()
        c = state.loc[y, ['pk', 'sp']].sum() - state.loc[y - 1, ['pk', 'sp']].sum(); t = state.loc[y, 'total_cnt'] - state.loc[y - 1, 'total_cnt']
        assert a + b + c == t; return tuple(int(v) for v in (a, b, c, t))
    assert acct(2026) == (-10139, -4449, -857, -15445) and acct(2027) == (-11330, -8031, -31, -19392)
    for h in (text(OUTLOOK), text(BRIEF)):
        for v in ('−10,139', '−11,330', '−4,449', '−8,031', '−857', '−31', '−15,445', '−19,392'): assert v in h, v

def test_census_vintage_2026():
    m = pd.read_csv(D / 'census' / 'NST-EST2026-ALLDATA.csv', encoding='latin1').query("NAME == 'Massachusetts'").iloc[0]
    assert (m.POPESTIMATE2025, m.POPESTIMATE2026, m.NPOPCHG_2026) == (7149072, 7140516, -8556)
    assert m.POPESTIMATE2026 - m.POPESTIMATE2025 == m.NPOPCHG_2026          # same vintage on both ends
    assert m.NETMIG2026 == m.INTERNATIONALMIG2026 + m.DOMESTICMIG2026 == 18281 - 34452
    assert all(m[f'NATURALCHG{y}'] + m[f'INTERNATIONALMIG{y}'] + m[f'DOMESTICMIG{y}'] + m[f'RESIDUAL{y}'] == m[f'NPOPCHG_{y}'] for y in range(2021, 2027))
    v25 = pd.read_csv(D / 'census_sc-est2025-alldata6.csv').query('STATE == 25 and SEX == 0 and ORIGIN == 0')
    assert v25.POPESTIMATE2025.sum() == 7154084                              # Vintage 2025, kept only for age and race detail
    for h in (text(OUTLOOK), text(BRIEF)):
        assert '7,140,516' in h and '8,556' in h and '7,149,072' in h
        assert 'due on December 17' not in h and 'Dec. 17, 2026 (forthcoming)' not in h and 'still growing' not in h and 'is still growing' not in h
    assert '13,568' not in text(OUTLOOK) and '13,568' not in text(BRIEF)       # the spurious cross-vintage decline

def test_aging_years():
    v25 = pd.read_csv(D / 'census_sc-est2025-alldata6.csv').query('STATE == 25 and SEX == 0 and ORIGIN == 0')
    pop = v25.groupby('AGE').POPESTIMATE2025.sum()
    aging = [int(pop[4 - i] - pop[17 - i]) for i in range(5)]
    assert aging == [-16178, -9118, -9342, -7770, -6904]                       # years ending July 2026 ... 2030
    o = text(OUTLOOK)
    assert 'in the year to July 2026 (already over)' in o and '16,178' in o and 'next year' not in o

def test_districts_800plus():
    t = pd.read_csv(D / 'districts_hispanic_800plus.csv', dtype={'code': str}).set_index('code')
    assert len(t) == 48 and (t.h2027 < t.h2025).sum() == 31 and (t.h2027 > t.h2025).sum() == 17
    assert {'04100000', '04280000', '04290000', '04400000', '04540000', '08230000', '39020000'} <= set(t.index)
    assert t.loc['00350000', 't2027'] == 42383                                  # Boston: school sum, not the published 44,520 district row
    assert t.t2027.sum() < state.total_cnt[2027] and t.h2025.min() >= 800
    h = text(BRIEF)
    assert '48 districts' in h and 'fell in 31 and rose in 17' in h

def test_boston_charter_gap():
    official = pd.read_csv(D / 'prof_enrollmentbygrade_District_2027.csv', dtype={'District Code': str}, thousands=',').set_index('District Code')
    assert official.loc['00350000', 'Total'] == 44520
    sch = pd.read_csv(D / 'prof_enrollmentbygrade_School_2027.csv', dtype={'School Code': str}, thousands=',').set_index('School Code').drop('00000000')
    assert sch[sch.index.str[:4] == '0035'].Total.sum() == 42383 and 44520 - 42383 == 2137

def test_staffing_and_leo():
    staff = json.load(open(D / 'staff' / 'staff_fte_state.json'))
    assert round(staff['1100|2019'], 1) == 134258.7 and round(staff['1100|2026'], 1) == 148237.7
    leo = json.load(open(D / 'edunomics_leo_statewide.json'))['states']['MA']['series']
    assert leo[0] == 867822 == state[G].loc[2026].sum()                       # LEO baseline equals DESE K-12 for fall 2025
    assert leo[5] == 849246 and 849222 - state[G].loc[2027].sum() == 761 and 849246 - state[G].loc[2027].sum() == 785
    assert state[G].loc[2027].sum() < 849222 < leo[0]
    pct = lambda s: (leo_all[s]['series'][5] / leo_all[s]['series'][0] - 1) * 100
    leo_all = json.load(open(D / 'edunomics_leo_statewide.json'))['states']
    for st_, whole in dict(VT=-8, NH=-6, RI=-6, ME=-5, NY=-5, CT=-4, NJ=-3, MA=-2).items(): assert round(pct(st_)) == whole, st_

def test_no_private_leftovers():
    for name in ('site/index.html', 'ma_enrollment_fall2026.html'):
        h = (ROOT / name).read_text(encoding='utf8')
        for bad in ('Dropbox', 'SamRibnick', 'sam@', 'data:image/png'): assert bad not in h, (name, bad)

def test_builds_reproduce_committed_html():
    with tempfile.TemporaryDirectory() as tmp:
        o = Path(tmp) / 'o.html'; b = Path(tmp) / 'b.html'
        subprocess.run([sys.executable, 'projection/build_site.py', str(o), 'data/census/NST-EST2026-ALLDATA.csv'], cwd=ROOT, check=True, capture_output=True)
        subprocess.run([sys.executable, 'briefing/build_briefing.py', str(b)], cwd=ROOT, check=True, capture_output=True)
        assert o.read_text(encoding='utf8') == OUTLOOK, 'outlook differs from committed HTML: rebuild and commit'
        assert b.read_text(encoding='utf8') == BRIEF, 'briefing differs from committed HTML: rebuild and commit'

if __name__ == '__main__':
    fails = 0
    for name, fn in sorted((k, v) for k, v in globals().items() if k.startswith('test_')):
        try: fn(); print('PASS', name)
        except Exception as e: fails += 1; print('FAIL', name, '-', repr(e)[:300])
    sys.exit(1 if fails else 0)
