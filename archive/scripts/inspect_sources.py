import json, re, pathlib, urllib.request, urllib.error, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / 'data' / 'raw'
RAW.mkdir(parents=True, exist_ok=True)

def fetch(url, name):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'MongolianMovieResearch/0.1 (academic metadata feasibility check)'})
        with urllib.request.urlopen(req, timeout=25) as r:
            raw = r.read()
            text = raw.decode('utf-8', errors='replace')
            (RAW / name).write_text(text, encoding='utf-8')
            print(json.dumps({'url':url,'status':r.status,'bytes':len(raw),'preview':re.sub('<[^>]+>', ' ', text)[:1200]},ensure_ascii=False))
            return text
    except Exception as e:
        print(json.dumps({'url':url,'error':str(e)},ensure_ascii=False))
        return ''

if __name__ == '__main__':
    for base, prefix in [('https://www.kinosan.mn','kinosan'),('https://www.looktv.mn','looktv'),('https://univision.mn','univision')]:
        for path, suffix in [('/robots.txt','robots.txt'),('/','home.html')]:
            s = fetch(base+path,prefix+'_'+suffix)
            if suffix.endswith('html'):
                print('LINKS',prefix,json.dumps(sorted(set(re.findall(r'href="([^"]+)"', s))),ensure_ascii=False)[:14000])
        time.sleep(1)
    fetch('https://www.kinosan.mn/terms','kinosan_terms.html')
