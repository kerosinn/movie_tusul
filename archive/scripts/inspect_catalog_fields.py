import pathlib,re,json
p=pathlib.Path('data/raw')
s=(p/'looktv_app.js').read_text()
for term in ['MONGOL','MONGOLIA','NOMADIA','GetUnifiedList','GetVodList']:
 print(term)
 for m in list(re.finditer(term,s))[:12]: print(s[max(0,m.start()-150):m.start()+250])
d=json.loads((p/'looktv_popular.json').read_text())
for x in d['response'][:3]: print(json.dumps(x,ensure_ascii=False)[:5500])
