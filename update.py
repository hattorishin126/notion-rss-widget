import feedparser
from pathlib import Path
from html import escape
from urllib.parse import urlsplit
from datetime import datetime, timezone, timedelta

FEEDS = {
 'natgeo': ('NATIONAL GEOGRAPHIC', 'https://natgeo.nikkeibp.co.jp/nng/rss/index.rdf'),
 'gizmodo': ('GIZMODO', 'https://www.gizmodo.jp/feed/index.xml'),
 'gigazine': ('GIGAZINE', 'https://gigazine.net/news/rss_2.0/'),
 'nazology': ('NAZOLOGY', 'https://nazology.kusuguru.co.jp/feed'),
 'bbc': ('BBC NEWS JAPAN', 'https://feeds.bbci.co.uk/japanese/rss.xml'),
}
# Add a media key only after confirming permission for public image display.
IMAGE_ALLOWED = {"natgeo", "gizmodo", "gigazine", "nazology", "bbc"}
CSS = '''*{box-sizing:border-box}body{margin:0;padding:4px;background:#191919;color:#eaeaea;font:14px/1.5 system-ui,sans-serif}h1{font-size:13px;letter-spacing:.7px;margin:0;padding:10px 12px;background:#252525;border-radius:8px 8px 0 0}a{color:inherit;text-decoration:none}.card{display:flex;flex-direction:column;background:#252525;border-radius:0 0 8px 8px;overflow:hidden}.card:hover{background:#303030}.copy{padding:12px;min-width:0}.headline{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere;font-weight:600}small{display:block;margin-top:6px;color:#91a3b0;font-size:11px}img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover} '''
def safe_url(url):
    return url if isinstance(url,str) and urlsplit(url).scheme in ('http','https') and urlsplit(url).netloc else ''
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
                for media in item.get('media_thumbnail',[])+item.get('media_content',[])+item.get('enclosures',[]):
                    src=safe_url(media.get('url') or media.get('href') or '')
                    if src and (media.get('type','').startswith('image/') or media.get('medium')=='image' or media in item.get('media_thumbnail',[])):
                        img=f'<img src="{escape(src,quote=True)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()">'; break
            cards.append(f'<a class="card" href="{escape(link,quote=True)}" target="_blank" rel="noopener noreferrer">{img}<div class="copy"><div class="headline">{title}</div><small>{stamp}</small></div></a>')
            break
    except Exception as exc:
        print(key, type(exc).__name__, str(exc))
    print(key, len(cards), 'articles')
    dest=root/key; dest.mkdir(exist_ok=True)
    (dest/'index.html').write_text(page(name,''.join(cards) or '<p>記事を取得できませんでした。RSSの設定を確認してください。</p>'),encoding='utf-8')
