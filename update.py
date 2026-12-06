import feedparser
from pathlib import Path
from html import escape
from urllib.parse import urlsplit, urljoin
from urllib.request import Request, urlopen
from html.parser import HTMLParser
from datetime import datetime, timezone, timedelta

FEEDS = {
 'natgeo': ('NATIONAL GEOGRAPHIC', 'https://natgeo.nikkeibp.co.jp/nng/rss/index.rdf'),
 'gizmodo': ('GIZMODO', 'https://www.gizmodo.jp/feed/index.xml'),
 'gigazine': ('GIGAZINE', 'https://gigazine.net/news/rss_2.0/'),
 'nazology': ('NAZOLOGY', 'https://nazology.kusuguru.co.jp/feed'),
 'bbc': ('BBC NEWS JAPAN', 'https://feeds.bbci.co.uk/japanese/rss.xml'),
 'gamebusiness': ('GAMEBUSINESS.JP', 'https://www.gamebusiness.jp/rss/index.rdf'),
}
# Add a media key only after confirming permission for public image display.
IMAGE_ALLOWED = {"natgeo", "gizmodo", "gigazine", "nazology", "bbc", "gamebusiness"}
EXTRA_IMAGE_SOURCES = {"natgeo", "gigazine", "gamebusiness"}
CSS = '''*{box-sizing:border-box}body{margin:0;padding:2px;background:#191919;color:#C5C8CC;font:14px/1.5 system-ui,sans-serif}h1{font-size:14px;line-height:20px;font-weight:600;letter-spacing:.5px;color:#A6ADB4;margin:0;padding:8px 10px;background:#252525;border-radius:8px 8px 0 0}a{color:inherit;text-decoration:none}.card{display:flex;flex-direction:column;background:#252525;border-radius:0 0 8px 8px;overflow:hidden}.card:hover{background:#303030}.copy{padding:10px;min-width:0}.headline{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere;font-weight:600;line-height:20px;height:60px;color:#C5C8CC}small{display:block;margin-top:6px;color:#858D95;font-size:11px;line-height:16px;min-height:16px}img,.image-slot{display:block;width:100%;aspect-ratio:16/9;object-fit:cover}.image-slot{background:#303030;overflow:hidden}.image-slot img{height:100%}'''
def safe_url(url):
    return url if isinstance(url,str) and urlsplit(url).scheme in ('http','https') and urlsplit(url).netloc else ''
class ImageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []
        self.og = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'img':
            self.images.append(a.get('data-src') or a.get('src') or '')
        if tag == 'meta' and (a.get('property') or a.get('name') or '').lower() in ('og:image', 'og:image:secure_url', 'twitter:image'):
            self.og.append(a.get('content') or '')

def first_image(values, base):
    for value in values:
        if value and isinstance(value, str):
            src = safe_url(urljoin(base, value.strip()))
            if src:
                return src
    return ''

def get_image(item, link, key):
    for media in item.get('media_thumbnail', []) + item.get('media_content', []) + item.get('enclosures', []):
        if (media.get('type', '').startswith('image/') or media.get('medium') == 'image' or media in item.get('media_thumbnail', [])):
            src = first_image([media.get('url') or media.get('href')], link)
            if src:
                return src
    if key not in EXTRA_IMAGE_SOURCES:
        return ''
    parser = ImageParser()
    for html in [item.get('summary', '')] + [c.get('value', '') for c in item.get('content', [])]:
        parser.feed(html or '')
    src = first_image(parser.images, link)
    if src:
        return src
    try:
        req = Request(link, headers={'User-Agent': 'NotionRSSWidget/1.0', 'Accept': 'text/html'})
        with urlopen(req, timeout=10) as response:
            html = response.read(1500000).decode(response.headers.get_content_charset() or 'utf-8', errors='replace')
            base = response.geturl()
        parser = ImageParser()
        parser.feed(html)
        return first_image(parser.og, base)
    except Exception as exc:
        print(key, 'OGP unavailable:', type(exc).__name__)
        return ''

def page(title,body):
    return f'<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="1800"><title>{escape(title)}</title><style>{CSS}</style><body><h1>{escape(title)}</h1>{body}</body></html>'
root=Path('public'); root.mkdir(exist_ok=True)
(root/'index.html').write_text(page('NEWS FEED', ''.join(f'<p><a href="{k}/">{escape(n)}</a></p>' for k,(n,u) in FEEDS.items())),encoding='utf-8')
for key,(name,url) in FEEDS.items():
    cards=[]
    try:
        feed=feedparser.parse(url,agent='NotionRSSWidget/1.0')
        for item in sorted(feed.entries, key=lambda item: item.get("published_parsed") or item.get("updated_parsed") or (0,)*9, reverse=True):
            link=safe_url(item.get('link',''))
            if not link: continue
            title=escape(item.get('title','Untitled'))
            date=item.get('published_parsed') or item.get('updated_parsed')
            stamp=datetime(*date[:6],tzinfo=timezone.utc).astimezone(timezone(timedelta(hours=9))).strftime('%Y/%m/%d') if date else ''
            img=''
            if key in IMAGE_ALLOWED:
                try:
                    src = get_image(item, link, key)
                    if src:
                        img = f'<img src="{escape(src,quote=True)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()">'
                    print(key, 'image:', bool(src))
                except Exception as exc:
                    print(key, 'image unavailable:', type(exc).__name__)
            cards.append(f'<a class="card" href="{escape(link,quote=True)}" target="_blank" rel="noopener noreferrer"><div class="image-slot">{img}</div><div class="copy"><div class="headline">{title}</div><small>{stamp}</small></div></a>')
            break
    except Exception as exc:
        print(key, type(exc).__name__, str(exc))
    print(key, len(cards), 'articles')
    dest=root/key; dest.mkdir(exist_ok=True)
    (dest/'index.html').write_text(page(name,''.join(cards) or '<p>記事を取得できませんでした。RSSの設定を確認してください。</p>'),encoding='utf-8')
