# DESE Staffing Data by Race/Ethnicity and Gender: state total FTE. Run from the repo root: python scripts/staff.py
import re,html,csv,sys,urllib.request,urllib.parse,http.cookiejar
base='https://profiles.doe.mass.edu/statereport/teacherbyracegender.aspx'
def rows(t):
  return [[html.unescape(re.sub('<[^>]+>','',x)).strip() for x in re.findall(r'<t[hd].*?</t[hd]>',r,re.S|re.I)] for r in re.findall(r'<tr.*?</tr>',t,re.S|re.I)]
def get(yr,cl):
  op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())); op.addheaders=[('User-Agent','Mozilla/5.0')]
  t=op.open(base,timeout=90).read().decode('utf8','replace'); f={}
  for m in re.findall(r'<input[^>]*type="hidden"[^>]*>',t):
    n=re.search(r'name="([^"]*)"',m);v=re.search(r'value="([^"]*)"',m)
    if n and (n[1].startswith('__') or 'ctl00' in n[1]): f[n[1]]=html.unescape(v[1]) if v else ''
  P='ctl00$ContentPlaceHolder1$'
  f.update({P+'ddReportType':'District',P+'ddYear':str(yr),P+'ddDisplay':'Number',P+'ddClassification':cl,P+'btnViewReport':'View Report'})
  t=op.open(base,urllib.parse.urlencode(f).encode(),timeout=180).read().decode('utf8','replace')
  return rows(t),re.findall(r'selected="selected" value="([^"]*)"',t)
if __name__=='__main__':
  # State total staff FTE, all job classifications (classification '1100' = All), school years ending 2013-2026 -> data/staff/staff_fte_state.json
  import json,os; os.makedirs('data/staff',exist_ok=True); out={}
  for y in range(2013,2027):
    r,sel=get(y,'1100'); row=[x for x in r if x[0]=='State Totals'][0]; out[f'1100|{y}']=float(row[-1].replace(',','')); print(y,out[f'1100|{y}'],flush=True)
  json.dump(out,open('data/staff/staff_fte_state.json','w'))
