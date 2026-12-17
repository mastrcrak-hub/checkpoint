import json, html, pathlib, datetime, re, os, shutil
from feeds import SOURCES, collect, download
# Dependencies loaded only for online refresh
ROOT=pathlib.Path(__file__).parent; OUT=pathlib.Path(os.getenv('SITE_OUTPUT', ROOT/'_site')); OUT.mkdir(exist_ok=True); (OUT/'noticias').mkdir(exist_ok=True)
BASE=os.getenv('SITE_URL','https://mastrcrak-hub.github.io/checkpoint').rstrip('/')
def esc(s): return html.escape(str(s),quote=True)
def shell(title,body,depth='',desc='Noticias oficiales de Xbox, PlayStation, Nintendo y Steam en un solo lugar.',path='',robots='index,follow'):
 canonical=BASE+'/'+path
 vf=ROOT/'google-verification.txt'
 key=vf.read_text().strip() if vf.is_file() and not path else ''
 verification=f'<meta name="google-site-verification" content="{key}">' if re.fullmatch(r'[A-Za-z0-9_-]{20,100}',key) else ''
 return f'''<!doctype html><html lang="es-MX"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} | CHECKPOINT</title><meta name="description" content="{esc(desc)}"><meta name="robots" content="{robots}"><link rel="canonical" href="{esc(canonical)}"><meta property="og:title" content="{esc(title)} | CHECKPOINT"><meta property="og:url" content="{esc(canonical)}">{verification}<link rel="stylesheet" href="{depth}style.css"></head><body><header><a class="logo" href="{depth}./"><b>▣</b> CHECKPOINT<span> / GAMING NEWS</span></a><nav aria-label="Principal"><a href="{depth}./">Inicio</a><a href="{depth}./#noticias">Noticias</a><a href="{depth}acerca.html">Acerca de</a></nav></header><main>{body}</main><footer>CHECKPOINT © 2026 · Medio independiente · <a href="{depth}acerca.html">Fuentes y política editorial</a></footer></body></html>'''
def build():
 old=[]
 try:
  old=json.loads(download(BASE+'/news.json'))
  if not isinstance(old,list): old=[]
 except (OSError,ValueError): pass
 data,status,healthy=collect(old)
 if not healthy:
  print('No hay fuentes disponibles; se conserva la última publicación.')
  return False
 if not data:
  print('Sin entradas válidas; se conserva la última publicación.')
  return False
 (OUT/'news.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
 (OUT/'status.json').write_text(json.dumps({'checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(), 'platforms':status},ensure_ascii=False),encoding='utf-8')
 for asset in ('style.css','app.js'): shutil.copy2(ROOT/asset,OUT/asset)
 def tile(x): return f'<article class="tile" lang="{esc(x["lang"])}" data-platform="{esc(x["platform"])}" data-title="{esc(x["title"].lower())}"><a href="noticias/{x["id"]}.html"><div class="art {esc(x["platform"].lower())}"><span>{esc(x["platform"])}</span><b>▣</b></div><div class="copy"><small>{esc(x["platform"])} · {esc(x["date"] or "Sin fecha")}</small><h2>{esc(x["title"])}</h2><span class="more">Ver noticia →</span></div></a></article>'
 cards=''.join(map(tile,data[:120])) or '<p class="empty">Aún no hay noticias sincronizadas. La primera ejecución del recolector llenará esta sección con publicaciones reales.</p>'
 body='''<section class="hero"><div><p class="eyebrow">● TU RADAR GAMING</p><h1>El juego<br>no se detiene<span>.</span></h1><p>Noticias, anuncios y novedades desde las plataformas oficiales.</p><a class="cta" href="#noticias">Explorar noticias ↗</a></div><div class="graphic" aria-hidden="true">▣<small>PRESS START / 01</small></div></section><section id="noticias"><div class="sectionhead"><h2>Últimas noticias<span>.</span></h2><input id="search" type="search" placeholder="Buscar noticias" aria-label="Buscar noticias"></div><div class="filters" aria-label="Filtrar por plataforma">'''+''.join(f'<button data-filter="{p}" aria-pressed="{str(p=="Todas").lower()}">{p}</button>' for p in ['Todas',*SOURCES])+f'</div><div class="grid">{cards}</div><p id="empty" hidden>No se encontraron resultados.</p></section><script src="app.js"></script>'
 (OUT/'index.html').write_text(shell('Noticias de videojuegos: Xbox, PlayStation, Nintendo y Steam',body))
 for x in data:
  body=f'<article class="detail"><a href="../">← Todas las noticias</a><p class="eyebrow">{esc(x["platform"])} · {esc(x["date"])}</p><h1>{esc(x["title"])}</h1><p>Publicación detectada en el canal oficial de {esc(x["platform"])}. Consulta el anuncio completo directamente en su fuente.</p><a class="cta" href="{esc(x["url"])}" rel="noopener noreferrer">Leer publicación original ↗</a></article>'
  (OUT/'noticias'/f'{x["id"]}.html').write_text(shell(x['title'],body,'../',f'Anuncio oficial de {x["platform"]}. {x["title"]}',f'noticias/{x["id"]}.html'))
 (OUT/'acerca.html').write_text(shell('Acerca de','<article class="detail"><h1>Sobre CHECKPOINT</h1><p>Radar independiente de novedades gaming. No afiliado a las plataformas. Los titulares enlazan a sus fuentes originales; no reproducimos artículos completos ni imágenes sin autorización.</p><h2>Fuentes</h2>'+''.join(f'<p><a href="{esc(urls[0][0])}">{esc(p)}</a></p>' for p,urls in SOURCES.items())+'</article>',path='acerca.html'))
 if BASE:
  paths=['','acerca.html']+[f'noticias/{x["id"]}.html' for x in data]; (OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{esc(BASE+"/"+p)}</loc></url>' for p in paths)+'</urlset>'); (OUT/'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n')
 print(f'{len(data)} noticias; {status}')
 return True
if __name__=='__main__':
 ok=build()
 if os.getenv('GITHUB_OUTPUT'):
  with open(os.environ['GITHUB_OUTPUT'],'a') as f: f.write(f'publish={str(ok).lower()}\n')
 elif not ok: raise SystemExit(1)
