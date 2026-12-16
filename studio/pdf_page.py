"""Render one requested page locally without executing document actions."""
import base64,io,json,sys
import pypdfium2 as pdf

def extract(data,number):
    with pdf.PdfDocument(data) as doc:
        if not 1<=number<=len(doc):raise ValueError()
        page=doc[number-1]
        w,h=page.get_size()
        if not (0<w<100000 and 0<h<100000):raise ValueError()
        text=page.get_textpage().get_text_bounded().strip().replace('\r\n','\n')
        bitmap=page.render(scale=min(3,1600/max(w,h)))
        out=io.BytesIO()
        bitmap.to_pil().convert('RGB').save(out,'JPEG',quality=92)
        return dict(pages=len(doc),number=number,text=text[:30000],truncated=len(text)>30000,
                    image='data:image/jpeg;base64,'+base64.b64encode(out.getvalue()).decode())

if __name__=='__main__':
    print(json.dumps(extract(sys.stdin.buffer.read(),int(sys.argv[1]))))

