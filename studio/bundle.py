"""Build an offline Windows test directory from the project machine. Never copies sessions or credentials."""
from pathlib import Path
import os,shutil,sys,subprocess

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[1]).resolve()
HOME=Path(os.getenv('MJ_HOME','D:/MingJianAI'))
prefix=Path(sys.base_prefix)
legacy=Path(os.environ['MJ_NEWS_PYTHON']).parents[1]/'Lib/site-packages'
if OUT==ROOT or ROOT in OUT.parents or OUT==HOME:raise ValueError('choose an empty directory outside source')
if OUT.exists() and not (OUT/'.mj-portable').exists():raise FileExistsError(OUT)
OUT.mkdir(exist_ok=True)
(OUT/'.mj-portable').write_text('MingJian offline test kit v1')

def copy(src,dest):
    if src.is_symlink() or '__pycache__' in src.parts or src.suffix in ('.pyc','.log'):return
    if src.is_dir():
        for f in src.iterdir():copy(f,dest/f.name)
    else:
        if dest.is_file() and src.stat().st_size==dest.stat().st_size and src.stat().st_mtime_ns==dest.stat().st_mtime_ns:return
        dest.parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(src,dest)

if '--app' not in sys.argv:
    target=OUT/'python'
    for name in ['python.exe','python312.dll','python3.dll','LICENSE.txt','vcruntime140.dll','vcruntime140_1.dll','DLLs']:
        if (prefix/name).exists():copy(prefix/name,target/name)
    for f in (prefix/'Lib').iterdir():
        if f.name not in ('site-packages','test','idlelib','ensurepip','tkinter','turtledemo'):copy(f,target/'Lib'/f.name)
    for f in (Path(sys.prefix)/'Lib/site-packages').iterdir():
        if not f.name.startswith(('pip','__editable__')):copy(f,target/'Lib/site-packages'/f.name)
    for f in legacy.iterdir():
        if f.name.split('-')[0] in ('torch','torchvision','torchgen','functorch','sympy','mpmath','networkx','pandas','pandas.libs','dateutil','python_dateutil','tzdata','regex','safetensors'):
            copy(f,target/'Lib/site-packages'/f.name)
    (target/'python312._pth').write_text('.\nDLLs\nLib\nLib/site-packages\n../studio\n../src\n../scripts\n',encoding='ascii')
    for name in ['bge.onnx','tokenizer.json','qwen.gguf','multi-provider-source-v12.npz','pe_tiny.onnx']:
        copy(HOME/'models'/name,OUT/'models'/name)
    for f in (HOME/'cpu').iterdir():
        if f.suffix=='.dll' or f.name.startswith('LICENSE') or f.name=='llama-completion.exe':copy(f,OUT/'cpu'/f.name)
    copy(Path(shutil.which('node')),OUT/'node.exe')
copy(HOME/'local.py',OUT/'local.py')
for f in (ROOT/'studio').iterdir():
    if f.name in ('web','resources','rules','README.md','portable-packages.txt') or (f.suffix=='.py' and f.name!='bundle.py'):
        copy(f,OUT/'studio'/f.name)
for f in (ROOT/'src/mingjian').rglob('*.py'):copy(f,OUT/f.relative_to(ROOT))
copy(ROOT/'scripts/explain_lite.py',OUT/'scripts/explain_lite.py')
for f in (ROOT/'studio').glob('*.csv'):copy(f,OUT/'studio'/f.name)
base='@echo off\nsetlocal\ncd /d "%~dp0"\nset "MJ_HOME=%CD%"\nset "MJ_NEWS_PYTHON=%CD%\\python\\python.exe"\nset "PATH=%CD%;%CD%\\python;%SystemRoot%\\System32;%SystemRoot%"\nset "MJ_DATA=%CD%\\studio\\runtime"\nset "MJ_PORT=18778"\nset "PYTHONUTF8=1"\n'
for name,cmd in [('启动明鉴','studio\\server.py --open\nif errorlevel 1 pause'),('环境自检','studio\\health.py\npause')]:
    (OUT/(name+'.cmd')).write_text(base+'python\\python.exe -X utf8 '+cmd+'\n',encoding='ascii')
from build_launcher import build
launcher=OUT/'明鉴AI.exe'
if not all((OUT/f).is_file() for f in ('明鉴AI.exe','安装明鉴AI.exe','Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll','WebView2Loader.dll')) or any((ROOT/'studio'/f).stat().st_mtime_ns>launcher.stat().st_mtime_ns for f in ('desktop.manifest','launcher.cs','DesktopWindow.cs','Setup.cs','build_launcher.py','web/mark.svg')):
    build(OUT)
if (OUT/'明鉴AI-新版.exe').exists():copy(launcher,OUT/'明鉴AI-新版.exe')
copy(ROOT/'studio/portable-guide.md',OUT/'使用说明.md')
print('Ready',OUT)

