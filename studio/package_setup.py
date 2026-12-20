"""Build an offline, single-file Windows installer from a clean portable release."""
import argparse,hashlib,os,subprocess,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PREFIX=262144
FILES={'明鉴AI.exe','local.py','node.exe','.mj-portable','环境自检.cmd','启动明鉴.cmd','使用说明.md',
       'Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll','WebView2Loader.dll',
       'WebView2-LICENSE.txt','WebView2-NOTICE.txt'}
DIRS={'studio','src','models','cpu','scripts','python'}

def collect(src):
    for base,dirs,files in os.walk(src):
        folder=Path(base)
        dirs[:]=sorted(d for d in dirs if d!='__pycache__' and not (folder/d).is_symlink()
                       and not (folder/d).is_junction() and (folder!=src or d in DIRS)
                       and (folder/d)!=src/'studio/runtime')
        for name in sorted(files):
            path=folder/name
            rel=path.relative_to(src).as_posix()
            if folder==src and name not in FILES:continue
            if path.is_symlink() or name.endswith(('.pyc','.log')):continue
            if (name.lower().startswith('.env') or name.lower() in ('sessions.db','credentials.json','secrets.json')
                or path.suffix.lower() in ('.key','.pfx','.sqlite','.sqlite3','.db') and rel!='studio/resources/knowledge.db'):
                raise ValueError('Review unexpected file: '+rel)
            yield path,rel

def pack(src,out):
    if out.exists() or out.is_relative_to(src):raise ValueError('Choose a new output outside the portable directory')
    files=list(collect(src))
    if not FILES.issubset({r for _,r in files}):raise ValueError('Incomplete release')
    with out.open('xb') as f:
        f.write(bytes(PREFIX))
    with zipfile.ZipFile(out,'a',allowZip64=True) as z:
        for path,rel in files:
            z.write(path,rel,compress_type=zipfile.ZIP_STORED if rel.endswith('.gguf') else zipfile.ZIP_DEFLATED,compresslevel=1)
    print(len(files),out.stat().st_size,flush=True)
def finish(out,final):
    if final.exists():raise FileExistsError(final)
    with zipfile.ZipFile(out) as archive:
        names=set(archive.namelist())
        required=FILES|{'studio/server.py','studio/web/index.html','studio/resources/knowledge.db','python/python.exe','models/qwen.gguf'}
        if not required<=names or any(n.startswith('studio/runtime/') or n.lower().endswith('sessions.db') for n in names):
            raise ValueError('Incomplete release or private runtime data')
    compiler=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    with out.open('rb') as f:
        f.seek(PREFIX)
        digest=hashlib.file_digest(f,'sha256').hexdigest().upper()
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        config=tmp/'Package.cs'
        config.write_text('static class Package { public const int Offset='+str(PREFIX)+'; public const string Digest="'+digest+'"; }')
        from PIL import Image
        from playwright.sync_api import sync_playwright
        import io
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel='msedge',headless=True)
            page=browser.new_page(viewport=dict(width=256,height=256),offline=True)
            page.set_content('<style>body{margin:0}svg{display:block;width:256px}</style>'+ (ROOT/'web/mark.svg').read_text(encoding='utf8'))
            Image.open(io.BytesIO(page.screenshot(omit_background=True))).save(tmp/'icon.ico',format='ICO')
            browser.close()
        subprocess.run([str(compiler),'/nologo','/target:winexe','/platform:x64','/optimize+','/define:SINGLE',
            '/win32icon:'+str(tmp/'icon.ico'),'/out:'+str(tmp/'Setup.exe'),'/reference:System.Windows.Forms.dll',
            '/reference:System.Drawing.dll','/reference:System.IO.Compression.dll','/reference:Microsoft.CSharp.dll',
            str(ROOT/'Setup.cs'),str(config)],check=True)
        stub=(tmp/'Setup.exe').read_bytes()
        if len(stub)>PREFIX:raise ValueError('installer header too large')
        with out.open('r+b') as f:f.write(stub.ljust(PREFIX,b'\0'))
    final.parent.mkdir(exist_ok=True,parents=True)
    out.rename(final)
    print(final,final.stat().st_size)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('source',type=Path)
    ap.add_argument('output',type=Path)
    args=ap.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    tmp=args.output.resolve().with_suffix('.payload')
    pack(args.source.resolve(),tmp)
    finish(tmp,args.output.resolve())
