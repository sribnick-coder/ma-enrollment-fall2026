# Pulls ACS 1-year tables for Massachusetts into data/acs1.csv. Run from the repo root.
import json,urllib.request,time,csv
H={'User-Agent':'Mozilla/5.0'}
def get(t,y,g):
  u=f'https://data.census.gov/api/access/data/table?id=ACSDT1Y{y}.{t}&g={g}'
  for i in range(3):
    try:
      d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=90)); return d['response']['data']
    except Exception as e: err=e; time.sleep(2)
  print('fail',t,y,str(err)[:80]); return None
places={'Boston':'2507000','Worcester':'2582000','Springfield':'2567000','Lowell':'2537000','Cambridge':'2511000','Brockton':'2509000','Lynn':'2537490','New Bedford':'2545000','Quincy':'2555745','Fall River':'2523000','Lawrence':'2534550','Framingham':'2524960'}
w=csv.writer(open('data/acs1.csv','w',newline='')); w.writerow(['geo','year','table','var','val'])
def put(name,t,y,g):
  d=get(t,y,g)
  if not d or len(d)<2: return
  for r in d[1:]:
    for k,v in zip(d[0],r):
      if k.startswith('B') and (k.endswith('E') or k.endswith('M')) and v is not None: w.writerow([name,y,t,k,v])
for y in (2018,2019,2021,2022,2023,2024,2025):
  for t in ('B07404','B07404I','B07404B','B07404H','B07404D','B07004I','B07004B','B07004H','B07401','B07001','B14003','B01001','B01001I','B01001B','B01001H'):
    put('MA',t,y,'040XX00US25'); time.sleep(.15)
  if y>=2022:
    for n,c in places.items():
      for t in ('B01001I','B01001B','B14003'): put(n,t,y,'160XX00US'+c); time.sleep(.1)
  print(y,flush=True)
for t in ('B07404I','B14003','B07401'):
  u=f'https://api.census.gov/data/2024/acs/acs1/groups/{t}.json'
  try:
    v=json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=60))['variables']
    for k in sorted(v):
      if k.endswith('E') and (t!='B07401' or any(z in v[k]['label'] for z in('5 to 17','1 to 4'))) : print(k,v[k]['label'])
  except Exception as e: print(t,e)
