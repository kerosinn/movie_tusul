import urllib.request,pathlib,re
p=pathlib.Path('data/raw');p.mkdir(exist_ok=True,parents=True)
for path,name in [('/robots.txt','wow_robots.txt'),('/wp-sitemap.xml','wow_sitemap.xml'),('/wp-json/wp/v2/posts?per_page=1','wow_rest.json'),('/','wow_home.html')]:
 try:
  with urllib.request.urlopen('https://wowkino.chat'+path,timeout=25) as r:s=r.read().decode('utf-8',errors='replace')
  (p/name).write_text(s,encoding='utf-8')
  print(name,len(s),s[:1200] if not name.endswith('html') else '\n'.join(sorted(set(re.findall(r'href="([^"]+)"',s)))[:7000]),flush=True)
 except Exception as e:print(name,str(e),flush=True)
