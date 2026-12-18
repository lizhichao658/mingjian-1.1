"""Original verification checklists, intentionally separate from laws and cases."""
from kb import ROOT,embed
import sqlite3

CARDS=[
('M20','地域范围与否定表述','不代表全国 仅限 省内 全国配送','分开标记销售榜单的样本地域和物流服务范围。若材料写明不代表全国，查找发布方的原始统计口径，保留否定词所在整句。'),
('M21','单件价格与凑单分摊','券后价 单件 满减 凑单 分摊','先核对单件是否达到门槛，再看多件合并、排除商品和分摊方式。用结算明细确认该商品实际承担的金额，不能直接把整单优惠从每件商品中扣除。'),
('M22','预售定金和尾款','预售 定金 尾款 抵扣','记录定金实付、抵扣金额、尾款实付及退款条件。将两次实付相加，避免把可抵扣金额再次从尾款中扣减。'),
('M23','会员价格与首购限制','会员价 新客 首单 首购','对照老客与新客、付费会员与非会员的结算页。记录账号资格、活动时段和领取入口，区分普遍售价与限定价格。'),
('M24','活动预告与实际举行','原定 改期 取消 举行 通知','先核对主办方与场次，再按发布时刻排列预告、改期通知和现场记录。只有预告时保留计划语气。'),
('M25','生成声明与图片模型分歧','AIGC 生成声明 元数据 AI图片','分别记录文件自述、像素模型线索与发布者说明。平台转码可能移除字段，先索取原文件并核对首次发布记录。'),
('M26','截图与原始报道','截图 新闻标题 标题修改','核对报道地址、发布账号、更新时间及正文段落。保存截图中的标题版本，检查是否有更正说明。'),
('M27','重复转载与独立来源','转载 多家媒体 通稿 独立来源','检查多个页面的引述对象、文末署名及核心句子。若都引用同一稿件，按一条来源链记录，继续查找独立原始材料。')]

def install():
    vectors=embed([title+' '+tags+' '+body for _,title,tags,body in CARDS])
    with sqlite3.connect(ROOT/'resources'/'knowledge.db') as db:
        for (key,title,tags,body),vector in zip(CARDS,vectors,strict=True):
            db.execute('insert or ignore into cards(id,status,title,body,tags,url,version,vector) values(?,?,?,?,?,?,?,?)',(key,'核查方法',title,body,tags,'','2026-12-18',vector.tobytes()))
        print('新增',db.total_changes)
if __name__=='__main__':install()
