import json,re
from pathlib import Path
from html import escape
from collections import defaultdict
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parent.parent
BASE='https://yuukien.github.io/'
def read(p):return (ROOT/p).read_text(encoding='utf-8')
def e(s):return escape(str(s),quote=True)
def ps(items,cls=''):return ''.join(f'<p{(" class="+chr(34)+cls+chr(34)) if cls else ""}>{e(x)}</p>\n' for x in items if x)
def body(c):return [c.get('request','')]+c.get('description',[])+c.get('maintenance',[])

def photos(items,home=False,shared=False):
 out=[]
 for p in items:
  label=e(p['label']+('（お庭全体）' if shared else ''))
  img=f'<img src="{e(p["src"])}" alt="{e(p["alt"])}" loading="lazy">'
  out.append(f'<div class="photo"><span>{label}</span>{img}</div>' if home else f'<figure><figcaption>{label}</figcaption>{img}</figure>')
 return '<div class="photos">'+''.join(out)+'</div>'

def links(c,home=False):
 return ''.join(f'<p style="text-align:center;margin:24px 0;"><a class="contact-link" href="/{e(slug)}.html">{e(name)}の施工事例を詳しく見る</a></p>' if home else f'<p><a href="{e(slug)}.html">{e(name)}の施工事例を見る →</a></p>' for name,slug in zip(c['species'],c['species_slug']))

def home(c):
 return f'<article class="case" id="{e(c.get("anchor","works-"+c["id"]))}" style="scroll-margin-top:140px;"><h3 class="case-title">{e(c["city"])}｜{e(c["title"])}</h3>'+ps([c['location'],'・'.join(c['species'])]+body(c),'case-detail')+photos(c['photos'],True)+links(c,True)+'</article>'

def regional(c):
 tag='article' if c['region']=='yokohama' else 'section'
 return f'<{tag} class="case"><h3>{e(c.get("region_title",c["title"]))}</h3>'+ps([c['location']],'location')+photos(c['photos'])+ps(c.get('region_summary',[c.get('summary','')]))+links(c)+f'</{tag}>'

def detail(c,slug):
 d=c.get('details',{}).get(slug,{})
 shared=len(c['species'])>1 and not d.get('photos')
 heading=d.get('heading',c['city']+'｜'+c['title'])
 anchor=d.get('anchor','case-'+c['id'])
 back_url='/'+c['region']+'.html'
 back_text=c['city']+'のその他の施工事例を見る'

 if c['region']=='travel':
  back_text='出張施工事例を見る'

 if slug=='travel':
  back_url='/#works'
  back_text='その他の施工事例を見る'

 return f'<section id="{e(anchor)}"><h2>{e(heading)}</h2>'+ps([c['location']])+photos(d.get('photos',c['photos']),shared=shared)+'<h3>施工内容</h3>'+ps(d.get('paragraphs',body(c)))+f'<p><a class="back" href="{e(back_url)}">{e(back_text)} →</a></p></section>'

def species_info(slug):
 path=ROOT/'data/species.json'
 if not path.exists():return ''
 data=json.loads(path.read_text(encoding='utf-8'))
 return ''.join(
  f'<section><h2>{e(s["heading"])}</h2>'+ps(s['paragraphs'])+'</section>'
  for s in data.get(slug,[])
 )

def species_seo(name,slug):
 if slug=='travel':
  title='出張施工事例｜庭師 優樹園'
  description='神奈川県大和市を拠点とする優樹園の出張施工事例をご紹介します。通常の対応エリアとは別の施工実績です。'
 elif slug=='sentei':
  title='大和市・座間市・綾瀬市の庭木剪定・高木剪定の施工事例｜庭師 優樹園'
  description='神奈川県大和市の植木屋・優樹園による庭木剪定、高木剪定、透かし剪定、縮小剪定などの施工事例をご紹介します。大和市・座間市・綾瀬市・横浜市瀬谷区を中心に対応しております。'
 elif slug=='shirakashi':
  title='シラカシの剪定・高木剪定の施工事例｜庭師 優樹園'
  description='シラカシの剪定施工事例を写真とともにご紹介します。木の将来の成長を見据えた剪定を行う神奈川県大和市の庭師・優樹園です。'
 elif slug in ['bassai','bakkon','kusakari']:
  title=name+'の施工事例｜大和市・庭師 優樹園'
  description=name+'の施工事例を写真とともにご紹介します。神奈川県大和市を中心に、座間市・綾瀬市などで庭のお手入れを承ります。'
 else:
  title=name+'の剪定・手入れ・施工事例｜庭師 優樹園'
  description=name+'の特徴や開花・結実時期、病害虫、剪定時期と注意点を施工事例とともにご紹介します。神奈川県大和市を中心に庭木の剪定を承ります。'
 return title,description

def render(t,**values):
 values.setdefault('SPECIES_INFO','')
 t=re.sub(r'\{\{([A-Z_]+)\}\}',lambda m:values[m[1]],t)
 if 'TITLE' in values and 'DESCRIPTION' in values:
  def update_head(m):
   head=m[0]
   head=re.sub(r'<title\b[^>]*>.*?</title>',lambda _: '<title>'+values['TITLE']+'</title>',head,flags=re.I|re.S)
   def update_meta(tag):
    s=tag[0]
    for key,value in [('description',values['DESCRIPTION']),('og:title',values['TITLE']),('og:description',values['DESCRIPTION'])]:
     if re.search(r'\b(?:name|property)\s*=\s*["\']'+re.escape(key)+r'["\']',s,re.I):
      return re.sub(r'(\bcontent\s*=\s*)(["\'])(.*?)\2',lambda a:a[1]+a[2]+value+a[2],s,flags=re.I|re.S)
    return s
   return re.sub(r'<meta\b[^>]*>',update_meta,head,flags=re.I)
  t=re.sub(r'<head\b[^>]*>.*?</head>',update_head,t,flags=re.I|re.S)
 return t

cases=sorted(json.loads(read('data/cases.json')),key=lambda c:(not bool(c['species']),c.get('order',999999)))
ids=set()
anchors=set()
groups=defaultdict(list)
regions=defaultdict(list)
names={}
menu={}
updates={}

for c in cases:
 assert c['id'] not in ids
 ids.add(c['id'])
 anchor=c.get('anchor','works-'+c['id'])
 assert anchor not in anchors
 anchors.add(anchor)
 assert len(c['species'])==len(c['species_slug'])
 assert c['region'] in ['yamato','zama','ayase','yokohama','travel']
 regions[c['region']].append(c)

 for p in c['photos']+[p for d in c.get('details',{}).values() for p in d.get('photos',[])]:
  assert (ROOT/p['src']).is_file(),p['src']

 for name,slug in zip(c['species'],c['species_slug']):
  assert re.fullmatch('[a-z0-9-]+',slug)
  assert names.get(slug,name)==name
  names[slug]=name
  groups[slug].append(c)

 for name in ([c['menu_label']] if c.get('menu_label') else c['species']):
  menu.setdefault(name,anchor)

# 剪定専用ページと3階層の目次
pruning_cases=[c for c in cases if '剪定' in c['title']]
pruning_menu={}

for c in pruning_cases:
 anchor=c.get('anchor','works-'+c['id'])
 for name,slug in zip(c['species'],c['species_slug']):
  if slug not in ['sentei','kusakari','bassai','bakkon']:
   label=c.get('menu_label',name) if len(c['species'])==1 else name
   pruning_menu.setdefault(slug,(label,anchor))

menu_parts=[]

if pruning_cases:
 groups['sentei']=pruning_cases
 names['sentei']='庭木剪定'
 tree_links='\n'.join(f'<a href="#{e(anchor)}">{e(name)}</a>' for name,anchor in pruning_menu.values())
 menu_parts.append(
  '<details class="pruning-submenu">'
  '<summary style="display:flex;justify-content:space-between;width:100%;height:auto;min-height:44px;padding:9px 12px;font-size:16px;cursor:pointer;list-style:none;"><span>剪定</span><span aria-hidden="true">⌄</span></summary>'
  '<div class="species-links"><a href="/sentei.html">剪定の施工事例一覧</a>'
  +tree_links+'</div></details>'
 )

for name,slug in [('草刈','kusakari'),('伐採','bassai'),('抜根','bakkon')]:
 if slug in groups:
  menu_parts.append(f'<a href="/{slug}.html">{e(name)}</a>')

# 出張施工は通常の地域別ページとは分ける
if regions.get('travel'):
 groups['travel']=regions.pop('travel')
 names['travel']='出張'
 menu_parts.append('<a href="/travel.html">出張施工事例</a>')

updates['index.html']=render(
 read('templates/pages/index.html'),
 MENU='\n'.join(menu_parts),
 CASES='\n'.join(map(home,cases))
)

for region,cs in regions.items():
 updates[region+'.html']=render(
  read('templates/pages/'+region+'.html'),
  CASES='\n'.join(map(regional,sorted(cs,key=lambda c:c.get('region_order',1000+c.get('order',0)))))
 )

for slug,cs in groups.items():
 f=slug+'.html'
 path='templates/pages/'+f
 content='\n'.join(detail(c,slug) for c in cs)

 if slug=='sentei':
  content='<p>神奈川県大和市を拠点とする庭師・優樹園の庭木剪定、高木剪定、透かし剪定、縮小剪定などの施工事例をご紹介します。</p>'+content

 if slug=='travel':
  content='<p>通常の対応エリアとは別に、これまでの出張施工の実績をご紹介します。</p>'+content

 name=names[slug]
 title,description=species_seo(name,slug)
 template=path if (ROOT/path).exists() else 'templates/species.html'

 updates[f]=render(
  read(template),
  TITLE=e(title),
  DESCRIPTION=e(description),
  CANONICAL=e(BASE+f),
  OG_IMAGE=e(BASE+cs[0]['photos'][-1]['src']),
  SPECIES=e(name),
  HEADING=e('出張施工事例' if slug=='travel' else name+'の施工事例'),
  CASES=content,
  SPECIES_INFO=species_info(slug)
 )

 if slug=='travel':
  updates[f]=updates[f].replace('出張の施工事例','出張施工事例').replace('出張・庭木のお手入れのご相談','庭木のお手入れのご相談')

# Google Analytics
GA_TAG = """<script async src="https://www.googletagmanager.com/gtag/js?id=G-QXXBK0WNQK"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-QXXBK0WNQK');
document.addEventListener('click', function(event) {
  const link = event.target.closest('a[href]');
  if (!link) return;

  const href = link.getAttribute('href');

  if (href.startsWith('tel:')) {
    gtag('event', 'phone_click');
  }

  if (href.includes('lin.ee/') || href.includes('line.me/')) {
    gtag('event', 'line_click');
  }
});
</script>
"""

for f in updates:
 if f.endswith('.html') and 'G-QXXBK0WNQK' not in updates[f]:
  updates[f]=re.sub(r'(<head\b[^>]*>)',lambda m:m[0]+'\n'+GA_TAG,updates[f],count=1,flags=re.I)

# XMLサイトマップ
ns='http://www.sitemaps.org/schemas/sitemap/0.9'
ET.register_namespace('',ns)
root=ET.Element('{'+ns+'}urlset')

for f in sorted(updates):
 ET.SubElement(ET.SubElement(root,'{'+ns+'}url'),'{'+ns+'}loc').text=BASE+('' if f=='index.html' else f)

ET.indent(root)
updates['sitemap.xml']='<?xml version="1.0" encoding="UTF-8"?>\n'+ET.tostring(root,encoding='unicode')+'\n'

# TXTサイトマップ
updates['sitemap.txt']='\n'.join(BASE+('' if f=='index.html' else f) for f in sorted(updates) if f.endswith('.html'))+'\n'

for f,s in updates.items():
 (ROOT/f).write_text(s,encoding='utf-8')

print(f'{len(cases)} cases, {len(groups)} species, {len(regions)} regions generated')
