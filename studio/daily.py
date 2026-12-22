"""Optional short answers. Keep the complete professional checks on the round."""
import council,subprocess,re
from kb import local

def general(question):
    system='你是明鉴日常问答助手。用简体中文在150字以内直接回答，再简要解释。不确定就明确说明。不能联网，不虚构来源，不推断实时信息。'
    prompt='<|im_start|>system\n'+system+'<|im_end|>\n<|im_start|>user\n'+question.replace('<|','＜|')+'<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
    cmd=[str(local.M.parent/'cpu'/'llama-completion.exe'),'--offline','-m',str(local.M/'qwen.gguf'),
         '-c','4096','-t','8','-n','320','--temp','0.2','--no-display-prompt','-no-cnv','-p',prompt]
    proc=subprocess.run(cmd,capture_output=True,timeout=90,check=True,stdin=subprocess.DEVNULL,
                        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    return proc.stdout.decode('utf8','replace').strip().removesuffix('[end of text]').strip()

def respond(item,timed):
    item['daily']=True
    fact=item.get('fact')
    refs=fact['cards'] if fact else [c for c in item['cards'] if c['status']=='常识资料'][:2]
    material={'问题':item['text'],'公开资料':[c['body'][:450] for c in refs]}
    if item.get('cloud'):
        try:
            out=timed('deepseek-flash · 问答',council.call,'追问',
                      '日常知识问答。用中文先直接回答，再简短解释。资料不相关时忽略。未联网，不编造来源或实时数据。输出 JSON 字段 answer，限 300 字。',material)
            if not out['answer'].strip():raise ValueError()
            item['models']={'追问':out}
            item['answer']=out['answer']
            return
        except Exception:
            item['notes'].append('云端回答未完成，已保留本地结果。')
    if fact or item.get('rules') or item.get('flags'):return
    if not refs and len(item['text'])<=800 and not re.search('今日|今天|明天|昨天|目前|最新|实时|现任|现在|刚刚|股价|天气预报',item['text']):
        try:
            answer=timed('本地问答',general,item['text'])
            if not answer:raise ValueError()
            item['answer']=answer
            item['notes'].append('本地模型生成，未联网核实。')
            return
        except Exception:
            item['notes'].append('本地问答暂不可用。')
    if refs:
        try:
            reply=timed('本地问答',local.ask,'用通俗中文简短解答，只使用相关资料，资料不足时说明。资料：'+' '.join(material['公开资料'])+' 问题：'+item['text'][:800])
            if not reply.strip():raise ValueError()
            item['answer']=reply.strip()
            return
        except Exception:
            item['notes'].append('本地问答暂不可用。')
    item['answer']='本地资料不足，暂时无法确定。可以换个说法，或选择「云端回答」获取模型解答。'
