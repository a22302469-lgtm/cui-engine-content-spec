# 擋稿層（12-20 起取代外部 AI 擋稿）：程式先擋明顯問題，Claude 本人再照開工卡三之四審。
# 用法：from 擋稿 import check ；check(稿, 原文或None, 類型) → [否決原因...]，空清單＝程式檢查通過
import re,os,importlib.util
D=os.path.dirname(os.path.abspath(__file__))
_s=importlib.util.spec_from_file_location("選文",os.path.join(D,"選文.py")); _m=importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
BLOCK=_m.BLOCK  # 政治、刑案、災難字，和選文共用一份
AI_SELLER=["小編","總而言之","讓我們一起","希望對你有幫助","手刀","快下單","團購","優惠碼","私訊","私我"]
CN=["視頻","質量","軟件","信息","網絡","土豆","打卡點","高端","內存","屏幕"]
try:
    from opencc import OpenCC; _cc=OpenCC("s2t")
except Exception: _cc=None  # 沒裝就只用 CN 清單；安裝：pip install opencc-python-reimplemented
OK_CHARS=set("台后里干只余于才几了向松系范准游冲云借吃周群床注峰秘杯丑")  # 繁體也常用、s2t 會誤改的字
EMOJI=re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
def check(post,src=None,kind="原創",recent=None):
    # recent：同帳號近 7 天已通過的稿（run.py 從產線紀錄帶入），用來擋「跟近期太像」（Josh 12-24「每個文章內容區隔大一點」）
    v=[]
    if re.match(r"\s*冷知識",post): v.append("開頭是「冷知識」（Josh 12-24：前面不要都只打冷知識，W-18）")
    if recent:
        import difflib
        head=post.strip().split("\n")[0][:6]
        for r in recent:
            if head and r.strip().split("\n")[0][:6]==head: v.append("開頭和近期稿一樣："+head+"（W-18）"); break
            if difflib.SequenceMatcher(None,post,r).ratio()>0.5: v.append("和近期稿太像："+r[:20]+"（W-18）"); break
    hit=[w for w in BLOCK if w in post]; hit and v.append("政治／刑案／災難字："+"、".join(hit))
    hit=[w for w in AI_SELLER if w in post]; hit and v.append("AI 腔／賣家口吻／叫人私訊："+"、".join(hit))
    hit=[w for w in CN if w in post]; hit and v.append("中國用語："+"、".join(hit))
    if _cc:
        sc=sorted({c for c in post if c not in OK_CHARS and _cc.convert(c)!=c})
        sc and v.append("簡體字："+"".join(sc))
    if re.search(r"按讚|分享出去|追蹤我|快分享|幫我分享",post): v.append("叫人按讚分享追蹤（A-10）")
    if re.search(r"https?://|\.com|\.tw/|coupa\.ng",post): v.append("主文有連結（A-10）")
    if "#" in post: v.append("有 #標籤（規則：不用 hashtag）")
    if re.match(r"\s*(有沒有人|求推薦|玄學提醒)",post): v.append("禁用開頭（W-09）")
    if re.search(r"留言告訴我",post): v.append("禁用結尾（W-10）")
    if len(EMOJI.findall(post))>1: v.append("emoji 超過 1 個")
    if len(post)>500: v.append("超過 500 字（J-09）")
    if kind=="改寫" and src:  # A-14：沿用結構，不抄句子（12-24）
        a,b=(re.sub(r"[\W_]","",t) for t in (post,src)); n=8
        same=next((a[i:i+n] for i in range(len(a)-n+1) if a[i:i+n] in b),None)
        same and v.append("和原文連續 8 字以上相同："+same+"…（近乎照抄，A-14）")
    if kind=="改寫" and src and len(post)>len(src)*1.3: v.append(f"改寫比原文長超過三成（{len(post)}/{len(src)}）")
    return v
