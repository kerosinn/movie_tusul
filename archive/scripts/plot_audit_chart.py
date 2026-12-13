import csv,pathlib,collections
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from collect_dataset import OUT
rows=list(csv.DictReader((OUT/'audit/description_flags.csv').open(encoding='utf-8-sig')))
labels=['Mongolian','Foreign','Unclassified'];groups=['mongolian','foreign','unknown']
bins=[('Empty',lambda n:n==0),('1–19 chars',lambda n:0<n<20),('20–79 chars',lambda n:20<=n<80),('80+ chars',lambda n:n>=80)]
fig,ax=plt.subplots(figsize=(9,3.7),layout='constrained');left=[0,0,0]
for (label,condition),color in zip(bins,['#b94747','#dd9850','#e4c66d','#438c80']):
 values=[sum(condition(int(r['char_count'])) for r in rows if r['catalog_group']==g) for g in groups]
 totals=[sum(r['catalog_group']==g for r in rows) for g in groups]
 percentages=[v/t*100 for v,t in zip(values,totals)]
 bars=ax.barh(labels,percentages,left=left,label=label,color=color)
 for b,v in zip(bars,values):
  if b.get_width()>6:ax.text(b.get_x()+b.get_width()/2,b.get_y()+b.get_height()/2,str(v),ha='center',va='center',fontsize=9)
 left=[a+b for a,b in zip(left,percentages)]
ax.set_xlim(0,100);ax.set_xlabel('Share of catalogue records (%)');ax.set_title('Description length coverage — structural check, not semantic quality')
ax.legend(loc='upper center',bbox_to_anchor=(.5,-.2),ncol=4,frameon=False)
ax.spines[['top','right']].set_visible(False)
fig.savefig(OUT/'audit/description_coverage.png',dpi=160)
print(OUT/'audit/description_coverage.png')
