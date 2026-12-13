from pathlib import Path
p=Path('.ppt-build/build-v2.mjs');s=p.read_text(encoding='utf-8-sig')
s=s.replace("'Өгөгдөл цэвэрлэсэн үр дүн'","'Системийн ерөнхий бүтэц'")
a=s.index('// 3:');b=s.index('// 5:')
s=s[:a]+'''// 3: concise source and data inventory.
{
const s=p.slides.items[2];
table(s,[['Эх сурвалж','Авсан мэдээлэл'],['Kinosan, LookTV','Киноны нэр, тайлбар, жанр, постер'],['IMDb, Wikidata','Киноны ID, үнэлгээ, улс, уран бүтээлч'],['Монгол кино нэгтгэлийн архив','Монгол киноны агуулга, найруулагч'],['MovieLens','Хэрэглэгч–киноны үнэлгээ']],220,260,1560,450,[670,890]);
metric(s,'4,512','Киноны нэгтгэсэн бичлэг',220,740,700);metric(s,'39,856','Холбогдсон reference үнэлгээ',1080,740,750);
s.speakerNotes.text='Эх: D:/downloads/Tusul/README.mn.md, AUDIT.mn.md, data/processed/master_movies_audited.csv (4512), ratings_movielens_matched.csv (39856). MovieLens нь Монгол хэрэглэгчдийн үнэлгээ биш. Бүх тайлбарын утгын үнэн зөвийг бүрэн баталсан гэсэн үг биш.';}
// 4: overall system architecture.
{
const s=p.slides.items[3];
const a=node(s,'Киноны сан','Тайлбар, жанр, metadata',220,285,450,200);
const b=node(s,'Хэрэглэгчийн түүх','Сонголт, үнэлгээ',220,650,450,200);
const c=node(s,'Хосолмол загвар','Агуулгын загвар +\\nхамтын шүүлтүүр',850,465,480,230);
const d=node(s,'Саналын жагсаалт','Хэрэглэгчид тохирсон\\nTop 10 кино',1480,465,300,230);
link(s,a,c);link(s,b,c);link(s,c,d);
note(s,'Киноны санг бэлтгэсэн. Загвар, интерфейс болон туршилт нь дараагийн ажил.');}
''' + s[b:]
s=s.replace("'БЭЛЭН\\n4,512 бичлэг, аудит, SQLite'","'БЭЛТГЭСЭН\\nКиноны сан, үнэлгээ'")
p.write_text(s,encoding='utf-8')
