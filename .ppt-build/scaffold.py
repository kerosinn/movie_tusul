import zipfile,xml.etree.ElementTree as E
src='D:/downloads/f.ppt.pptx'; dest='D:/downloads/Tusul/.ppt-build/scaffold.pptx'
ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
E.register_namespace('a',ns['a']);E.register_namespace('p',ns['p'])
titles=['','Судалгааны үндэслэл','Төслийн зорилго','Хэрэгжүүлэх зорилтууд','Өгөгдлийн бэлтгэл','Санал болгох хоёр арга','Хосолмол санал болгох арга','Системийн хэрэгжүүлэлт','Үнэлгээний төлөвлөгөө','Хүлээгдэж буй үр дүн']
def settext(s,text):
 ts=s.findall('.//a:t',ns)
 if ts:
  ts[0].text=text
  for t in ts[1:]:t.text=''
def getid(s):return s.find('p:nvSpPr/p:cNvPr',ns).get('id')
with zipfile.ZipFile(src) as z,zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as out:
 for name in z.namelist():
  data=z.read(name)
  if name=='ppt/presentation.xml':
   root=E.fromstring(data);lst=root.find('p:sldIdLst',ns);lst.remove(list(lst)[-1]);data=E.tostring(root)
  elif name=='ppt/slides/slide1.xml':
   root=E.fromstring(data)
   for s in root.findall('.//p:sp',ns):
    sid=getid(s)
    if sid=='10':settext(s,'ХИЙМЭЛ ОЮУНД СУУРИЛСАН ХОСОЛМОЛ КИНО САНАЛ БОЛГОХ СИСТЕМ')
    if sid=='11':settext(s,'Төслийн ажлын санал\nАгуулга ба хэрэглэгчийн үнэлгээг хослуулах арга\n\nИлтгэгч: ____________________\nУдирдагч: ____________________')
   data=E.tostring(root)
  elif name.startswith('ppt/slides/slide') and name.endswith('.xml'):
   try:i=int(name.split('slide')[-1].split('.')[0])
   except: i=0
   if 2<=i<=10:
    root=E.fromstring(z.read('ppt/slides/slide3.xml'))
    for s in root.findall('.//p:sp',ns):
     sid=getid(s)
     if sid=='17':settext(s,titles[i-1])
     if sid=='18':settext(s,'')
     if sid=='8':settext(s,'2026.11.06')
     if sid=='11':settext(s,'ХОСОЛМОЛ КИНО САНАЛ БОЛГОХ СИСТЕМ')
     if sid=='14':settext(s,str(i))
    data=E.tostring(root)
  out.writestr(name,data)
