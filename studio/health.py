"""Read-only checks. Never reads credential values or sends requests."""
import importlib.util,os,sqlite3,shutil,sys,subprocess
from pathlib import Path

BASE=Path(__file__).resolve().parent
HOME=Path(os.getenv('MJ_HOME','D:/MingJianAI'))
NEWS=Path(os.getenv('MJ_NEWS_PYTHON',Path.home()/'Documents/Codex/2026-12-04/vibe-coding-ai-vibe-coding-vibe/work/mingjian/.venv/Scripts/python.exe'))

def checks(deep=False):
    result=[]
    def check(name,ok,fix,optional=False):
        result.append(dict(name=name,ok=bool(ok),fix='' if ok else fix,optional=optional))
    def installed(*modules):
        return all(importlib.util.find_spec(m) for m in modules)
    check('Python 运行环境',sys.version_info>=(3,11) and installed('numpy','PIL','onnxruntime','cv2'),'需要 Python 3.11+ 和主要推理依赖')
    check('本地推理服务',(HOME/'local.py').is_file(),'检查 MJ_HOME 和 local.py')
    check('图中文字识别',installed('rapidocr'),'安装 RapidOCR 和配套权重')
    check('向量检索',installed('tokenizers') and all((HOME/'models'/s).is_file() for s in ['tokenizer.json','bge.onnx']),'检查 BGE 模型及词表')
    try:
        db=sqlite3.connect((BASE/'resources'/'knowledge.db').as_uri()+'?mode=ro',uri=True)
        count=db.execute("select count(*) from cards where status!='待复核'").fetchone()[0]
        db.close()
    except sqlite3.Error:count=0
    check('知识库 · '+str(count)+' 条可检索资料',count>0,'恢复 resources/knowledge.db')
    check('营销规则',shutil.which('node') and (BASE/'rules/dictionary.json').exists(),'检查 Node.js 和规则词典')
    check('本地对话',(HOME/'cpu/llama-completion.exe').is_file() and (HOME/'models/qwen.gguf').is_file(),'检查 Qwen 权重和 llama.cpp')
    check('生成特征分级筛查',installed('raiw_source_classify') and (HOME/'models/multi-provider-source-v12.npz').is_file(),'检查 RAIW 运行库及 v12 权重')
    check('PE Tiny 辅助模型',installed('onnxruntime') and (HOME/'models/pe_tiny.onnx').is_file(),'检查 PE Tiny ONNX 权重')
    check('新闻核验',NEWS.is_file() and (BASE/'resources/model.pt').is_file(),'配置 MJ_NEWS_PYTHON 和新闻模型')
    edge=any((Path(os.getenv(k,'.'))/'Microsoft/Edge/Application/msedge.exe').is_file() for k in ('ProgramFiles(x86)','ProgramFiles','LOCALAPPDATA'))
    check('PDF 导入与导出',installed('playwright','pypdfium2') and edge,'检查 Edge、Playwright 和 pypdfium2')
    for label,key in [('DeepSeek','DEEPSEEK_API_KEY'),('豆包','ARK_API_KEY'),('百炼','DASHSCOPE_API_KEY')]:
        check(label+' · 密钥配置',bool(os.getenv(key)) or (Path(os.getenv('LOCALAPPDATA','.'))/'MingJian/api'/key).is_file(),'缺少该平台密钥，可继续本地使用',True)
    if deep:
        probes=[('新闻模型加载',[str(NEWS),'-c','import torch;print(torch.__version__)']),
                ('本地模块导入',[sys.executable,'-c',"import sys;sys.path.insert(0,'studio');import engine;from source_screen import runtime;runtime()"])]
        for name,cmd in probes:
            try:ok=subprocess.run(cmd,cwd=BASE.parent,timeout=40,capture_output=True).returncode==0
            except (OSError,subprocess.TimeoutExpired):ok=False
            check(name,ok,'请运行本地回归测试检查依赖')
    return result

if __name__=='__main__':
    data=checks(True)
    for row in data:print('[通过]' if row['ok'] else '[可选]' if row['optional'] else '[异常]',row['name'],row['fix'])
    sys.exit(int(any(not r['ok'] and not r['optional'] for r in data)))

