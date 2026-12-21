# Builds site/index.html (click-through page in the style of the MCAS 2026 update). v2: hover charts, combined slides.
# Run from the repo root:  python projection/build_site.py site/index.html data/census/NST-EST2026-ALLDATA.csv
import sys, json, numpy as np, pandas as pd
sys.path.insert(0,'projection')
from svgc import *
OUT, NST = sys.argv[1], sys.argv[2]
d=pd.read_csv('data/state_by_year.csv').set_index('sy')
G=['k']+[f'g{i}' for i in range(1,13)]
K12=d[G].sum(axis=1)
tot={a:b for a,b in json.load(open('projection/total_enrollment_1993_2026.json'))}   # key = school-year end; fall year = key-1
ages=pd.read_csv('projection/census_single_age_0_17_july2025.csv',index_col=0)['All']
c10=pd.read_csv('data/census/sc-est2020int-alldata6.csv',encoding='latin1'); c10=c10[(c10.STATE==25)&(c10.SEX==0)&(c10.ORIGIN==0)]
POP10={y:int(c10[f'POPESTIMATE{y}'].sum()) for y in range(2010,2020)}   # 2010-2019 intercensal estimates (earlier vintage)
STAFF={int(k.split('|')[1]):v for k,v in json.load(open('data/staff/staff_fte_state.json')).items() if k.startswith('1100|')}  # key = school-year end
CITY=pd.read_csv('data/cities.csv')

# ---------- scenarios ----------
def ratios(y): return np.array([d.loc[y,G[i]]/d.loc[y-1,G[i-1]] for i in range(1,13)])
R={'A':ratios(2027),'B':ratios(2026),'C':np.mean([ratios(y) for y in (2019,2020)],axis=0),'D':np.mean([ratios(y) for y in (2024,2025,2026)],axis=0)}
base=d.loc[2027,G].values.astype(float)
def roll(r,k=None,years=4):
    cur=base.copy(); out=[cur.sum()]
    for _ in range(years):
        n=np.empty(13); n[0]=cur[0] if k is None else k; n[1:]=cur[:-1]*r; cur=n; out.append(cur.sum())
    return out
S={k:roll(R[k]) for k in R}
S_A_k=roll(R['A'],d.loc[2026,'k'])
assert round(K12[2027])==848461 and round(S['A'][4])==794178
within=lambda fy: int(d.loc[fy+1,G[1:]].sum()-d.loc[fy,G[:-1]].sum())
assert within(2026)==-8031 and within(2025)==-4449
c=pd.read_csv('data/census_sc-est2025-alldata6.csv'); c=c[(c.STATE==25)&(c.SEX==0)]
c0=c[c.ORIGIN==0]; pop=c0.groupby('AGE')['POPESTIMATE2025'].sum()
aging=[int(pop[4-i]-pop[17-i]) for i in range(5)]; assert aging[0]==-16178
def band(y):
    s=c0.groupby('AGE')[f'POPESTIMATE{y}'].sum(); return s.loc[:17].sum(),s.loc[18:64].sum(),s.loc[65:].sum()
b20,b25=band(2020),band(2025); chg=[int(b25[i]-b20[i]) for i in range(3)]
nhw=c[(c.ORIGIN==1)&(c.RACE==1)]
NHW={y:int(nhw.groupby('AGE')[f'POPESTIMATE{y}'].sum().loc[5:17].sum()) for y in range(2020,2026)}
nst=pd.read_csv(NST,encoding='latin1'); nst=nst[nst.NAME=='Massachusetts'].iloc[0]
yrs=[2021,2022,2023,2024,2025,2026]   # years ending July 1, Vintage 2026
nat=[int(nst[f'NATURALCHG{y}']) for y in yrs]; intl=[int(nst[f'INTERNATIONALMIG{y}']) for y in yrs]; dom=[int(nst[f'DOMESTICMIG{y}']) for y in yrs]; npc=[int(nst[f'NPOPCHG_{y}']) for y in yrs]; res=[int(nst[f'RESIDUAL{y}']) for y in yrs]
POP26={y:int(nst[f'POPESTIMATE{y}']) for y in range(2020,2027)}   # Vintage 2026, July 1
# Vintage checks: both ends of every change come from the same vintage file
assert POP26[2025]==7149072 and POP26[2026]==7140516 and POP26[2026]-POP26[2025]==-8556==npc[-1]
assert all(nat[i]+intl[i]+dom[i]+res[i]==npc[i] for i in range(6))
assert nst['NETMIG2026']==intl[-1]+dom[-1]==-16171 and nst['NETMIG2025']==-6229
assert all(v<0 for v in dom)
ann_decline=[S['A'][i]-S['A'][i+1] for i in range(4)]            # projected decline each year, scenario A
# first-year break-even: K (59,055 assumed) replaces the grade 12 class that leaves; continuing grades must make up the difference
breakeven=base[12]-base[0]                                       # fall 2026 grade 12 minus assumed fall 2027 K
cont_A=(base[:12]*R['A']).sum()-base[:12].sum()                  # new grades 1-12 minus prior K-11, scenario A
improve=breakeven-cont_A
assert round(breakeven)==8637 and round(cont_A)==-7842 and round(ann_decline[0])==16479 and abs(-breakeven+cont_A+ann_decline[0])<1e-6 and round(improve)==16479
assert max(within(fy) for fy in range(2012,2027))==8310==within(2024)
kbonus=S_A_k[4]-S['A'][4]
sg=lambda v:('+' if v>0 else '')+fmt(v)
sk=lambda v:('+' if v>0 else '')+fmt(v/1000)+'K'
def acct(y):
    k=int(d.loc[y,'k']-d.loc[y-1,'g12']); w=int(d.loc[y,G[1:]].sum()-d.loc[y-1,G[:-1]].sum()); o=int((d.loc[y,'pk']+d.loc[y,'sp'])-(d.loc[y-1,'pk']+d.loc[y-1,'sp'])); t=int(d.loc[y,'total_cnt']-d.loc[y-1,'total_cnt'])
    assert k+w+o==t; return k,w,o,t
ACC={2025:acct(2026),2026:acct(2027)}
assert ACC[2025]==(-10139,-4449,-857,-15445) and ACC[2026]==(-11330,-8031,-31,-19392)
PEAK=max(tot,key=lambda s:tot[s]); PEAKFALL=PEAK-1; assert (PEAKFALL,tot[PEAK])==(2002,983313)
a05=pop.loc[0:5]; a1317=pop.loc[13:17]

# ---------- legend helpers ----------
def lg(items):
    out=''
    for st,col,lab in items:
        if st=='solid': sw=f'<i class="sw" style="background:{col}"></i>'
        elif st=='dash': sw=f'<i class="sw" style="background:repeating-linear-gradient(90deg,{col} 0 6px,transparent 6px 9px)"></i>'
        elif st=='dot': sw=f'<i class="sw" style="background:repeating-linear-gradient(90deg,{col} 0 3px,transparent 3px 6px)"></i>'
        elif st=='hatch': sw=f'<i style="background:repeating-linear-gradient(135deg,{GREEN} 0 4px,{NEG} 4px 8px)"></i>'
        elif st=='circle': sw=f'<i style="background:{col};border-radius:50%"></i>'
        else: sw=f'<i style="background:{col}"></i>'
        out+=f'<span>{sw}{lab}</span>'
    return f'<div class="leg">{out}</div>'
STY={'A':(NEG,None,3.5,'Fall 2026 pattern repeats','solid'),'B':(MID,'2 4',3,'Fall 2025 pattern','dot'),'C':(LIGHT,'6 5',2.5,'Pre-pandemic pattern','dash'),'D':(POS,None,3,'Average of falls 2023–25','solid')}
scen_leg=lg([(STY[k][4],STY[k][0],STY[k][3]) for k in 'ABCD'])

# ---------- charts ----------
def scen_chart(w,h):
    H=[(fy,K12[fy+1]) for fy in range(2018,2027)]
    ch=Chart(w,h,2018,2031.8,780000,930000,ml=62,mr=10,mb=34,mt=8)
    ch.ygrid([800000,830000,860000,890000,920000],lambda v:f'{v/1000:.0f}K',zero_bold=False)
    ch.xticks([2018,2020,2022,2024,2026,2028,2030])
    ch.line(H,INK,3.5)
    for k in 'DCBA':
        col,dash,wd,lab,_=STY[k]; ch.line([(2026+i,S[k][i]) for i in range(5)],col,wd,dash); ch.dot(2030,S[k][4],col,5)
        ch.text(ch.X(2030)+10,ch.Y(S[k][4])+4,f'{S[k][4]/1000:.0f}K',14,col if k!='C' else MID,'start','700',px=False)
    ch.dot(2026,K12[2027],INK,6)
    ch.text(ch.X(2026)-8,ch.Y(K12[2027])+24,'848,461',13,INK,'end','700',px=False)
    ch.text(ch.X(2018.1),ch.Y(K12[2019])-12,'Actual',13,MID,'start','700',px=False)
    half=(ch.X(1)-ch.X(0))/2
    for f in range(2018,2031):
        if f<=2026: tip=f'<b>Fall {f}</b><br>Actual K–12: {fmt(K12[f+1])}'; dots=[(K12[f+1],INK)]
        else:
            i=f-2026; tip=f'<b>Fall {f}, scenarios</b>'+''.join(f'<br>{STY[k][3]}: {fmt(S[k][i])}' for k in 'ABCD'); dots=[(S[k][i],STY[k][0]) for k in 'ABCD']
        ch.hover(f,tip,half,dots)
    return ch.svg('K-12 enrollment, actual and four scenarios to fall 2030')

def chart_history():
    ch=Chart(880,380,1993,2026,870000,990000,ml=64,mr=60,mt=30)
    ch.ygrid([880000,910000,940000,970000],lambda v:f'{v/1000:.0f}K',zero_bold=False)
    ch.xticks([1993,1998,2003,2008,2013,2018,2023,2026])
    ch.line([(sy-1,tot[sy]) for sy in sorted(tot)],GREEN,3)
    for x,y,t,dx,dy,a in [(PEAKFALL,tot[PEAK],f'{fmt(tot[PEAK])} (peak, fall 2002)',0,-12,'middle'),(2019,948828,'948,828',-6,-12,'middle'),(2020,911465,'911,465',22,24,'middle'),(2024,915932,'915,932',-8,-12,'middle'),(2025,900487,'900,487',-12,22,'end'),(2026,881095,'881,095',0,26,'middle')]:
        ch.dot(x,y,NEG if x>=2025 else GREEN,5); ch.text(ch.X(x)+dx,ch.Y(y)+dy,t,13,INK,a,'700',px=False)
    ch.text(ch.X(2012),ch.Y(898000),'−15,445 in fall 2025',17,NEG,'middle','700',px=False)
    ch.text(ch.X(2012),ch.Y(898000)+25,'−19,392 in fall 2026',17,NEG,'middle','700',px=False)
    ch.text(ch.X(2014.6),ch.Y(922000),'−37,363 in fall 2020 (pandemic)',13,MID,'middle',px=False)
    half=(ch.X(1)-ch.X(0))/2
    for sy in sorted(tot):
        fy=sy-1; prev=tot.get(sy-1); ch_=f'<br>Change from fall {fy-1}: {sg(tot[sy]-prev)}' if prev else ''
        ch.hover(fy,f'<b>Fall {fy}</b><br>Enrollment (PK–12): {fmt(tot[sy])}{ch_}',half,[(tot[sy],GREEN)])
    return ch.svg('Massachusetts public school enrollment, fall 1993 to fall 2026')

def chart_pop():
    ch=Chart(880,300,2009.6,2026.6,6500000,7200000,ml=64,mr=40,mt=24,mb=34)
    ch.ygrid([6600000,6800000,7000000,7200000],lambda v:f'{v/1e6:.1f}M',zero_bold=False)
    ch.xticks([2010,2012,2014,2016,2018,2020,2022,2024,2026])
    ch.line([(y,POP10[y]) for y in range(2010,2020)],LIGHT,3); ch.line([(y,POP26[y]) for y in range(2020,2027)],GREEN,3)
    for y,v,col,dx,dy,a in [(2010,POP10[2010],LIGHT,6,-14,'start'),(2019,POP10[2019],LIGHT,0,-12,'middle'),(2020,POP26[2020],GREEN,8,26,'start'),(2025,POP26[2025],GREEN,-6,-13,'end'),(2026,POP26[2026],GREEN,6,26,'end')]:
        ch.dot(y,v,col,5); ch.text(ch.X(y)+dx,ch.Y(v)+dy,fmt(v),13,INK,a,'700',px=False)
    half=(ch.X(1)-ch.X(0))/2
    for y in range(2010,2027):
        v=POP10[y] if y<2020 else POP26[y]; prev=(POP10 if y<2021 else POP26).get(y-1) if y!=2020 else None
        vin='2010–2019 intercensal estimate' if y<2020 else 'Vintage 2026'
        t=f'<br>Change from July {y-1}: {sg(v-prev)}' if prev else ''
        ch.hover(y,f'<b>July {y}</b><br>Population: {fmt(v)}{t}<br><i>{vin}</i>',half,[(v,GREEN if y>=2020 else LIGHT)])
    return ch.svg('Massachusetts total population, 2010 to 2026')

def chart_ageband():
    ch=Chart(432,340,0,3,-60000,230000,ml=58,mr=8,mb=44)
    ch.ygrid([-50000,0,50000,100000,150000,200000],lambda v:sk(v))
    for i,(lab,v) in enumerate(zip(['Under 18','18 to 64','65 and over'],chg)):
        ch.bar(i+.5,v,86,NEG if v<0 else GREEN,tip=f'<b>{lab}</b><br>July 2020 to July 2025: {sg(v)}'); ch.text(ch.X(i+.5),ch.Y(v)+(-8 if v>0 else 22),sg(v),14,INK,'middle','700',px=False)
        ch.text(ch.X(i+.5),ch.h-18,lab,13,MID,'middle',px=False)
    return ch.svg('Change in population by age group, 2020 to 2025')

def chart_components():
    ch=Chart(432,340,0,6,-70000,100000,ml=58,mr=8,mb=44)
    ch.ygrid([-60000,-30000,0,30000,60000,90000],lambda v:sk(v))
    COL={'Births minus deaths':LIGHT,'Net international migration':GREEN,'Net domestic migration':NEG,'Residual':'#b8c0cc'}
    for i,y in enumerate(yrs):
        pos=0;neg=0
        for nm,vals in zip(COL,(nat,intl,dom,res)):
            v=vals[i]; tp=f'<b>Year to July {y}</b><br>{nm}: {sg(v)}'
            if v>=0: ch.rect(ch.X(i+.5)-23,ch.Y(pos+v),46,ch.Y(pos)-ch.Y(pos+v),COL[nm],tp); pos+=v
            else: ch.rect(ch.X(i+.5)-23,ch.Y(neg),46,ch.Y(neg+v)-ch.Y(neg),COL[nm],tp); neg+=v
        ch.text(ch.X(i+.5),ch.Y(pos)-7,sg(npc[i]),11,INK,'middle','700',px=False)
        ch.text(ch.X(i+.5),ch.h-18,f"'{str(y)[2:]}",12,MID,'middle',px=False)
    return ch.svg('Components of population change'),lg([('box',c_,n_) for n_,c_ in COL.items()])

def chart_race():
    ch=Chart(880,380,2012.5,2026.5,-42000,20000,ml=64,mr=10,mb=34)
    ch.ygrid([-40000,-30000,-20000,-10000,0,10000,20000],lambda v:sk(v))
    ch.xticks([2013+i for i in range(14)],["'"+str(2013+i)[2:] for i in range(14)])
    for fy in range(2013,2027):
        sy=fy+1; w=d.loc[sy,'wh']-d.loc[sy-1,'wh']; t=d.loc[sy,'total_cnt']-d.loc[sy-1,'total_cnt']; o=t-w
        ch.bar(fy-.2,w,19,MID); ch.bar(fy+.2,o,19,GREEN if o>0 else NEG); ch.dot(fy,t,INK,4.5)
        if fy>=2022:
            ch.text(ch.X(fy-.2),ch.Y(w)+16,fmt(w/1000,1)+'K',11,MID,'middle',px=False)
            ch.text(ch.X(fy+.2),ch.Y(o)+(-7 if o>0 else 16),('+' if o>0 else '')+fmt(o/1000,1)+'K',11,GREEN if o>0 else NEG,'middle','700',px=False)
        ch.hover(fy,f'<b>Fall {fy} vs. fall {fy-1}</b><br>White students: {sg(int(w))}<br>All other groups: {sg(int(o))}<br>Total change: {sg(int(t))}',(ch.X(1)-ch.X(0))/2)
    ch.text(ch.X(2020)+30,ch.Y(-36000),'pandemic',12,MID,'start',px=False)
    return ch.svg('Change in white enrollment and in all other groups, fall 2013 to fall 2026'),lg([('box',MID,'White students'),('hatch',None,'All other groups combined (blue = growth, red = decline)'),('circle',INK,'Total change')])

def chart_within():
    ch=Chart(880,340,2011.5,2026.5,-19000,13000,ml=64,mr=10,mb=34)
    ch.ygrid([-15000,-10000,-5000,0,5000,10000],lambda v:sk(v))
    ch.xticks([2012+i for i in range(15)],["'"+str(2012+i)[2:] for i in range(15)])
    for fy in range(2012,2027):
        v=within(fy); ch.bar(fy,v,32,GREEN if v>0 else NEG)
        if fy>=2021: ch.text(ch.X(fy),ch.Y(v)+(-8 if v>0 else 18),sg(v),12,INK,'middle','700',px=False)
        ch.hover(fy,f'<b>Fall {fy}</b><br>Grades 1–12 now minus grades K–11 a year ago:<br>{sg(v)}',(ch.X(1)-ch.X(0))/2)
    ch.text(ch.X(2016),ch.Y(6500),'Before the pandemic: −1,000 to +3,000',12.5,MID,'middle',px=False)
    ch.text(ch.X(2023),ch.Y(12200),'2022–24: +7,000 to +8,000',12.5,GREEN,'middle','700',px=False)
    return ch.svg('Net change within existing grades')

def chart_white():
    ys=list(range(2020,2026)); wh={y:int(d.loc[y+1,'wh']) for y in ys}
    ch=Chart(880,330,2019.6,2025.9,440000,620000,ml=64,mr=10,mt=24,mb=34)
    ch.ygrid([450000,500000,550000,600000],lambda v:f'{v/1000:.0f}K',zero_bold=False)
    ch.xticks(ys,[f'{y}' for y in ys])
    ch.line([(y,NHW[y]) for y in ys],LIGHT,3); ch.line([(y,wh[y]) for y in ys],MID,3)
    for y,col,dy in [(2020,LIGHT,-12),(2025,LIGHT,-12)]: ch.dot(y,NHW[y],LIGHT,5); ch.text(ch.X(y)+(0 if y==2020 else -4),ch.Y(NHW[y])+dy,fmt(NHW[y]),13,INK,'middle' if y==2020 else 'end','700',px=False)
    for y,dy in [(2020,24),(2025,24)]: ch.dot(y,wh[y],MID,5); ch.text(ch.X(y)+(0 if y==2020 else -4),ch.Y(wh[y])+dy,fmt(wh[y]),13,INK,'middle' if y==2020 else 'end','700',px=False)
    half=(ch.X(1)-ch.X(0))/2
    for y in ys: ch.hover(y,f'<b>{y}</b><br>White children ages 5–17 (Census, July): {fmt(NHW[y])}<br>White students (DESE, October): {fmt(wh[y])}',half,[(NHW[y],LIGHT),(wh[y],MID)])
    return ch.svg('White school-age population and white enrollment, 2020 to 2025')

def chart_ages():
    ch=Chart(432,340,-0.5,17.5,60000,90000,ml=54,mr=8,mb=52)
    ch.ygrid([60000,70000,80000,90000],lambda v:f'{v/1000:.0f}K',zero_bold=False)
    ch.xticks([0,5,9,13,17],['0','5','9','13','17'],size=12)
    ch.text(ch.w/2,ch.h-8,'Age on July 1, 2025 (each point is one birth-year group)',12,MID,'middle',px=False)
    ch.line([(a,ages[a]) for a in range(18)],LIGHT,2)
    for a in range(18):
        col=GREEN if a<=5 else (NEG if a>=13 else LIGHT)
        ch.dot(a,ages[a],col,5.5 if col!=LIGHT else 4,tip=f'<b>Age {a}</b><br>{fmt(ages[a])} children')
    ch.text(ch.X(2.5),ch.Y(ages[2])+32,'Not yet in school',12,GREEN,'middle','700',px=False); ch.text(ch.X(2.5),ch.Y(ages[2])+47,f'about {round(a05.mean(),-2):,.0f} per age',12,GREEN,'middle',px=False)
    ch.text(ch.X(11.8),ch.Y(ages[14])+46,'About to age out',12,NEG,'middle','700',px=False); ch.text(ch.X(11.8),ch.Y(ages[14])+61,'75,500–84,700 per age',12,NEG,'middle',px=False)
    ch.text(ch.X(9),ch.Y(ages[9])-24,'School age: 70,000–75,000',12,MID,'middle',px=False)
    return ch.svg('Children by age cohort, ages 0 to 17')

def chart_aging():
    ch=Chart(432,340,0,5,-20000,0,ml=54,mr=8,mt=8,mb=52)
    ch.ygrid([-20000,-15000,-10000,-5000,0],lambda v:fmt(v/1000)+'K')
    for i,v in enumerate(aging):
        ch.bar(i+.5,v,56,NEG if i==0 else '#d98c84',tip=f'<b>Year to July {2026+i}</b><br>Change from aging alone: {fmt(v)}'); ch.text(ch.X(i+.5),ch.Y(v)+20,fmt(v),13,'#fff' if i==0 else INK,'middle','700',px=False)
        ch.text(ch.X(i+.5),ch.h-30,f'Jul {2026+i}',12,MID,'middle',px=False)
    ch.text(ch.w/2,ch.h-8,'Year to July 1',12,MID,'middle',px=False)
    return ch.svg('Change in the 5 to 17 population from aging alone')

def chart_edu():
    H=[(fy,K12[fy+1]) for fy in range(2018,2027)]
    ch=Chart(880,330,2018,2031.2,830000,930000,ml=64,mr=10,mt=14,mb=34)
    ch.ygrid([840000,860000,880000,900000,920000],lambda v:f'{v/1000:.0f}K',zero_bold=False)
    ch.xticks([2018,2020,2022,2024,2026,2028,2030])
    ch.line(H,INK,3.5); ch.line([(2025,867822),(2030,849222)],DKGREEN,3,'7 5')
    ch.dot(2030,849222,DKGREEN,5.5,tip='<b>Edunomics Lab, 2030–31</b><br>Projected K–12: 849,222 (−2%)')
    ch.dot(2025,867822,INK,5.5); ch.dot(2026,K12[2027],NEG,6.5,tip='<b>Fall 2026, actual</b><br>K–12: 848,461')
    ch.text(ch.X(2030)-8,ch.Y(849222)+24,'849,222',13,DKGREEN,'end','700',px=False)
    ch.text(ch.X(2026)-6,ch.Y(K12[2027])+24,'848,461',13,NEG,'end','700',px=False)
    ch.text(ch.X(2027.2),ch.Y(868000),'Edunomics Lab projection',13,DKGREEN,'start','700',px=False)
    ch.text(ch.X(2018.1),ch.Y(K12[2019])-12,'Actual',13,MID,'start','700',px=False)
    half=(ch.X(1)-ch.X(0))/2
    for f in range(2018,2027): ch.hover(f,f'<b>Fall {f}</b><br>Actual K–12: {fmt(K12[f+1])}',half,[(K12[f+1],INK)])
    return ch.svg('Massachusetts K-12 enrollment, actual, and the Edunomics Lab projection')

def chart_leo():
    items=[('Vermont',-8),('New Hampshire',-6),('Rhode Island',-6),('Maine',-5),('New York',-5),('U.S. total',-5),('Connecticut',-4),('New Jersey',-3),('Massachusetts, Edunomics, five years',-2)]
    rows_=[('Massachusetts, actual, fall 2026 alone',-2.2,NEG)]+[(n,v,DKGREEN if n.startswith('Mass') else (MID if n=='U.S. total' else LIGHT)) for n,v in items]
    ch=Chart(880,360,-9,0,0,len(rows_)+1,ml=290,mr=40,mt=6,mb=32)
    for t in (-8,-6,-4,-2,0):
        ch.add(f'<line x1="{ch.X(t):.1f}" x2="{ch.X(t):.1f}" y1="{ch.mt}" y2="{ch.h-ch.mb}" stroke="{GRID if t else INK}"/>'); ch.text(ch.X(t),ch.h-10,(f'{t}%'.replace('-','−')) if t else '0%',12,MID,'middle',px=False)
    for i,(n,v,col) in enumerate(rows_):
        yy=len(rows_)-i; ym=ch.Y(yy); lab=str(v).replace('-','−')+'%'
        ch.add(f'<rect class="tp" x="{ch.X(v):.1f}" y="{ym-13:.1f}" width="{ch.X(0)-ch.X(v):.1f}" height="26" fill="{col}" rx="2" data-tip="{esc("<b>"+n+"</b><br>"+lab)}"/>')
        ch.add(f'<text x="{ch.ml-10}" y="{ym+5:.1f}" font-size="14" fill="{INK}" text-anchor="end" font-weight="{700 if n.startswith("Mass") else 400}">{esc(n)}</text>')
        ch.add(f'<text x="{ch.X(v)-6:.1f}" y="{ym+5:.1f}" font-size="14" fill="{INK}" text-anchor="end" font-weight="700">{lab}</text>')
    return ch.svg('Edunomics projections and Massachusetts actual')

def chart_staff():
    ks=list(range(2019,2027)); lab=[f"'{k-1-2000}–{str(k)[2:]}" for k in ks]
    a=Chart(432,330,2018.4,2026.6,130000,152000,ml=60,mr=10,mt=24,mb=34); a.ygrid([135000,140000,145000,150000],lambda v:f'{v/1000:.0f}K',zero_bold=False); a.xticks(ks,lab,size=11)
    a.line([(k,STAFF[k]) for k in ks],GREEN,3)
    b=Chart(432,330,2018.4,2026.6,890000,960000,ml=60,mr=10,mt=24,mb=34); b.ygrid([900000,920000,940000,960000],lambda v:f'{v/1000:.0f}K',zero_bold=False); b.xticks(ks,lab,size=11)
    b.line([(k,tot[k]) for k in ks],NEG,3)
    for k in ks:
        per=STAFF[k]/tot[k]*1000; tp=f'<b>{k-1}–{str(k)[2:]}</b><br>Staff FTE: {fmt(STAFF[k])}<br>Enrollment (fall {k-1}): {fmt(tot[k])}<br>Staff per 1,000 students: {per:.1f}'
        a.hover(k,tp,(a.X(1)-a.X(0))/2,[(STAFF[k],GREEN)]); b.hover(k,tp,(b.X(1)-b.X(0))/2,[(tot[k],NEG)])
    for k,anc in [(2019,'start'),(2026,'end')]:
        a.dot(k,STAFF[k],GREEN,5); a.text(a.X(k)+(-4 if k==2026 else 4),a.Y(STAFF[k])+(-12 if k==2026 else 24),fmt(STAFF[k]),13,INK,anc,'700',px=False)
        b.dot(k,tot[k],NEG,5); b.text(b.X(k)+(-4 if k==2026 else 4),b.Y(tot[k])+(24 if k==2026 else -12),fmt(tot[k]),13,INK,anc,'700',px=False)
    return a.svg('Total school staff FTE, 2018-19 to 2025-26'),b.svg('Public school enrollment, fall 2018 to fall 2025')

def chart_cities():
    ch=Chart(880,400,-1,5.4,-9,0.5,ml=64,mr=20,mt=14,mb=46)
    for t in (-8,-6,-4,-2,0):
        y=ch.Y(t); ch.add(f'<line x1="{ch.ml}" x2="{ch.w-ch.mr}" y1="{y:.1f}" y2="{y:.1f}" stroke="{INK if t==0 else GRID}"/>'); ch.add(f'<text x="{ch.ml-8}" y="{y+4.5:.1f}" font-size="13" fill="{MID}" text-anchor="end">{str(t).replace("-","−")}%</text>')
    for t in (-1,0,1,2,3,4,5):
        x=ch.X(t); ch.add(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{ch.mt}" y2="{ch.h-ch.mb}" stroke="{INK if t==0 else GRID}"/>'); ch.add(f'<text x="{x:.1f}" y="{ch.h-ch.mb+20}" font-size="13" fill="{MID}" text-anchor="middle">{("+" if t>0 else "")+str(t).replace("-","−")}%</text>')
    ch.text(ch.X(2),ch.h-6,'Population change, July 2024 to July 2025',13,MID,'middle',px=False)
    ch.text(16,ch.Y(-4.5),'Enrollment change, fall 2024 to fall 2025',13,MID,'middle',px=False,extra=f'transform="rotate(-90 16 {ch.Y(-4.5):.1f})"')
    lab={'Everett':(8,-8,'start'),'Framingham':(8,4,'start'),'Marlborough':(8,4,'start'),'Boston':(-9,4,'end'),'Worcester':(8,4,'start'),'Chelsea':(-8,-8,'end'),'Lowell':(-8,16,'end'),'Lynn':(8,-6,'start'),'Springfield':(8,14,'start')}
    for _,z in CITY.iterrows():
        x,y=z['dp%'],z['dt1%']
        ch.dot(x,y,GREEN,6,tip=f"<b>{z['n']}</b><br>Population: {'+' if x>0 else ''}{fmt(x,1)}%<br>Enrollment: {fmt(y,1)}%")
        if z['n'] in lab: dx,dy,a=lab[z['n']]; ch.text(ch.X(x)+dx,ch.Y(y)+dy,z['n'],12,INK,a,px=False)
    return ch.svg('City population change vs. enrollment change')

# ---------- slides ----------
def cap(t): return f'<p class="caption" style="margin-bottom:6px">{t}</p>'
S_=[]
def sl(title,html): S_.append(f'<section class="slide" data-title="{esc(title)}">{html}</section>')
TITLES=['Overview','1. Enrollment and population','2. White students and other groups','3. Age structure','4. Four possible futures','5. Edunomics','6. Staffing','7. Conclusion','How this was made']
JUMP=TITLES.index('4. Four possible futures')
comp_svg,comp_leg=chart_components(); race_svg,race_leg=chart_race(); staff_a,staff_b=chart_staff()
sA=S['A']; per1k0=STAFF[2019]/tot[2019]*1000; per1k1=STAFF[2026]/tot[2026]*1000
whp=NHW[2025]/NHW[2020]-1; whe=d.loc[2026,'wh']/d.loc[2021,'wh']-1

sl(TITLES[0],f'''<header class="top"><div class="kicker">Massachusetts · Public school enrollment · 2026 and beyond</div>
<h1>Massachusetts enrollment is falling, and the next few years look similar</h1>
<div class="byline">An independent look at fall 2026 enrollment and what the state's age structure implies through 2030. I used public files from DESE and the Census Bureau. The scenarios below are arithmetic on recent patterns. They are not forecasts.</div></header>
<div class="herobox"><div class="htitle">Public K–12 enrollment, actual and four scenarios to fall 2030</div>{scen_chart(880,380)}
{scen_leg}
<p style="margin:6px 0 4px"><button class="nextbtn" style="background:#fff;color:#1f5fa8;border:1px solid #b9cde6;font-size:13px;font-weight:600;padding:5px 12px" onclick="show({JUMP})">Jump to the four scenarios →</button></p>
{cap('Source: actual enrollment from DESE, October 1 counts by grade, fall 2018–2026 (enrollment data, not Census). Scenario lines are my calculations from those counts; the method is on the &ldquo;Four possible futures&rdquo; slide.')}</div>
<div class="keybox"><h3>What the data show</h3><ul>
<li>Enrollment fell 15,445 in fall 2025 and 19,392 in fall 2026, to 881,095. That is the lowest count since fall 1993, and the 2026 drop is the biggest outside the pandemic in the 33 years of data DESE publishes.</li>
<li>White enrollment has dropped about 12,000 a year since 2013. Until fall 2024, growth in Hispanic, Black, Asian and multiracial enrollment roughly made up for it. In the last two school years it has not.</li>
<li>The state's population grew through July 2025, then fell by {fmt(-npc[-1])} in the year to July 2026, to {fmt(POP26[2026])}. It is also getting older: from July 2020 to July 2025, the latest age detail, there were 43,000 fewer people under 18 and 191,000 more who were 65 and over. The children now ages 0 to 5 are already counted by the Census Bureau. They are in smaller classes (about {round(a05.mean(),-2):,.0f} per age) than the teenagers about to leave school (about {round(a1317.mean(),-2):,.0f} per age), so the school-age population should keep falling year after year.</li>
<li>Reversing that would take a large influx of new students. Without one, continued declines over the next few years are close to certain.</li></ul></div>''')

sl(TITLES[1],f'''<h2>1. Enrollment is falling, and the state's population has stopped growing</h2>
<p>Public school enrollment peaked at {fmt(tot[PEAK])} in fall 2002. After the pandemic drop it stayed between 911,000 and 916,000 for four years. Then it fell by 15,445 in fall 2025 and 19,392 in fall 2026, to 881,095. Over the same period the state's population rose to {fmt(POP26[2025])} in July 2025 (Vintage 2026 estimate), then fell by {fmt(-npc[-1])} to {fmt(POP26[2026])} in July 2026.</p>
<div class="chartbox"><h3 style="margin-top:0">Public school enrollment, fall 1993 to fall 2026</h3>{chart_history()}{cap('Source: DESE statewide enrollment (enrollment data, not Census), October 1 counts, PK–12, fall 1993 to fall 2026. The vertical axis starts at 870,000.')}</div>
<p class="caption" style="margin:-6px 4px 14px">A note on the counts: this analysis sometimes uses K–12 enrollment and sometimes total enrollment. Total enrollment, as in the chart above, also includes preschool (PK) and ungraded special education students (SP). For fall 2026, total enrollment is {fmt(tot[2027])} and K–12 is {fmt(K12[2027])}, a difference of {fmt(int(d.loc[2027,'pk']))} in PK and {fmt(int(d.loc[2027,'sp']))} in SP.</p>
<div class="chartbox"><h3 style="margin-top:0">Total population of Massachusetts, 2010 to 2026</h3>{lg([('solid',GREEN,'Vintage 2026 estimates, 2020–2026'),('solid',LIGHT,'2010–2019 intercensal estimates (earlier vintage)')])}{chart_pop()}{cap('Source: Census Bureau population estimates (population data, not enrollment), total resident population on July 1. 2020–2026 are Vintage 2026, released December 17, 2026, in which July 2025 is revised to 7,149,072 (Vintage 2025 had 7,154,084). 2010–2019 are intercensal estimates from an earlier vintage, so part of the step between 2019 and 2020 reflects the change in vintage. The vertical axis starts at 6.5 million.')}</div>
<h3>What is behind the population change</h3>
<p>Massachusetts grew by {fmt(POP26[2025]-POP26[2020])} from July 2020 to July 2025 and then lost {fmt(-npc[-1])} in the year to July 2026 (all Vintage 2026). Births minus deaths added {fmt(nat[-1])} in that last year. Net international migration, which is people moving in from abroad minus people moving out, not gross arrivals, fell from {fmt(intl[3])} in the year to July 2024 to {fmt(intl[4])} and then {fmt(intl[5])}. Net domestic migration, which is moves to the state from other states minus moves out, has been negative every year since 2021 and was {fmt(dom[5])} in the latest one. Together, net migration turned negative: {fmt(nst['NETMIG2025'])} in the year to July 2025 and {fmt(nst['NETMIG2026'])} in the year to July 2026. The new total can't say how many children moved or why.</p>
<p>Age detail is only available through July 2025 (Vintage 2025). In those five years the population under 18 fell by {fmt(-chg[0])}, ages 18 to 64 rose by {fmt(chg[1])}, and ages 65 and over rose by {fmt(chg[2])}, a total gain of {fmt(sum(chg))} in that vintage.</p>
<div class="two"><div class="chartbox"><h3 style="margin-top:0">Change in population by age, July 2020 to July 2025 (Vintage 2025)</h3>{chart_ageband()}{cap('Source: Census Bureau Population Estimates, Vintage 2025, by age (population data, not enrollment).')}</div>
<div class="chartbox"><h3 style="margin-top:0">What changed the population each year (Vintage 2026)</h3>{comp_svg}{comp_leg}{cap('Source: Census Bureau Vintage 2026 state components of change, years ending July 1 (population data, not enrollment). The number above each bar is the net population change; the gray residual is the Census Bureau&rsquo;s unexplained remainder. Hover for each component.')}</div></div>
<h3>Where enrollment fell the most, the population did not fall</h3>
<p>This chart looks at 14 large cities, including those with the biggest drops. Most lost students from 2024 to 2025 while their populations were flat or growing. Everett lost 5.5% of its students while its population grew 4.6%. Framingham lost 7.0% of its students with a population change of about −0.1%.</p>
<div class="chartbox">{chart_cities()}{cap('Source: DESE district enrollment by grade, fall 2024 to fall 2025 (enrollment data), and Census Bureau city population estimates, Vintage 2025, July 2024 to July 2025 (population data). Population estimates for cities have wide margins of error and may be slow to pick up families who leave. Hover over a point for the city.')}</div>''')

sl(TITLES[2],f'''<h2>2. Growth in other racial groups offset the steady drop in white students until recently</h2>
<p>The number of white students has dropped by roughly 12,000 a year since 2013, and between 9,000 and 15,000 in any year outside the pandemic. For most of that time, growth in all other groups combined was about the same size, which brought new students into schools and kept total enrollment nearly flat. In the three falls from 2022 to 2024, other groups added 13,000 to 14,000 students a year. They lost 625 in fall 2025 and 6,489 in fall 2026 (Hispanic −4,085, Black −1,254, Asian −1,415, multiracial +343).</p>
<div class="chartbox">{race_leg}{race_svg}{cap('Source: DESE enrollment by race and ethnicity (enrollment data, not Census), fall 2013 to fall 2026. Statewide race counts are rebuilt by summing school-level percentages times enrollment, which is accurate to within a few dozen students statewide. Hover over a year for the numbers.')}</div>
<h3>Where the change in enrollment comes from</h3>
<p>Total enrollment changes in three parts. The first is the kindergarten class compared with the grade 12 class that left. The second is grades 1 to 12 compared with the grade below them a year earlier. The third is preschool and ungraded special education. Each part comes straight from DESE counts, and together they add up to the total change.</p>
<div class="chartbox"><table><thead><tr><th>Component</th><th class="num">Fall 2025</th><th class="num">Fall 2026</th></tr></thead><tbody>
<tr><td>Kindergarten minus the prior year's grade 12</td><td class="num">{fmt(ACC[2025][0])}</td><td class="num">{fmt(ACC[2026][0])}</td></tr>
<tr><td>Grades 1–12 minus the prior year's grades K–11</td><td class="num">{fmt(ACC[2025][1])}</td><td class="num">{fmt(ACC[2026][1])}</td></tr>
<tr><td>Change in preschool and ungraded special education</td><td class="num">{fmt(ACC[2025][2])}</td><td class="num">{fmt(ACC[2026][2])}</td></tr>
<tr><td><b>Total change</b></td><td class="num"><b>{fmt(ACC[2025][3])}</b></td><td class="num"><b>{fmt(ACC[2026][3])}</b></td></tr></tbody></table>
{cap('Source: DESE enrollment by grade, October 1 counts (enrollment data, not Census). Grade counts can&rsquo;t separate transfers, retention, graduation, dropouts or migration.')}</div>
<h3>Fewer students are joining existing classes</h3>
<p>One way to see net arrivals is to compare each grade this October with the grade below it last October. If there are more 5th graders now than 4th graders a year ago, students joined the class, whether from another state, another country, a private school or home schooling. If there are fewer, students left. For grades 1 to 12 combined, it was +7,000 to +8,000 each fall from 2022 to 2024. It was −4,449 in fall 2025 and −8,031 in fall 2026.</p>
<div class="chartbox">{chart_within()}{cap('Source: DESE enrollment by grade (enrollment data, not Census). Each bar is students in grades 1–12 in that fall minus students in grades K–11 the year before.')}</div>
<h3>The drop in white students mostly follows the white school-age population</h3>
<p>Census estimates show the number of white, non-Hispanic children ages 5 to 17 in Massachusetts fell from {fmt(NHW[2020])} in July 2020 to {fmt(NHW[2025])} in July 2025, a drop of {fmt(NHW[2020]-NHW[2025])} ({fmt(-whp*100,1)}%). White enrollment fell from {fmt(int(d.loc[2021,'wh']))} to {fmt(int(d.loc[2026,'wh']))} over the same five years, a drop of {fmt(int(d.loc[2021,'wh']-d.loc[2026,'wh']))} ({fmt(-whe*100,1)}%). Enrollment fell a little more than the population, which leaves room for a small shift to other options, but most of the decline tracks fewer white children in the state. The youngest white age groups are the smallest: about 32,000 to 34,000 children at each age from 0 to 4, against 42,600 to 48,200 at ages 13 to 17. The Census numbers include people moving in and out, so they can't separate fewer births from families leaving.</p>
<div class="chartbox">{lg([('solid',LIGHT,'White, non-Hispanic children ages 5–17 (Census)'),('solid',MID,'White students enrolled (DESE)')])}{chart_white()}{cap('Sources: Census Bureau Vintage 2025 population estimates by age, race alone and Hispanic origin, July 1 (population data); DESE enrollment, October 1, all grades including preschool (enrollment data). The vertical axis starts at 440,000.')}</div>''')

sl(TITLES[3],f'''<h2>3. The classes starting school are smaller than the ones finishing</h2>
<p>The Census Bureau estimates about {round(a05.mean(),-2):,.0f} children at each age from 0 to 5 in Massachusetts. At ages 13 to 17 there are 75,500 to 84,700 at each age. Every year the oldest class turns 18 and a smaller one turns 5, so the school-age population shrinks even if no one moves. The children who will start kindergarten through fall 2030 have already been born. For comparison, public kindergarten enrolled 59,055 children in fall 2026 and the senior class had 67,692. The right-hand chart is a mechanical calculation from the July 2025 age distribution. It ignores migration and deaths, so it is neither an observed change nor an enrollment forecast. Migration can add children, as it did from 2022 to 2024. Its first bar, the year to July 2026, has already ended.</p>
<div class="two"><div class="chartbox"><h3 style="margin-top:0">Children by age cohort</h3>{chart_ages()}{cap('Source: Census Bureau Vintage 2025 population estimates (population data, not enrollment), July 1, 2025, race alone summed across groups.')}</div>
<div class="chartbox"><h3 style="margin-top:0">Change in the 5–17 population from aging alone</h3>{chart_aging()}{cap('Source: my calculation from the same Census estimates: the age-4 class turning 5 minus the age-17 class turning 18, then age 3 minus 16, and so on. Ignores migration and deaths (small at these ages). Not an observed change and not an enrollment forecast.')}</div></div>''')

def rng(k):
    v=[S[k][i]-S[k][i+1] for i in range(4)]; r=lambda x:fmt(round(x/500)*500); return f'{r(min(v))} to {r(max(v))}'
def pat(k): return f'{fmt(S[k][4])} by fall 2030, a loss of {fmt(S[k][0]-S[k][4])}'
sl(TITLES[4],f'''<h2>4. What might the next four years hold?</h2>
<p>To see where enrollment goes if a recent pattern continues, I started with the fall 2026 count in each grade and moved every grade up one each year. The number of students who join or leave each class along the way comes from one of four recent periods. In each year, the new kindergarten class is set to the fall 2026 count of 59,055, since the younger age cohorts coming up are all similar in size.</p>
<ul class="plain">
<li><b style="color:{NEG}">Fall 2026 pattern repeats.</b> This fall, grades 1 to 12 had 8,031 fewer students than the grade below them a year earlier. If that keeps happening, K–12 enrollment is {pat('A')}, or {rng('A')} a year.</li>
<li><b style="color:{MID}">Fall 2025 pattern.</b> In fall 2025, grades 1 to 12 had 4,449 fewer students than the grade below them a year earlier. If that keeps happening, K–12 enrollment is {pat('B')}, or {rng('B')} a year.</li>
<li><b style="color:#4a78a8">Pre-pandemic pattern.</b> In falls 2018 and 2019, classes gained a net 1,701 and 1,617 students as they moved up. Enrollment still fell by 2,300 and 3,300 those years, because the kindergarten classes were smaller than the senior classes. This pattern gets to {pat('C')}.</li>
<li><b style="color:{POS}">Average of falls 2023–25.</b> Two years of strong gains due to immigration (+7,159 and +8,310) and one of loss (−4,449) average out to about +3,700 a year. K–12 enrollment would reach {pat('D')}.</li></ul>
<div class="chartbox">{scen_leg}{scen_chart(880,380)}{cap('Source: my calculations from DESE enrollment by grade (enrollment data, not Census). Each scenario uses the grade-to-grade ratios (this fall&rsquo;s students in a grade divided by last fall&rsquo;s students in the grade below) from the period named. K–12 excludes preschool. Hover over a year for the numbers.')}</div>
<p>Every scenario goes down, because the classes entering are smaller than the classes leaving. The gap between the fall 2026 pattern and the 2023–25 average is about {fmt(round(S['D'][4]-S['A'][4],-3))} students by 2030. If kindergarten went back to its fall 2025 size (60,871), the fall 2026 pattern would end about {fmt(round(kbonus,-2))} students higher. Holding K–12 enrollment flat in fall 2027 would require a net gain of about {fmt(round(breakeven,-2))} students in continuing grades. That is the number needed to offset a kindergarten class (59,055) that is {fmt(round(breakeven))} smaller than the grade 12 class leaving (67,692). It is about {fmt(round(improve,-2))} better than the fall 2026 pattern would imply, and just above the gain of {fmt(within(2024))} recorded in fall 2024.</p>''')

sl(TITLES[5],f'''<h2>5. Edunomics projected a five-year decline that Massachusetts has already passed in one year</h2>
<p>Edunomics Lab at Georgetown published <a href="https://edunomicslab.org/leo/">state enrollment projections</a> earlier this December under the headline &ldquo;All 50 states projected to lose enrollment in 5 years.&rdquo; For Massachusetts it projects a drop of 18,600 students over five years, from 867,822 in 2025–26 to 849,222 in 2030–31 (−2%). Massachusetts K–12 enrollment fell by 19,361, from 867,822 to 848,461, between fall 2025 and fall 2026. That is already below the 2030–31 number. The data file behind the LEO map lists 849,246 for 2030–31 instead of 849,222, a 24-student difference that doesn't change the comparison.</p>
<div class="chartbox">{lg([('solid',INK,'Actual (DESE)'),('dash',DKGREEN,'Edunomics Lab projection')])}{chart_edu()}{cap('Sources: actual K–12 enrollment from DESE (enrollment data, not Census); Edunomics Lab, LEO: Long-Term Enrollment Outlook (<a href="https://edunomicslab.org/leo/">edunomicslab.org/leo</a>), Massachusetts projection from 2025–26 to 2030–31, updated December 11, 2026; the 2030–31 figure of 849,222 is the one in the page&rsquo;s Massachusetts summary, and the map&rsquo;s embedded data file shows 849,246. I drew the straight line between the two published endpoints. The vertical axis starts at 830,000.')}</div>
<h3>Other states</h3>
<p>On the Edunomics map, the U.S. is at −5%, or 2,220,411 fewer students. Vermont, New Hampshire and Rhode Island have larger projected declines than Massachusetts.</p>
<div class="chartbox">{chart_leo()}{cap('Source: Edunomics Lab LEO state map, whole-percent values. I checked them against the projected 2025–26 and 2030–31 values in the map&rsquo;s embedded data file. The Massachusetts actual bar is DESE K–12 enrollment, fall 2025 to fall 2026, which is one year, not five.')}</div>''')

sl(TITLES[6],f'''<h2>6. School staffing has gone up while enrollment has gone down</h2>
<p>Total school staff in Massachusetts rose from {fmt(round(STAFF[2019]))} full-time equivalents (FTE) in 2018–19 to {fmt(round(STAFF[2026]))} in 2025–26, up {fmt((STAFF[2026]/STAFF[2019]-1)*100,1)}%. Over those years enrollment fell {fmt((1-tot[2026]/tot[2019])*100,1)}%, from {fmt(tot[2019])} to {fmt(tot[2026])}. That takes the state from {per1k0:.0f} staff for every 1,000 students to {per1k1:.0f}. It leaves the question of how long this can go on as enrollment keeps falling, and it may help explain why so many communities are feeling budget pressure in their districts.</p>
<div class="two"><div class="chartbox"><h3 style="margin-top:0">Total school staff, FTE</h3>{staff_a}{cap('Source: DESE Staffing Data by Race/Ethnicity and Gender, all job classifications, state totals (staffing data). The vertical axis starts at 130,000.')}</div>
<div class="chartbox"><h3 style="margin-top:0">Public school enrollment</h3>{staff_b}{cap('Source: DESE statewide enrollment (enrollment data), October 1 of the fall that starts each school year, PK–12. The vertical axis starts at 890,000.')}</div></div>
<div class="hero-sub" style="margin-top:12px"><div><b>{per1k0:.1f}</b> staff per 1,000 students in 2018–19</div><div><b>{per1k1:.1f}</b> staff per 1,000 students in 2025–26</div></div>
<p class="caption">Staff per 1,000 students is my calculation from the two sources above. Staffing for 2026–27 has not been published yet.</p>''')

sl(TITLES[7],f'''<h2>7. Where this leaves things</h2>
<div class="keybox"><h3>What the data show</h3><ul>
<li>White enrollment has fallen by about 12,000 a year for over a decade, tracking the white school-age population. Growth in other groups covered it until recently. In fall 2025 and fall 2026 that stopped, and enrollment fell by 35,000.</li>
<li>The state's population fell by {fmt(-npc[-1])} in the year to July 2026, after growing through July 2025, and it is older. The classes about to age out are bigger than the classes entering, and the children who will start kindergarten over the next several years are already born. Aging alone, calculated from July 2025 ages and ignoring migration, would shrink the 5–17 population by {fmt(-aging[0])} in the year to July 2026 (already over), then by {fmt(-aging[1])}, {fmt(-aging[2])}, {fmt(-aging[3])} and {fmt(-aging[4])} in the years to July 2027 through 2030.</li>
<li>If fall 2026 repeats, K–12 enrollment loses 11,000 to 16,500 students a year, 54,000 by fall 2030. If the 2023–25 average returned, it would still lose about 14,000. Holding K–12 flat in fall 2027 would take a net gain of about {fmt(round(breakeven,-2))} students in continuing grades, just above the largest gain in the data since 2012 ({fmt(within(2024))} in fall 2024).</li>
<li>Edunomics Lab's five-year projection for Massachusetts has already been passed in one year.</li>
<li>Staffing has risen about {fmt((STAFF[2026]/STAFF[2019]-1)*100,0)}% since 2018–19 while enrollment fell about {fmt((1-tot[2026]/tot[2019])*100,0)}%. On the one hand, it seems that these two trends can't continue for much longer. On the other hand, I looked at similar diverging trends in 2017 and thought it couldn't go on, and in fact it has: staffing continues to climb even while enrollment falls.</li></ul>
</div>
<h3>Sources</h3><ul class="plain" style="font-size:14px"><li>DESE, <a href="https://profiles.doe.mass.edu/statereport/enrollmentbygrade.aspx">Enrollment by Grade</a> (October 1 counts; statewide, district and school)</li><li>DESE, <a href="https://profiles.doe.mass.edu/statereport/enrollmentbyracegender.aspx">Enrollment by Race/Ethnicity and Gender</a></li><li>DESE, <a href="https://profiles.doe.mass.edu/statereport/teacherbyracegender.aspx">Staffing Data by Race/Ethnicity and Gender</a> (full-time equivalents, all job classifications)</li><li>Census Bureau, <a href="https://www.census.gov/data/datasets/time-series/demo/popest/2020s-state-total.html">State population totals and components of change</a>, Vintage 2026 (<a href="https://www2.census.gov/programs-surveys/popest/datasets/2020-2026/state/totals/NST-EST2026-ALLDATA.csv">NST-EST2026-ALLDATA.csv</a>; <a href="https://cdn.www.census.gov/newsroom/press-releases/2026/net-international-migration-historic-low.html">release</a>)</li><li>Census Bureau, <a href="https://www.census.gov/data/datasets/time-series/demo/popest/2020s-state-detail.html">State population by age, race and Hispanic origin</a>, Vintage 2025, and <a href="https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/intercensal/state/asrh/">2010–2019 intercensal estimates</a></li><li>Census Bureau, <a href="https://www.census.gov/data/datasets/time-series/demo/popest/2020s-cities-and-towns-total.html">City and town population estimates</a>, Vintage 2025</li><li>Edunomics Lab, Georgetown University, <a href="https://edunomicslab.org/leo/">LEO: Long-Term Enrollment Outlook</a></li></ul>''')

sl(TITLES[8],'''<div class="madebox"><h2>How this was made</h2>
<p>All the data are public files. Enrollment comes from DESE's statewide enrollment data (October 1 counts), including the fall 2026 school-level file, which sums exactly to the state total. Race counts are rebuilt by summing school-level percentages times enrollment. Staffing comes from DESE's Staffing Data by Race/Ethnicity and Gender report, using the total full-time equivalent count across all job classifications. Population comes from the Census Bureau's population estimates: state components of change, and age by race and Hispanic origin using race alone, not race alone or in combination, which double-counts multiracial people. State totals and components of change are Vintage 2026, through July 1, 2026, and age and race detail is Vintage 2025, through July 1, 2025, so I keep each comparison within one vintage and label the period. City estimates are Vintage 2025. Claude pulled and processed the files and ran the calculations, and I reviewed the results.</p>
<p>The scenarios are a cohort roll-forward, described on the &ldquo;Four possible futures&rdquo; slide. They are not predictions. The Massachusetts figures from Edunomics Lab are as published on its site. The other-state values are the whole percents on its published map, which I checked against the projected values in the map&rsquo;s embedded data file. Those files are in the project repository, and I could not independently confirm the 849,222 figure, which differs from the data file&rsquo;s 849,246.</p>
<p class="fine">I left out the district mobility and attrition reports, because they count moves between districts and can't show net arrivals. I also did not estimate citizenship or immigration status for any group.</p></div>''')

css=open('projection/site.css',encoding='utf8').read()
css+='''
svg{display:block;width:100%;height:auto}.chartbox h3{font-size:14px}.leg{display:flex;gap:16px;flex-wrap:wrap;font-size:12.5px;color:var(--muted);margin:2px 0 4px}.leg i{display:inline-block;width:12px;height:12px;margin-right:6px;vertical-align:-1px;border-radius:2px}.leg i.sw{width:22px;height:4px;vertical-align:3px}
.two .chartbox{margin:8px 0}
.hit{fill:transparent;cursor:crosshair}.hg:hover .hit{fill:rgba(31,95,168,.08)}.hdot{opacity:0;pointer-events:none}.hg:hover .hdot{opacity:1}.tp{cursor:pointer}.tp:hover{opacity:.85}
.tip{position:fixed;display:none;z-index:50;pointer-events:none;background:#16202e;color:#fff;font-size:12.5px;line-height:1.45;padding:7px 10px;border-radius:6px;box-shadow:0 2px 8px rgba(0,0,0,.25);max-width:280px}
details.exp{border:1px solid #e3e8ef;border-radius:8px;padding:10px 16px;margin:18px 0;background:#fff}details.exp summary{cursor:pointer;font-weight:700;font-size:15px}
ul.plain li{margin:8px 0}.keybox h3:not(:first-child){margin-top:18px}
@media print{.deck-nav,.arrow,.nextrow,.tip{display:none!important}.slide{display:block!important;page-break-after:always}.wrap{max-width:none}details.exp{display:block}}
'''
js=open('projection/site.js',encoding='utf8').read()
html_=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Massachusetts enrollment: where it goes from here</title><style>{css}</style></head><body>
<nav class="deck-nav"><div class="deck-inner"><span id="navpos"></span><span id="navtitle"></span><div id="dots"></div></div></nav>
<button class="arrow prev" id="prevBtn" aria-label="Previous section">&#8249;</button><button class="arrow next" id="nextBtn" aria-label="Next section">&#8250;</button>
<div class="wrap">{''.join(S_)}<div class="nextrow"><button class="nextbtn" id="nextBottom"></button></div></div><script>{js}</script></body></html>'''
open(OUT,'w',encoding='utf8').write(html_); print('wrote',OUT,len(html_))
