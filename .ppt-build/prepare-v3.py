from pathlib import Path
import zipfile,xml.etree.ElementTree as E
P='http://schemas.openxmlformats.org/presentationml/2006/main';R='http://schemas.openxmlformats.org/officeDocument/2006/relationships';PK='http://schemas.openxmlformats.org/package/2006/relationships';CT='http://schemas.openxmlformats.org/package/2006/content-types'
with zipfile.ZipFile('.ppt-build/scaffold.pptx') as z:
 d={n:z.read(n) for n in z.namelist()}
 root=E.fromstring(d['ppt/presentation.xml']);lst=root.find('{'+P+'}sldIdLst');lst.clear()
 rel=E.fromstring(d['ppt/_rels/presentation.xml.rels'])
 for el in list(rel):
  if el.get('Type','').endswith('/slide'):rel.remove(el)
 for i in range(1,13):
  E.SubElement(lst,'{'+P+'}sldId',{'id':str(255+i),'{'+R+'}id':'rIdNewSlide'+str(i)})
  E.SubElement(rel,'{'+PK+'}Relationship',{'Id':'rIdNewSlide'+str(i),'Type':R+'/slide','Target':'slides/slide'+str(i)+'.xml'})
 src=dict(d)
 for i in range(1,13):
  old=i if i<=7 else 3 if i in [8,9] else i-2
  d[f'ppt/slides/slide{i}.xml']=src[f'ppt/slides/slide{old}.xml']
  rn=f'ppt/slides/_rels/slide{old}.xml.rels'
  if rn in src:d[f'ppt/slides/_rels/slide{i}.xml.rels']=src[rn]
 d['ppt/presentation.xml']=E.tostring(root);d['ppt/_rels/presentation.xml.rels']=E.tostring(rel)
 ct=E.fromstring(d['[Content_Types].xml'])
 for i in [12]:E.SubElement(ct,'{'+CT+'}Override',{'PartName':f'/ppt/slides/slide{i}.xml','ContentType':'application/vnd.openxmlformats-officedocument.presentationml.slide+xml'})
 E.register_namespace('',CT)
 d['[Content_Types].xml']=E.tostring(ct)
 with zipfile.ZipFile('.ppt-build/scaffold-v3.pptx','w',zipfile.ZIP_DEFLATED) as out:
  for n,b in d.items():out.writestr(n,b)
s=Path('.ppt-build/build-v2.mjs').read_text(encoding='utf-8-sig').replace('scaffold.pptx','scaffold-v3.pptx').replace('/v2/','/v3/').replace("/v2'","/v3'").replace('i<10','i<12').replace('10 slides','12 slides')
s=s.replace("'Хэрэглэгч системийг ашиглах нь'","'Ашиглах загварууд','Сургалтын төлөвлөгөө','Хэрэглэгч системийг ашиглах нь'")
s=s.replace('const s=p.slides.items[9];','const s=p.slides.items[11];').replace('const s=p.slides.items[8];','const s=p.slides.items[10];').replace('const s=p.slides.items[7];','const s=p.slides.items[9];')
s=s.replace("node(s,'Embedding','Олон хэлний вектор'","node(s,'Multilingual E5','Бэлэн сургасан загвар'")
s=s.replace("'Дараагийн ажил: TF–IDF суурь аргыг олон хэлний embedding загвартай харьцуулах'","'intfloat/multilingual-e5-base-ийг эхлээд нэмэлт сургалтгүй ашиглана. Монгол текст дээр тусад нь шалгана.'")
s=s.replace("node(s,'Матрицын задлал','Хэрэглэгч, киноны\\nдалд төлөөлөл'","node(s,'SVD загвар','Үнэлгээнээс сургах\\nматрицын задлал'")
s=s.replace("node(s,'Агуулгын загвар','Киноны тайлбар, жанр'","node(s,'Multilingual E5','Киноны тайлбар, жанр'")
s=s.replace("node(s,'Хамтын шүүлтүүр','Хэрэглэгчдийн үнэлгээ'","node(s,'SVD загвар','Хэрэглэгчдийн үнэлгээ'")
pos=s.index('// 8:')
s=s[:pos]+'''// Added model selection and training protocol.
{
const s=p.slides.items[7];
table(s,[['Загвар / арга','Үүрэг','Сургалтын хэлбэр'],['Multilingual E5-base','Тайлбарын утгын вектор','Бэлэн загварыг ашиглана'],['SVD (Surprise)','Хувийн үнэлгээ таамаглах','MovieLens үнэлгээгээр сургана'],['Жинлэсэн хослол','Хоёр оноог нэгтгэх','α жинг validation дээр сонгоно']],220,265,1560,380,[530,530,500]);
tx(s,'Эхний хувилбар: E5 + SVD',220,725,1520,85,54,true,C.ink);
note(s,'E5-ийн жинг эхлээд тогтмол байлгана. Нэмэлт сургалт хийх бол тэмдэглэгээтэй хос өгөгдөл хэрэгтэй.');
s.speakerNotes.text='Санал болгож буй сонголт, сургасан загварын үр дүн биш. E5: https://huggingface.co/intfloat/multilingual-e5-base . SVD: https://surprise.readthedocs.io/en/stable/matrix_factorization.html . E5-ийн Монгол хэл дээрх чанарыг тусдаа query/relevance багцаар шалгана. SVD нь bias болон далд векторуудыг regularized squared error-оор SGD ашиглан сургана.';
}
{
const s=p.slides.items[8];
const a=node(s,'01  Хуваах','Train 80%\\nValidation 10%, test 10%',220,330,350,255);
const b=node(s,'02  Сургах','SVD-г train дээр сургах\\nE5-ээр вектор бэлтгэх',625,330,350,255);
const c=node(s,'03  Тохируулах','SVD параметр ба α-г\\nvalidation дээр сонгох',1030,330,350,255);
const d=node(s,'04  Үнэлэх','Test дээр нэг удаа\\nTop 10-ыг харьцуулах',1435,330,350,255);link(s,a,b);link(s,b,c);link(s,c,d);
tx(s,'SVD-ийн эхний туршилтын тохиргоо',220,685,1540,65,45,true,C.ink);
tx(s,'50 / 100 далд хэмжээс, 20 / 50 сургалтын давталтыг харьцуулна',220,775,1540,85,36);
note(s,'Хэрэглэгч тус бүрээр ойролцоо 80/10/10 хуваана. Test үнэлгээг сонирхлын төлөөлөлд ашиглахгүй.');
s.speakerNotes.text='Төлөвлөсөн протокол. Хэрэглэгч бүрийн үнэлгээг тогтмол seed-тэй, ойролцоо 80/10/10 харьцаагаар хуваана; train-д ажиглагдсан хэрэглэгч, киноны warm-start тестийг тусад нь үнэлнэ. Train-д байхгүй кино/хэрэглэгчийг cold-start хэсэг гэж тусад нь тайлагнана. E5 хэрэглэгчийн profile-г зөвхөн train дахь дуртай киноноос тооцно. SVD n_factors {50,100}, n_epochs {20,50}; learning rate ба regularization-г validation-аар сонгож болно. α-г [0,0.25,0.5,0.75,1] дээр эхэлж шалгана. Нормчлолын параметрийг test-ээс тооцохгүй. Шалгуур: validation NDCG@10. https://surprise.readthedocs.io/en/stable/matrix_factorization.html';
}
''' + s[pos:]
# Put current model source in the relevant notes too.
s=s.replace("// 6: collaborative", "p.slides.items[4].speakerNotes.text='Төлөвлөсөн pretrained encoder: https://huggingface.co/intfloat/multilingual-e5-base . Query/passage prefix-ийг албан ёсны заавраар хэрэглэнэ. Монгол өгүүлбэр дээр чанарыг баталгаажуулна.';\n// 6: collaborative")
s=s.replace("// 7: weighted", "p.slides.items[5].speakerNotes.text += ' SVD implementation: https://surprise.readthedocs.io/en/stable/matrix_factorization.html';\n// 7: weighted")
Path('.ppt-build/build-v3.mjs').write_text(s,encoding='utf-8')
f=Path('.ppt-build/finalize-v2.mjs').read_text(encoding='utf-8-sig').replace('/v2/','/v3/').replace('Hybrid_movie_recommendation_visual.pptx','Hybrid_movie_recommendation_training.pptx').replace('explicitTotalSlideCount:10','explicitTotalSlideCount:12').replace("'--require-native-table-slide','9'","'--require-native-table-slide','8','--require-native-table-slide','11'").replace('requiredNativeTableOwnerSlides:[3,9]','requiredNativeTableOwnerSlides:[3,8,11]')
Path('.ppt-build/finalize-v3.mjs').write_text(f,encoding='utf-8')

