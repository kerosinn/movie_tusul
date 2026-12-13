import urllib.request,pathlib,json,re,html
u='https://wowkino.chat/subbed-22/2026-m-00-1573-02.html'
p=pathlib.Path('data/raw'); p.mkdir(parents=True,exist_ok=True)
try:
 with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'MongolianMovieResearch/0.1'}),timeout=25) as r:
  s=r.read().decode('utf-8',errors='replace')
 (p/'wowkino_page.html').write_text(s,encoding='utf-8')
 s=re.sub(r'<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>',' ',s,flags=re.S|re.I)
 print(html.unescape(re.sub('<[^>]+>',' ',s))[:18000])
except Exception as e:
 print(type(e).__name__,str(e))
