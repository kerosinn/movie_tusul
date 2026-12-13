import fs from 'node:fs/promises';
import {FileBlob,PresentationFile} from 'file:///C:/Users/dell/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const p=await PresentationFile.importPptx(await FileBlob.load('D:/downloads/Tusul/.ppt-build/scaffold.pptx'));
const C={ink:'#201B6D',blue:'#1A56DB',cyan:'#0EA5E9',muted:'#475569',light:'#EFF6FF',green:'#087F8C',gray:'#94A3B8'};
function tx(s,t,x,y,w,h,size=36,bold=false,color=C.muted,align='left'){const a=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});a.text=t;a.text.style={fontFamily:'Arial',fontSize:size,bold,color,alignment:align,verticalAlignment:'middle'};a.text.insets=0;return a;}
function node(s,title,sub,x,y,w=370,h=190,fill=C.light){const a=s.shapes.add({geometry:'roundRect',position:{left:x,top:y,width:w,height:h},fill,line:{fill:'#C8D8F4',width:2},borderRadius:12});tx(s,title,x+24,y+23,w-48,55,36,true,C.ink,'center');if(sub)tx(s,sub,x+24,y+86,w-48,h-100,30,false,C.muted,'center');return a;}
function link(s,a,b,from='right',to='left'){return s.shapes.connect(a,b,{kind:'elbow',fromSide:from,toSide:to,line:{fill:C.blue,width:4},tail:{type:'triangle',width:'med',length:'med'}});}
function metric(s,n,label,x,y,w=480,color=C.blue){tx(s,n,x,y,w,115,94,true,color);tx(s,label,x,y+124,w,75,32,false,C.muted);}
function note(s,t){tx(s,t,220,893,1550,62,26,false,'#64748B');}
function table(s,values,x,y,w,h,widths){let a=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width:w,height:h,values,columnWidths:widths});for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){let ce=a.getCell(r,c);ce.fill=r===0?C.ink:r%2?C.light:'#FFFFFF';ce.text.style={fontFamily:'Arial',fontSize:r===0?30:29,color:r===0?'#FFFFFF':C.muted,bold:r===0};}return a;}
const titles=['','Төслийн зорилго','Бэлтгэсэн dataset','Системийн ерөнхий бүтэц','Агуулгад суурилсан арга','Хамтын шүүлтүүрийн арга','Хосолмол загварын бүтэц','Хэрэглэгч системийг ашиглах нь','Үр дүнг хэрхэн үнэлэх вэ?','Хийсэн ажил ба дараагийн алхам'];
for(let i=1;i<10;i++){let s=p.slides.items[i];for(const sh of s.shapes.items){let q=sh.position;if(sh.geometry!=='custom'&&q.top>20&&q.top<100&&q.left>150&&String(sh.text).trim()){sh.text=titles[i];sh.text.style={fontFamily:'Arial',fontSize:64,bold:true,color:C.ink};}}s.speakerNotes.text='Арга зүй болон хэрэглэгчийн урсгал нь төлөвлөсөн шийдэл. Сургасан загварын хэмжилтийн үр дүн одоогоор байхгүй.';}
const cover=p.slides.items[0];for(const sh of cover.shapes.items){if(sh.geometry!=='custom'&&sh.position.top>290&&sh.position.top<310){sh.text='ХИЙМЭЛ ОЮУНД СУУРИЛСАН\nХОСОЛМОЛ КИНО САНАЛ БОЛГОХ СИСТЕМ';sh.text.style={fontFamily:'Arial',fontSize:58,bold:true,color:C.ink,alignment:'center'};}if(sh.geometry!=='custom'&&sh.position.top>640&&sh.position.top<650){sh.text='Төслийн ажлын явц ба төлөвлөсөн шийдэл\n\nИлтгэгч: ____________________\nУдирдагч: ____________________';sh.text.style={fontFamily:'Arial',fontSize:38,color:C.muted,alignment:'center'};}}
// 2: central research goal and a compact, editable process diagram.
{
const s=p.slides.items[1];tx(s,'Хэрэглэгчийн сонирхолд нийцсэн кино санал болгох',220,225,1550,150,62,true,C.ink);
const a=node(s,'Сонирхол','Дуртай кино, жанр',220,485,420,200);const b=node(s,'Хосолмол загвар','Агуулга + үнэлгээ',790,485,420,200);const c=node(s,'Хувийн санал','Эрэмбэлсэн 10 кино',1360,485,420,200);link(s,a,b);link(s,b,c);
tx(s,'Монгол болон гадаад киноны нэгтгэсэн сан дээр туршина',220,770,1510,75,38,false,C.muted);note(s,'Зорилго: дан болон хосолмол аргын зөвлөмжийн чанарыг харьцуулах');}
// 3: concise source and data inventory.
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
const c=node(s,'Хосолмол загвар','Агуулгын загвар +\nхамтын шүүлтүүр',850,465,480,230);
const d=node(s,'Саналын жагсаалт','Хэрэглэгчид тохирсон\nTop 10 кино',1480,465,300,230);
link(s,a,c);link(s,b,c);link(s,c,d);
note(s,'Киноны санг бэлтгэсэн. Загвар, интерфейс болон туршилт нь дараагийн ажил.');}
// 5: planned NLP retrieval pipeline.
{
const s=p.slides.items[4];tx(s,'Киноны тайлбарын утгаар төстэй бүтээл олно',220,230,1540,85,49,true,C.ink);
const a=node(s,'Киноны мэдээлэл','Тайлбар + жанр',220,445,350,200);const b=node(s,'Embedding','Олон хэлний вектор',625,445,350,200);const c=node(s,'Төстэй байдал','Cosine similarity',1030,445,350,200);const d=node(s,'Ойролцоо кино','Агуулгын оноо',1435,445,350,200);link(s,a,b);link(s,b,c);link(s,c,d);
tx(s,'Сонгосон киноны векторыг бусад киноны вектортой харьцуулна',220,760,1540,90,38);note(s,'Дараагийн ажил: TF–IDF суурь аргыг олон хэлний embedding загвартай харьцуулах');}
// 6: collaborative filtering architecture.
{
const s=p.slides.items[5];tx(s,'Ижил сонирхлын хэв маягийг үнэлгээнээс сурна',220,230,1540,85,49,true,C.ink);
const a=node(s,'Үнэлгээний матриц','Хэрэглэгч × кино',220,425,450,230);const b=node(s,'Матрицын задлал','Хэрэглэгч, киноны\nдалд төлөөлөл',790,425,450,230);const c=node(s,'Таамагласан оноо','Үзээгүй киноны\nхүлээгдэж буй үнэлгээ',1360,425,420,230);link(s,a,b);link(s,b,c);
metric(s,'609','Reference хэрэглэгч',220,715,430,C.green);metric(s,'1,472','Үнэлгээтэй холбогдсон кино',790,715,690,C.green);note(s,'MovieLens-ээр эхэлж туршина. Монгол кинонд өөрийн хэрэглэгчийн үнэлгээ цуглуулах шаардлагатай.');s.speakerNotes.text='609 user_id, 1472 movie_id: ratings_movielens_matched.csv. Матрицын задлал нь хэрэгжүүлэхээр төлөвлөсөн арга, сургаж дууссан гэсэн үг биш.';}
// 7: weighted hybrid fusion diagram.
{
const s=p.slides.items[6];const a=node(s,'Агуулгын загвар','Киноны тайлбар, жанр',220,275,480,200);const b=node(s,'Хамтын шүүлтүүр','Хэрэглэгчдийн үнэлгээ',220,640,480,200);const c=node(s,'Оноо нэгтгэх','Нормчлол + жинлэлт',900,455,420,210);const d=node(s,'Top 10 санал','Киноны эрэмбэ',1480,455,300,210);link(s,a,c);link(s,b,c);link(s,c,d);
tx(s,'S = α × Sагуулга + (1 − α) × Sхамтын',815,270,990,85,42,true,C.blue);note(s,'Үнэлгээний түүхгүй бол агуулгаар эхэлнэ. α жинг validation өгөгдлөөр сонгоно.');}
// 8: user journey, not a claim of an implemented app.
{
const s=p.slides.items[7];tx(s,'Хэрэглэгчийн хийх дөрвөн үйлдэл',220,225,1540,80,49,true,C.ink);
const a=node(s,'01  Сонгох','Дуртай кино эсвэл жанр',220,430,350,230);const b=node(s,'02  Үнэлэх','Үзсэн кинондоо оноо өгөх',625,430,350,230);const c=node(s,'03  Санал авах','Өөрт тохирсон кино харах',1030,430,350,230);const d=node(s,'04  Шинэчлэх','Үнэлгээгээр саналыг\nдахин тооцох',1435,430,350,230);link(s,a,b);link(s,b,c);link(s,c,d);
tx(s,'Гаралт: киноны нэр, постер, жанр, санал болгосон шалтгаан',220,770,1550,90,38);note(s,'Төлөвлөсөн интерфейсийн урсгал. Аппын хэрэгжүүлэлт дараагийн үе шатанд хийгдэнэ.');}
// 9: meaningful evaluation design without invented measurements.
{
const s=p.slides.items[8];table(s,[['Харьцуулах хувилбар','Оролт','Юуг шалгах вэ?'],['Түгээмэл киноны суурь','Нийт үнэлгээ','Энгийн baseline'],['Агуулгын загвар','Тайлбар, жанр','Утгын төстэй байдал'],['Хамтын шүүлтүүр','Хэрэглэгч–киноны үнэлгээ','Хувийн сонирхол'],['Хосолмол загвар','Агуулга + үнэлгээ','Хослолын нэмэлт үр дүн']],220,270,1560,410,[570,500,490]);
tx(s,'Precision@10',220,745,480,65,42,true,C.blue);tx(s,'Зөв саналын хувь',220,815,480,50,31);tx(s,'Recall@10',790,745,480,65,42,true,C.blue);tx(s,'Хамааралтай киноны хамралт',790,815,480,50,31);tx(s,'NDCG@10',1360,745,480,65,42,true,C.blue);tx(s,'Эрэмбийн чанар',1360,815,480,50,31);note(s,'Ижил train / validation / test хуваалт ашиглана. Үр дүнгийн тоо туршилтын дараа гарна.');}
// 10: completed data work and concrete next milestones.
{
const s=p.slides.items[9];const a=node(s,'01  Dataset','БЭЛТГЭСЭН\nКиноны сан, үнэлгээ',220,335,350,240,'#E8F5F3');const b=node(s,'02  Суурь загвар','ДАРААГИЙН АЖИЛ\nEmbedding, матрицын задлал',625,335,350,240);const c=node(s,'03  Хосолмол','ТӨЛӨВЛӨСӨН\nЖин сонгох, эрэмбэлэх',1030,335,350,240);const d=node(s,'04  Туршилт','ТӨЛӨВЛӨСӨН\nИнтерфейс, харьцуулалт',1435,335,350,240);link(s,a,b);link(s,b,c);link(s,c,d);
tx(s,'Эцсийн үр дүн',220,690,1540,70,49,true,C.ink);tx(s,'Ажиллагаатай кино санал болгох прототип\nДан ба хосолмол аргын харьцуулсан үнэлгээ',220,785,1540,110,40);s.speakerNotes.text='Dataset бэлтгэл: README.mn.md, AUDIT.mn.md болон data/processed файлуудаар нотлогдоно. Dataset бэлэн гэдэг нь бүх тайлбарын үнэн зөвийг бүрэн баталсан эсвэл AI загвар сурсан гэсэн үг биш. Бусад үе шат нь төлөвлөсөн ажил.';}
await fs.mkdir('D:/downloads/Tusul/.ppt-build/v2',{recursive:true});
for(let i=0;i<10;i++)await fs.writeFile(`D:/downloads/Tusul/.ppt-build/v2/slide-${i+1}.png`,new Uint8Array(await (await p.export({slide:p.slides.items[i],format:'png',scale:0.65})).arrayBuffer()));
await (await PresentationFile.exportPptx(p)).save('D:/downloads/Tusul/.ppt-build/v2/candidate.pptx');console.log('Rendered and exported 10 slides');


