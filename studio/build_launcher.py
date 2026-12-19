"""Build the portable Windows launcher using the framework compiler and existing app logo."""
import os,subprocess,sys,tempfile,io
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

def build(out):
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
            '/out:'+str(out/'明鉴AI.exe'),'/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll',str(root/'launcher.cs')],check=True)

if __name__=='__main__':build(Path(sys.argv[1]).resolve())
