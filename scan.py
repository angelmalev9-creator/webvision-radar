import os,json,re,time,urllib.request as http,xml.etree.ElementTree as ET
from pathlib import Path
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse,urlencode
now=int(time.time())
def get(url):
    with http.urlopen(http.Request(url,headers={'User-Agent':'WebVisionRadar/1.0'}),timeout=45) as r:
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
from urllib.parse import quote
from datetime import date,datetime,timezone
def social(city,box):
    q=f'[out:json][timeout:20];nwr["name"]["contact:instagram"][!"website"][!"contact:website"]({box});out center 70;'
    raw=json.loads(get('https://overpass.private.coffee/api/interpreter?data='+quote(q)))
    if raw.get('remark'):raise ValueError()
    cats={'cafe':'Кафене','restaurant':'Ресторант','fast_food':'Бързо хранене','bar':'Бар','pub':'Пъб','beauty':'Козметично студио','hairdresser':'Фризьорски салон','bakery':'Пекарна','car_repair':'Автосервиз','fitness_centre':'Фитнес','florist':'Цветарски магазин','ice_cream':'Сладолед','clothes':'Бутик','massage':'Масажи','tattoo':'Татуировки','furniture':'Мебели','pastry':'Сладкарница'}
    for item in raw['elements']:
        t=item['tags']
        handle=re.sub(r'^(https?://)?(www\.)?instagram\.com/','',t['contact:instagram'].strip(),flags=re.I).strip('/@')
        if not re.fullmatch(r'[a-zA-Z0-9._]{1,30}',handle) or any(t.get(k) for k in ['url','brand:website','operator:website','brand:wikidata','contact:url','disused']):continue
        cat=next((cats[t[k]] for k in ['amenity','shop','leisure','craft'] if t.get(k) in cats),None)
        if not cat:continue
        yield dict(title=t['name'],city=city,tag=cat,url='https://www.instagram.com/'+handle+'/',source=f"https://www.openstreetmap.org/{item['type']}/{item['id']}",kind='ig',date=now)
def permits():
    query={'$order':'date_issued DESC','$limit':250,'$where':"application_type='ISSUE' and license_status='AAI' and city='CHICAGO' and date_issued <= '"+datetime.now(timezone.utc).date().isoformat()+"'"}
    base='https://data.cityofchicago.org/resource/r5kz-chrr.json?'
    for a in json.loads(get(base+urlencode(query))):
        title=a['doing_business_as_name'].strip()
        tags={'hair|nail|beauty|skincare':'Салон за красота','food prepared|restaurant':'Заведение','repair of appliances':'Ремонт на уреди','auto repair|motor vehicle repair':'Автосервиз','fitness':'Фитнес','cleaning':'Почистване','pet grooming':'Грижа за животни'}
        tag=next((v for k,v in tags.items() if re.search(k,a.get('business_activity',''),re.I)),None)
        ts=int(datetime.fromisoformat(a['date_issued']).replace(tzinfo=timezone.utc).timestamp())
        if not tag or now-ts>30*86400 or '@' in title:continue
        yield dict(title=title.title(),tag=tag,city='Чикаго, САЩ',kind='permit',date=ts,source=base+urlencode({'license_id':a['license_id']}),url='https://www.google.com/maps/search/?api=1&query='+quote(title+' Chicago '+a.get('zip_code','')))
def requests_feed(reddit=False):
    if reddit:
        q='"looking for a web designer" OR "need a website built" OR "looking for a website designer" OR "need a web designer"'
        root=ET.fromstring(get('https://www.reddit.com/search.rss?sort=new&q='+quote(q)))
        if not root.findall('{*}entry'):raise ValueError()
    else:root=ET.fromstring(get('https://jobs.wordpress.net/feed/'))
    for i in root.findall('{*}entry' if reddit else './/item'):
        title=i.findtext('{*}title','').strip()
        url=i.find('{*}link').get('href') if reddit else i.findtext('link')
        if not re.match(r'https://(www\.reddit\.com|jobs\.wordpress\.net)/',url):continue
        ts=int(datetime.fromisoformat(i.findtext('{*}updated').replace('Z','+00:00')).timestamp() if reddit else parsedate_to_datetime(i.findtext('pubDate')).timestamp())
        if not 0<=now-ts<21*86400 or re.search(r'for hire|senior|part.time|full.time|agency hiring|security|translation|seo specialist|i offer|@|\d{7}',title,re.I):continue
        if not re.search(r'web ?site|web design|landing page|web developer',title,re.I):continue
        if reddit and not re.search(r'looking for|need|hiring|seeking|recommend',title,re.I):continue
        yield dict(title=title[:150],city='Reddit' if reddit else 'WordPress Jobs',tag='Уеб дизайн' if 'design' in title.lower() else 'Изработка на сайт',date=ts,url=url,source=url,kind='request')
def discover(old):
    jobs={'Маями':(lambda:social('Маями, САЩ','25.65,-80.4,25.9,-80.1'),86400),'Лондон':(lambda:social('Лондон, Великобритания','51.43,-0.23,51.57,0.02'),86400),'Чикаго':(permits,21600),'WordPress Jobs':(requests_feed,1800),'Reddit':(lambda:requests_feed(True),1800)}
    def one(name):
        fn,ttl=jobs[name]
        cache=old.get('sources',{}).get(name,{'at':0,'items':[]})
        if 0<=now-cache['at']<ttl:return name,cache
        try:
            rows={x['title'].casefold():x for x in fn()}
            return name,dict(at=now,items=list(rows.values()))
        except Exception as e:
            print(name,type(e).__name__)
            if now-cache['at']>7*86400:cache['items']=[]
            return name,dict(cache,failed=True)
    with ThreadPoolExecutor(4) as pool:return dict(pool.map(one,jobs))

if __name__=='__main__':
    path=Path('data.json')
    old=json.loads(path.read_text()) if path.exists() else {'items':[]}
    with ThreadPoolExecutor(2) as pool:
        feeds=dict(pool.map(scan,[('Freelancer',freelancer),('PeoplePerHour',people)]))
    sources=discover(old)
    rows={x['url']:x for x in old['items'] if now-x['date']<7*86400 and feeds.get(x['name']) is None}
    for group in feeds.values():
        for x in group or []:rows[x['url']]=x
    data=dict(time=now,sources=sources,feeds={n:len(g) if g is not None else None for n,g in feeds.items()},items=sorted(rows.values(),key=lambda x:(x['score'],x['date']),reverse=True))
    print({k:len(v['items']) for k,v in sources.items()})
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
