"""Optional, single-pass search after an inconclusive smart text check."""
import re
from provenance import trace
from reassess import prepare

def enrich(request,item,history):
    if (request.get('autoSource') is not True or request.get('smart') is not True
            or request.get('cloud') is not True or item.get('kind')!='分析'
            or item.get('image') or item.get('fact') or item.get('lookups')):
        return
    status=item.get('models',{}).get('快核',{}).get('status')
    if status not in ('待核实','可能有误','缺少条件'):return
    query=item['text'].strip()
    def skip(reason):
        item['sourceHint']=reason
    if not 2<=len(query)<=160 or re.search(r'[\r\n]|[。！？!?；;].',query):
        return skip('请先选取一句完整的公开说法。')
    if re.search(r'今天|昨天|明天|昨日|今日|今年|去年|本周|上周|近期|目前|最近|本月|上月|刚刚',query):
        return skip('请把相对时间改为具体日期再检索。')
    if re.search(r'[@＠]|https?://|www\.|(?:\d[\s-]*){7}|电话|邮箱|微信|住址|身份证|银行卡|密码|密钥|账号|联系人|订单号|手机号',query,re.I):
        return skip('可能涉及隐私，请先删除个人信息再检索。')
    if any(log['query']==query and not log.get('official') for turn in history for log in turn.get('lookups',[])):
        return skip('本会话已检索过相同文字，已跳过本次联网搜索。')
    try:
        log=trace(query)
        log['automatic']=True
        if log['rows'] and not any(r.get('quote') for r in log['rows']):
            log['note']+=' 未取得可核对的正文引文，已隐藏未验证的搜索结果。'
            log['rows']=[]

        log['plan']=prepare(item,log)
        item['lookups']=[log]
    except Exception:
        skip('自动检索未完成，已保留初判。可在检查网络和额度后手动检索。')
