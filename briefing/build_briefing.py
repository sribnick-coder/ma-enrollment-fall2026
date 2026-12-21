"""Builds ma_enrollment_fall2026.html (the longer briefing) from the files in data/.

Run from the repo root:   python briefing/build_briefing.py ma_enrollment_fall2026.html
Writes the HTML plus data/census_school_age_5_17.csv, data/census_total_population.csv,
data/cities.csv and data/districts_hispanic_800plus.csv (derived tables, regenerated on every build).

Year conventions: DESE `sy` is the school-year END year, so fall 2026 is sy=2027.
Census estimates are dated July 1 of the calendar year shown.
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / 'data'
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'ma_enrollment_fall2026.html')

# ---------- DESE school panel and statewide history ----------
S = pd.read_csv(D / 'school_enrollment_2012_2027.csv', dtype={'dist_code': str, 'org_code': str})
st = S.groupby('sy').sum(numeric_only=True); d = st.diff()
G = ['k'] + [f'g{i}' for i in range(1, 13)]
HIST = json.load(open(ROOT / 'projection' / 'total_enrollment_1993_2026.json'))   # [[sy, total PK-12], ...] from the E2C Hub enrollment history
assert HIST[-1] == [2027, 881095] and st.total_cnt[2027] == 881095

# ---------- Census population by age / race ----------
def pop(path):
    c = pd.read_csv(path, encoding='latin1'); c = c[(c.STATE == 25) & (c.SEX == 0) & (c.ORIGIN != 0)]; out = {}
    for col in [x for x in c if x.startswith('POPESTIMATE')]:
        for lab, lo, hi in (('5-17', 5, 17), ('all', 0, 200)):
            a = c[(c.AGE >= lo) & (c.AGE <= hi)]; nh = a[a.ORIGIN == 1]
            out[(lab, int(col[11:]))] = dict(tot=a[col].sum(), H=a[a.ORIGIN == 2][col].sum(), W=nh[nh.RACE == 1][col].sum(), B=nh[nh.RACE == 2][col].sum())
    return pd.DataFrame(out).T
a25 = pop(D / 'census_sc-est2025-alldata6.csv')                  # Vintage 2025, July 2020-2025
b20 = pop(D / 'census' / 'sc-est2020int-alldata6.csv')            # 2010-2019 intercensal estimates
P = lambda l: pd.concat([b20.loc[l], a25.loc[l]]).groupby(level=0).last()
sch = P('5-17'); al = P('all')
# statewide totals: 2010-2019 intercensal, 2020-2026 Vintage 2026 (a different vintage from the age detail above)
nst = pd.read_csv(D / 'census' / 'NST-EST2026-ALLDATA.csv', encoding='latin1'); nst = nst[nst.NAME == 'Massachusetts'].iloc[0]
POP26 = {y: int(nst[f'POPESTIMATE{y}']) for y in range(2020, 2027)}
assert POP26[2025] == 7149072 and POP26[2026] == 7140516 and POP26[2026] - POP26[2025] == -8556 == nst['NPOPCHG_2026']
ALLPOP = [[y, int(al.tot[y])] for y in range(2010, 2020)] + [[y, POP26[y]] for y in range(2020, 2027)]

r = pd.read_csv(D / 'census_sc-est2025-alldata6.csv'); r = r[(r.STATE == 25) & (r.SEX == 0)]
mask = {'tot': r.ORIGIN == 0, 'H': r.ORIGIN == 2, 'W': (r.ORIGIN == 1) & (r.RACE == 1), 'B': (r.ORIGIN == 1) & (r.RACE == 2)}
dec = {}
for k, m in mask.items():
    g = r[m].groupby('AGE').sum(numeric_only=True); dec[k] = {}
    for y in range(2021, 2027):
        prev = g[f'POPESTIMATE{y-1}']; age = int(prev.loc[4:16].sum() - prev.loc[5:17].sum())
        mig = int(g.loc[5:17, f'POPESTIMATE{y}'].sum() - prev.loc[4:16].sum()) if y < 2026 else None
        dec[k][y] = [age, mig]

# ---------- ACS, school-attending children ----------
q = pd.read_csv(D / 'acs1.csv'); Q = q[q.geo == 'MA'].set_index(['var', 'year']).val.unstack()
acs = {k: [[int(y), float(Q.loc[v + '_005E', y]), float(Q.loc[v + '_005M', y])] for y in Q.columns] for k, v in (('Hispanic', 'B07404I'), ('Black', 'B07404B'))}
s = pd.read_csv(D / 'sac.csv', dtype={'town_code': str}); s = s[s.town_code == '00000000'].set_index('sy')

# ---------- DESE accounting of the annual change ----------
def acct(y):
    k = int(st.loc[y, 'k'] - st.loc[y - 1, 'g12'])
    w = int(st.loc[y, G[1:]].sum() - st.loc[y - 1, G[:-1]].sum())
    o = int((st.loc[y, 'pk'] + st.loc[y, 'sp']) - (st.loc[y - 1, 'pk'] + st.loc[y - 1, 'sp'])); t = int(d.loc[y, 'total_cnt'])
    assert k + w + o == t; return k, w, o, t
ACC = {2025: acct(2026), 2026: acct(2027)}
assert ACC[2025] == (-10139, -4449, -857, -15445) and ACC[2026] == (-11330, -8031, -31, -19392)

yrs = list(range(2017, 2028))
R = dict(yrs=yrs, enr=[(int(a), int(b)) for a, b in HIST], all=ALLPOP, sch=[[int(y), int(v)] for y, v in sch.tot.items()],
         chg={k: [round(d.loc[y, k]) for y in yrs] for k in ('hl', 'baa', 'wh')}, dec=dec['tot'], acs=acs,
         cmp={n: [[y, int(sch[p][y] - sch[p][y - 1]), round(st[e][y + 1] - st[e][y])] for y in range(2022, 2026)] for n, p, e in (('Hispanic', 'H', 'hl'), ('Black', 'B', 'baa'), ('White', 'W', 'wh'))},
         priv=[[int(y), int(v)] for y, v in s.in_state_priv_cnt.items()], home=[[int(y), int(v)] for y, v in s.home_schld_cnt.items()])
# Census-based residual: aging effect scaled by last year's ratio of enrollment to residents aged 5-17. A secondary demographic estimate, never added to the grade-based change above.
net = {}
for n0, p, e in (('Hispanic', 'H', 'hl'), ('Black', 'B', 'baa'), ('White', 'W', 'wh'), ('All students', 'tot', 'total_cnt')):
    net[n0] = []
    for y in range(2022, 2027):
        ex = dec[p][y][0] * st[e][y] / sch[p][y - 1]; ac = st[e][y + 1] - st[e][y]; net[n0].append([y, round(ex), round(ac), round(ac - ex)])
R['net'] = net

n = lambda v: f"{round(v):,}"
sg = lambda v: ('+' if round(v) > 0 else '−' if round(v) < 0 else '') + f"{abs(round(v)):,}"
pc = lambda v: ('+' if v > 0.05 else '−' if v < -0.05 else '') + f"{abs(v):.1f}%"
sgn = lambda v: ('+' if v > 0 else '−' if v < 0 else '') + f'{abs(v):,}'
nrow = ''.join('<tr><td>' + k + '</td>' + ''.join('<td>' + sgn(v) + '</td>' for y in (3, 4) for v in net[k][y][1:]) + '</tr>' for k in net)
trow = ''.join(f"<tr><td>Fall {y-1}</td><td>{n(st.total_cnt[y])}</td><td>{sg(d.total_cnt[y])}</td>" + ''.join(f"<td>{n(st.loc[y,k])}</td><td>{sg(d.loc[y,k])}</td>" for k in ('hl', 'baa', 'wh', 'as', 'el')) + "</tr>" for y in yrs)
prow = ''.join(f"<tr><td>July {y}</td><td>{n(al.tot[y])}</td><td>{n(sch.tot[y])}</td><td>{n(sch.H[y])}</td><td>{n(sch.B[y])}</td><td>{n(sch.W[y])}</td></tr>" for y in range(2015, 2026))
prow += ''.join(f"<tr><td>July {y}</td><td>{n(POP26[y])}</td><td colspan=\"4\" style=\"text-align:left\">Total from Vintage 2026; age and race detail not yet published</td></tr>" for y in (2026,))
accrow = ''.join(f"<tr><td>{lab}</td><td>{sg(ACC[2025][i])}</td><td>{sg(ACC[2026][i])}</td></tr>" for i, lab in enumerate(["Kindergarten minus the prior year's grade 12", "Grades 1–12 minus the prior year's grades K–11", 'Change in preschool and ungraded special education']))
accrow += f"<tr><td><b>Total change</b></td><td><b>{sg(ACC[2025][3])}</b></td><td><b>{sg(ACC[2026][3])}</b></td></tr>"

# ---------- cities: Census city estimates (Vintage 2025) joined to DESE district enrollment ----------
DD = S.groupby(['sy', 'dist_code']).sum(numeric_only=True)
sub = pd.read_csv(D / 'census' / 'sub-est2025_25.csv', encoding='latin1'); sub = sub[sub.SUMLEV == 162].set_index('NAME')   # incorporated places
CITY = {'Boston': '0035', 'Lynn': '0163', 'Lawrence': '0149', 'Springfield': '0281', 'Worcester': '0348', 'Chelsea': '0057', 'Everett': '0093', 'Framingham': '0100', 'Revere': '0248', 'Brockton': '0044', 'Lowell': '0160', 'New Bedford': '0201', 'Holyoke': '0137', 'Marlborough': '0170'}
rows = []
for nm, code in CITY.items():
    rr = sub.loc[nm + ' city']; x = lambda y, k: DD.loc[(y, code + '0000'), k]
    rows.append((nm, rr.POPESTIMATE2024, rr.POPESTIMATE2025, x(2025, 'total_cnt'), x(2026, 'total_cnt'), x(2027, 'total_cnt'), x(2025, 'hl'), x(2026, 'hl'), x(2027, 'hl')))
C = pd.DataFrame(rows, columns='n p24 p25 t25 t26 t27 h25 h26 h27'.split())
C['dp%'] = (C.p25 / C.p24 - 1) * 100; C['dt1%'] = (C.t26 / C.t25 - 1) * 100; C['dt2%'] = (C.t27 / C.t26 - 1) * 100; C['dh1'] = C.h26 - C.h25
assert C.set_index('n').loc['Boston', 't27'] == 42383          # school-level sum; the published district row (44,520) double-counts five charters
crow = ''.join(f"<tr><td>{z.n}</td><td>{pc((z.p25/z.p24-1)*100)}</td><td>{pc((z.t26/z.t25-1)*100)}</td><td>{pc((z.t27/z.t26-1)*100)}</td><td>{sg(z.h27-z.h25)}</td></tr>" for z in C.sort_values('t25', ascending=False).itertuples())

# ---------- districts with >= 800 Hispanic students in fall 2024, built directly from DESE school files ----------
def school_counts(sy):
    g = pd.read_csv(D / f'prof_enrollmentbygrade_School_{sy}.csv', thousands=',', dtype={'School Code': str}).set_index('School Code')
    g = g.drop('00000000'); tot = pd.to_numeric(g['Total'], errors='coerce').fillna(0)
    rc = pd.read_csv(D / f'prof_enrollmentbyracegender_School_{sy}.csv', thousands=',', dtype={'School Code': str}).set_index('School Code')
    pct = pd.to_numeric(rc['Hispanic or Latino'], errors='coerce').reindex(g.index)
    assert not pct[tot > 0].isna().any(), 'missing Hispanic percentage for an enrolled school'
    h = (tot * pct.fillna(0) / 100)
    df = pd.DataFrame({'t': tot, 'h': h}); df['dist'] = df.index.str[:4] + '0000'
    return df.groupby('dist').sum()
c25, c27 = school_counts(2025), school_counts(2027)
assert c27.t.sum() == st.total_cnt[2027] and c25.t.sum() == st.total_cnt[2025]
names = pd.read_csv(D / 'prof_enrollmentbygrade_District_2025.csv', dtype={'District Code': str}).set_index('District Code')['District Name'].str.replace(r' \(District\)$', '', regex=True)
X = pd.DataFrame({'t2025': c25.t, 't2027': c27.t, 'h2025': c25.h, 'h2027': c27.h}).fillna(0)
X = X[X.h2025 >= 800].copy(); X['name'] = names.reindex(X.index)
X['g1'] = X.h2027 / X.h2025 - 1; X['l'] = X.h2027 - X.h2025
assert X.name.notna().all()
NELIG, NDOWN, NUP = len(X), int((X.l < 0).sum()), int((X.l > 0).sum())
assert (NELIG, NDOWN, NUP) == (48, 31, 17), (NELIG, NDOWN, NUP)
drow = ''.join(f"<tr><td>{z['name']}</td><td>{n(z.t2025)}</td><td>{n(z.t2027)}</td><td>{n(z.h2025)}</td><td>{n(z.h2027)}</td><td>{sg(z.l)}</td><td>{pc(z.g1*100)}</td></tr>" for _, z in X.sort_values('l').iterrows())

# ---------- hard-coded phrases that depend on the data ----------
d517 = int(sch.tot[2025] - sch.tot[2020]); last517 = int(sch.tot[2025] - sch.tot[2024])
TOK = dict(DATA=json.dumps(R), TROW=trow, PROW=prow, CROW=crow, DROW=drow, NROW=nrow, ACCROW=accrow,
           POP25=n(POP26[2025]), POP26=n(POP26[2026]), POPD=n(-(POP26[2026] - POP26[2025])), POPUP=n(POP26[2025] - POP26[2020]),
           KID_DROP=n(-d517), KID_LAST_SHARE=f'{round(last517 / d517 * 100)}%',
           INTL24=n(nst['INTERNATIONALMIG2024']), INTL25=n(nst['INTERNATIONALMIG2025']), INTL26=n(nst['INTERNATIONALMIG2026']),
           DOM24=n(-nst['DOMESTICMIG2024']), DOM25=n(-nst['DOMESTICMIG2025']), DOM26=n(-nst['DOMESTICMIG2026']),
           NET25=n(-nst['NETMIG2025']), NET26=n(-nst['NETMIG2026']), NELIG=str(NELIG), NDOWN=str(NDOWN), NUP=str(NUP), NDPCT=f'{round(NDOWN / NELIG * 100)}%')
t = open(ROOT / 'briefing' / 'template.html', encoding='utf8').read()
for k, v in TOK.items(): t = t.replace('@@' + k + '@@', v)
assert '@@' not in t, [x for x in t.split('@@')][1:4]
OUT.write_text(t, encoding='utf8')
sch.to_csv(D / 'census_school_age_5_17.csv'); pd.DataFrame(ALLPOP, columns=['year', 'tot']).set_index('year').to_csv(D / 'census_total_population.csv')
C.to_csv(D / 'cities.csv', index=False)
X.reset_index().rename(columns={'dist': 'code'}).set_index('code')[['name', 't2025', 't2027', 'h2025', 'h2027', 'g1']].round({'h2025': 3, 'h2027': 3, 'g1': 6}).to_csv(D / 'districts_hispanic_800plus.csv')
print('wrote', OUT, len(t), '| districts', NELIG, NDOWN, 'down', NUP, 'up | kids 5-17 change', d517, 'last yr', last517)
