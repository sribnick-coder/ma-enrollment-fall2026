# Pulls DESE Profiles statewide reports (School and District level) into data/. Run from the repo root.
import re,html,csv,sys,urllib.request,urllib.parse,time,http.cookiejar
base='https://profiles.doe.mass.edu/statereport/'
def rows(t):
  out=[]
  for r in re.findall(r'<tr.*?</tr>',t,re.S|re.I):
    out.append([html.unescape(re.sub('<[^>]+>','',x)).strip() for x in re.findall(r'<t[hd].*?</t[hd]>',r,re.S|re.I)])
  return out
def get(page,rt,yr):
  op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())); op.addheaders=[('User-Agent','Mozilla/5.0')]
  t=op.open(base+page,timeout=90).read().decode('utf8','replace')
  f={}
  for m in re.findall(r'<input[^>]*type="hidden"[^>]*>',t):
    n=re.search(r'name="([^"]*)"',m);v=re.search(r'value="([^"]*)"',m)
    if n and (n[1].startswith('__') or 'ctl00' in n[1]): f[n[1]]=html.unescape(v[1]) if v else ''
  f['ctl00$ContentPlaceHolder1$ddReportType']=rt; f['ctl00$ContentPlaceHolder1$ddYear']=str(yr)
  f['ctl00$ContentPlaceHolder1$btnViewReport']='View Report'
  t=op.open(base+page,urllib.parse.urlencode(f).encode(),timeout=180).read().decode('utf8','replace')
  sel=re.findall(r'selected="selected" value="([^"]*)"',t)
  return rows(t),sel
for page in ['enrollmentbyracegender.aspx','enrollmentbygrade.aspx']:
  for rt in ['District','School']:
    for yr in [2025,2026,2027]:
      r,sel=get(page,rt,yr)
      w=csv.writer(open(f'data/prof_{page[:-5]}_{rt}_{yr}.csv','w',newline='',encoding='utf8')); w.writerows(r)
      print(page,rt,yr,sel,len(r),r[-1]); time.sleep(1)
