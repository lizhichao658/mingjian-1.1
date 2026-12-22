"""Build the portable Windows launcher using the framework compiler and existing app logo."""
import os,subprocess,sys,tempfile,io
import urllib.request,zipfile,hashlib
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

def build(out):
    out.mkdir(parents=True,exist_ok=True)
    sdk=Path(os.getenv('MJ_WEBVIEW_SDK',str(Path(tempfile.gettempdir())/'mj-webview-1.0.2903.40.zip')))
    if not sdk.exists():
        url='https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.2903.40/microsoft.web.webview2.1.0.2903.40.nupkg'
        with urllib.request.urlopen(url,timeout=45) as response:sdk.write_bytes(response.read())
    if hashlib.sha256(sdk.read_bytes()).hexdigest()!='ef128016dd1e51c59178c827ed5b8aa3322c57afa8675d930f8109505542ad74':
        raise ValueError('Unexpected WebView2 package')
    refs=[]
    with zipfile.ZipFile(sdk) as z:
        for member in ('lib/net462/Microsoft.Web.WebView2.Core.dll','lib/net462/Microsoft.Web.WebView2.WinForms.dll','build/native/x64/WebView2Loader.dll','LICENSE.txt','NOTICE.txt'):
            target=out/(('WebView2-' if member.endswith('.txt') else '')+Path(member).name)
            data=z.read(member)
            if not target.exists() or target.read_bytes()!=data:target.write_bytes(data)
            if member.startswith('lib/'):refs.append('/reference:'+str(target))
    root=Path(__file__).resolve().parent
    compiler=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    with tempfile.TemporaryDirectory() as folder:
        icon=Path(folder)/'app.ico'
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel='msedge',headless=True)
            page=browser.new_page(viewport=dict(width=256,height=256),offline=True)
            page.set_content('<style>body{margin:0}svg{display:block;width:256px}</style>'+ (root/'web/mark.svg').read_text(encoding='utf8'))
            Image.open(io.BytesIO(page.screenshot(omit_background=True))).save(icon,format='ICO',sizes=[(n,n) for n in (16,24,32,48,64,128,256)])
            browser.close()
        subprocess.run([str(compiler),'/nologo','/target:winexe','/optimize+','/win32icon:'+str(icon),
            '/win32manifest:'+str(root/'desktop.manifest'),'/platform:x64',*refs,'/out:'+str(out/'明鉴AI.exe'),'/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll',str(root/'DesktopWindow.cs'),str(root/'launcher.cs')],check=True)
        subprocess.run([str(compiler),'/nologo','/target:winexe','/optimize+','/win32icon:'+str(icon),
            '/platform:x64','/out:'+str(out/'安装明鉴AI.exe'),'/reference:System.Windows.Forms.dll',
            '/reference:System.Drawing.dll','/reference:Microsoft.CSharp.dll',str(root/'Setup.cs')],check=True)

if __name__=='__main__':build(Path(sys.argv[1]).resolve())
