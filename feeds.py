"""Trusted official-source metadata, without copied articles or images."""
import datetime as dt
import email.utils
import hashlib
import html
import json
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

SOURCES = {
    'Xbox': [('https://news.xbox.com/es-latam/feed/', 'es', 'rss'), ('https://news.xbox.com/en-us/feed/', 'en', 'rss')],
    'PlayStation': [('https://blog.latam.playstation.com/feed/', 'es', 'rss')],
    'Nintendo': [('https://www.nintendo.com/es-mx/whatsnew/', 'es', 'nintendo')],
    'Steam': [('https://steamcommunity.com/games/593110/rss/', 'en', 'rss')],
}


def download(url, limit=3_000_000):
    req = Request(url, headers={'User-Agent': 'CheckpointNews/1.0 (official headline and link aggregator)'})
    with urlopen(req, timeout=18) as res:
        if urlsplit(res.url).hostname != urlsplit(url).hostname:
            raise ValueError('redirección fuera de la fuente')
        data = res.read(limit + 1)
        if len(data) > limit:
            raise ValueError('respuesta demasiado grande')
        return data


def official(platform, raw):
    url = urlsplit(raw)
    if url.scheme != 'https' or not url.hostname or url.username or url.password or url.port not in (443, None):
        return ''
    checks = {
        'Xbox': ('news.xbox.com', r'/(es-latam|en-us)/\d{4}/\d\d/\d\d/[^/]+/?'),
        'PlayStation': ('blog.latam.playstation.com', r'/\d{4}/\d\d/\d\d/[^/]+/?'),
        'Nintendo': ('www.nintendo.com', r'/es-mx/whatsnew/[^/]+/?'),
        'Steam': ('steamcommunity.com', r'/games/593110/announcements/detail/\d+/?'),
    }
    host, rule = checks[platform]
    if url.hostname != host or not re.fullmatch(rule, url.path):
        return ''
    query = [(k, v) for k, v in parse_qsl(url.query) if not k.lower().startswith('utm_') and k.lower() not in ('fbclid','gclid','ref','ocid','snr')]
    return urlunsplit(('https', host, url.path.rstrip('/') + '/', urlencode(sorted(query)), ''))


def pairs(data, mode, origin):
    if mode == 'nintendo':
        block = re.search(rb'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', data, re.S)
        if not block:
            raise ValueError('estructura de Nintendo no reconocida')
        apollo = json.loads(block[1])['props']['pageProps']['initialApolloState']
        visible_paths = set(re.findall(r'href="(/es-mx/whatsnew/[^"]+)"', data.decode('utf-8')))
        for entry in apollo.values():
            if isinstance(entry, dict) and entry.get('__typename') == 'NewsArticle' and entry.get('locale') == 'es_MX':
                route = entry.get('url({"relative":true})') or ''
                if route in visible_paths:
                    yield entry.get('title'), urljoin(origin, route), entry.get('publishDate')
    else:
        doc = ET.fromstring(data)
        for item in doc.findall('./channel/item'):
            yield item.findtext('title'), item.findtext('link'), item.findtext('pubDate')


def parsed_date(value):
    try:
        when = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        when = email.utils.parsedate_to_datetime(value)
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.timezone.utc)
    return when.astimezone(dt.timezone.utc)


def headline(text):
    return ' '.join(html.unescape(re.sub(r'<[^>]*>', '', text or '')).split())


def episode_key(item):
    title = unicodedata.normalize('NFKD', item['title'].casefold())
    title = ''.join(ch for ch in title if ch.isalnum())
    return item['platform'], item['date'], title


def collect(old=(), now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    inputs = [(platform, *row) for platform, rows in SOURCES.items() for row in rows]
    def one(row):
        platform, url, lang, mode = row
        out = []
        try:
            for title, link, published in pairs(download(url), mode, url):
                try:
                    title, link, stamp = headline(title), official(platform, link or ''), parsed_date(published or '')
                except (TypeError, ValueError, AttributeError):
                    continue
                if title and len(title) <= 350 and link and stamp <= now + dt.timedelta(minutes=10):
                    out.append(dict(id=hashlib.sha256(link.encode()).hexdigest()[:16], platform=platform,
                                    title=title, url=link, date=stamp.date().isoformat(),
                                    published=stamp.isoformat(timespec='seconds'), lang=lang))
            if not out:
                raise ValueError('sin publicaciones válidas')
            return platform, url, out[:40], True
        except (OSError, ET.ParseError, ValueError, TypeError, KeyError) as exc:
            print(platform, 'sin respuesta válida', type(exc).__name__)
            return platform, url, [], False

    status = {platform: {'sources': []} for platform in SOURCES}
    records = {}
    for e in old:
        if e.get('platform') in SOURCES and e.get('id') and e.get('title') and e.get('date') and e.get('published') and official(e['platform'],e.get('url','')):
            records[e['url']] = e
    healthy = False
    with ThreadPoolExecutor(max_workers=5) as threads:
        for platform, url, items, ok in threads.map(one, inputs):
            status[platform]['sources'].append({'url':url,'ok':ok,'items':len(items)})
            records.update({item['url']:item for item in items})
            healthy |= ok
    seen, data = set(), []
    cutoff = (now-dt.timedelta(days=180)).date().isoformat()
    for item in sorted(records.values(), key=lambda item:(item['published'],item['id']), reverse=True):
        key = episode_key(item)
        if key in seen or item['date'] < cutoff:
            continue
        seen.add(key)
        data.append(item)
    for platform in status:
        status[platform]['available'] = any(x['ok'] for x in status[platform]['sources'])
        status[platform]['latest'] = next((x['date'] for x in data if x['platform']==platform), None)
        status[platform]['total'] = sum(x['platform']==platform for x in data)
    return data[:400], status, healthy
