import zipfile,sys,os
for f in sys.argv[1:]:
    t=f+'.tmp'
    with zipfile.ZipFile(f) as a,zipfile.ZipFile(t,'w',zipfile.ZIP_DEFLATED) as b:
        for i in a.infolist():
            d=a.read(i.filename)
            if i.filename.endswith('.xml') and i.filename!='ppt/presentation.xml':
                for n in (b'Be Vietnam Pro',b'JetBrains Mono'): d=d.replace(b'typeface="'+n+b'"',b'typeface="Arial"')
            b.writestr(i,d)
    os.replace(t,f)
