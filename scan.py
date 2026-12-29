import os,json,re,time,urllib.request as http,xml.etree.ElementTree as ET
from pathlib import Path
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse,urlencode
now=int(time.time())
def get(url):
    with http.urlopen(http.Request(url,headers={'User-Agent':'WebVisionRadar/1.0'}),timeout=25) as r:
        return r.read(5000000)
def freelancer():
    data=json.loads(get('https://www.freelancer.com/api/projects/0.1/projects/active/?query=website&limit=100&compact=true'))['result']
    for x in data['projects']:
        if x.get('nonpublic') or x.get('deleted') or x['status']!='active':continue
        b=x.get('budget') or {}
        price='–'.join(str(int(v)) for v in (b.get('minimum'),b.get('maximum')) if v)
        yield x['title'],x['preview_description'] or '',x['submitdate'],'https://www.freelancer.com/projects/'+x['seo_url'],(price+' '+x['currency']['code']+('/h' if x['type']=='hourly' else '')) if price else ''
def people():
    root=ET.fromstring(get('https://www.peopleperhour.com/feed/jobs?keyword=website'))
    if root.tag!='rss':raise ValueError()
    for x in root.findall('.//item'):
        yield x.findtext('title'),x.findtext('description') or '',int(parsedate_to_datetime(x.findtext('pubDate').strip()).timestamp()),x.findtext('link').strip(),''
def classify(name,title,body,date,url,price):
    title=' '.join(title.split())
    s=title.lower()
    if not 0<=now-date<7*86400 or len(title)>145 or '@' in title or re.search(r'\d{8,}',title):return
    if urlparse(url).hostname not in ('www.freelancer.com','www.peopleperhour.com') or not url.startswith('https://'):return
    if not re.search(r'\b(website|web site|landing page|homepage|web design|site|online store|webshop|ecommerce store)\b',s):return
    if re.search(r'deploy|access review|website business content|animation set|copy my|translat|malware|restore|backup|traffic|cold call|sales|crypto|cannabis|ffl |casino|seo |scrap|migration|data entry|commission|speed|bug|fix|security|copywrit|content writ|test(ing|er)|maintenance|backlink|promot|audit|plugin|sell |marketing|lead generation|virtual assistant',s):return
    desc=(s+' '+body[:350].lower())
    tag='Редизайн' if re.search('revamp|redesign|refresh|rebuild',s) else 'Онлайн магазин' if re.search('shopify|store|commerce|shop',s) else 'Целева страница' if 'landing' in s else 'Уебсайт'
    score=50+15*(now-date<86400)+15*bool(re.search('build|design|develop|creat|need|looking for',desc))+10*bool(re.search('business|company|restaurant|service|consult|rental|clinic|portfolio|hotel|salon',desc))+10*bool(price)-15*bool(re.search('full.stack|custom|admin panel|wordpress|wix|shopify',s))
    return dict(name=name,title=title,date=date,url=url,price=price,tag=tag,score=score)
def scan(pair):
    name,fn=pair
    try:
        return name,[r for x in fn() if (r:=classify(name,*x))]
    except Exception as ex:
        print(name,type(ex).__name__)
        return name,None
if __name__=='__main__':
    path=Path('data.json')
    old=json.loads(path.read_text()) if path.exists() else {'items':[]}
    with ThreadPoolExecutor(2) as pool:
        feeds=dict(pool.map(scan,[('Freelancer',freelancer),('PeoplePerHour',people)]))
    if all(x is None for x in feeds.values()):raise SystemExit('Sources unavailable')
    rows={x['url']:x for x in old['items'] if now-x['date']<7*86400 and feeds.get(x['name']) is None}
    for group in feeds.values():
        for x in group or []:rows[x['url']]=x
    data=dict(time=now,feeds={n:len(g) if g is not None else None for n,g in feeds.items()},items=sorted(rows.values(),key=lambda x:(x['score'],x['date']),reverse=True))
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2))
    print(data['feeds'],[x['title'] for x in data['items']])
    token=os.getenv('TG_TOKEN')
    chat=os.getenv('TG_CHAT')
    if token and chat:
        prior={x['url'] for x in old['items']}
        new=[x for x in data['items'] if x['url'] not in prior and x['score']>=80]
        if new:
            msg='WebVision Radar · '+str(len(new))+' нови обяви\n'+'\n'.join(x['title']+' '+x['url'] for x in new[:6])
            try:http.urlopen('https://api.telegram.org/bot'+token+'/sendMessage',urlencode(dict(chat_id=chat,text=msg[:4000])).encode(),timeout=12).close()
            except Exception:print('Telegram delivery failed')
