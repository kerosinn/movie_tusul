from pathlib import Path
p=Path('.ppt-build/build-v3.mjs');s=p.read_text(encoding='utf-8');pos=s.index("await fs.mkdir")
s=s[:pos]+"for(let i=1;i<12;i++){for(const sh of p.slides.items[i].shapes.items){let q=sh.position;if(sh.geometry!=='custom'&&q.top>980&&q.left>1400){sh.text=String(i+1);}}}\n"+s[pos:];p.write_text(s,encoding='utf-8')
p=Path('.ppt-build/finalize-v3.mjs');s=p.read_text(encoding='utf-8').replace('26.1030.10813/skills/presentations','26.1104.12130/skills/presentations');p.write_text(s,encoding='utf-8')
