# 擋稿層（12-20 起取代外部 AI 擋稿）：程式先擋明顯問題，Claude 本人再照開工卡三之四審。
# 用法：from 擋稿 import check ；check(稿, 原文或None, 類型) → [否決原因...]，空清單＝程式檢查通過
import re,os,importlib.util
D=os.path.dirname(os.path.abspath(__file__))
_s=importlib.util.spec_from_file_location("選文",os.path.join(D,"選文.py")); _m=importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
BLOCK=_m.BLOCK  # 政治、刑案、災難字，和選文共用一份
AI_SELLER=["小編","總而言之","讓我們一起","希望對你有幫助","手刀","快下單","團購","優惠碼","私訊","私我"]
# 12-25 實測後補（變更單/擋稿補漏_2026-12-25.md）：只收意思明確的寫法；「酒店」「走心」這種有台灣用法的留給評審看
MORE=[("政治／刑案／自傷",r"持刀(搶|砍|闖)|搶(超商|銀行)|燒炭(?!.{0,6}(烤|肉))|(選|投)(給)?(里長|議員|立委|市長|總統).{0,6}(投|選)?|投給誰"),
      ("叫人私訊（W-12）",r"加我賴|加賴|加\s*[Ll][Ii][Nn][Ee]|[Dd][Mm]\s*我|密我|敲我(?!門)|私(給)?你|(來)?找我聊.{0,8}(傳|給)你|(傳|丟)給你(連結|資料)"),
      ("叫人按讚分享追蹤（A-10）",r"按個讚|記得按讚|點個愛心|點個讚|(幫忙|快|記得|麻煩|歡迎|請)(轉發|分享)|(轉發|分享)(給|出去)你?的?(朋友|家人)|(記得|先|快|趕快|建議)收藏|收藏起來|給(我)?一?[個顆](愛心|小紅心)(?!便當)|關注我"),
      ("出選擇題或叫人留言（W-10）",r"你們覺得呢|你覺得呢[？?]?\s*$|留言(告訴|跟)我|留言選|留言區?見|(在|到|來)?(底下|下面)留言(吧|給我|喔|哦|$)|留言\s*[+＋]\s*1"),
      ("賣家口吻（B-06）",r"限時(特價|優惠)|趕快搶|搶購|錯過不再|熱賣|庫存有限|本店|全網最低|最低價保證|(趕快|手刀|直接|立刻)下單|賣完就沒|最後[0-9一二三四五六七八九十兩]+(組|件|盒)"),
      ("療效或保證（B-04、W-29）",r"治好|(可以|能|有效)治療|根治(?!好)|抗癌|降血壓|血壓就降|三高.{0,6}(正常|降|改善)|(痘痘|痘疤|皺紋|黑斑).{0,4}(全消|不見|消失)|(瘦|減)了?\s*[0-9一二三四五六七八九十兩]+\s*(公斤|kg).{0,6}(神器|保證|就靠)|(神器|保證|就靠).{0,8}(瘦|減)"),
      ("AI 腔（J-10）",r"值得注意的是|不僅如此|更重要的是|不只是.{1,15}[，,]\s*(而是|更是)|快節奏的(時代|生活)|在這個.{1,8}的時代"),
      ("M 會擋的字（12-27 實測，昔峻稿被 M 擋「減肥」，改「節食」）",r"減肥"),
      ("導去個人頁（看意思第 4 題）",r"(點|看|去)(我)?(的)?(頭像|個人(檔案|頁)|主頁|自介|簡介)"),
      ("主文有連結（A-10）",r"www\.|\b[a-z0-9-]+\.(dm|me|cc|io|ly|gg|net|org|shop|app)\b|連結(在|放|貼).{0,3}留言")]
CN=["小姐姐","小哥哥","YYDS","種草","拔草","整挺好","絕絕子","親測有效","給力","接地氣","水平高","優化一下","視頻","質量","軟件","信息","網絡","土豆","打卡點","高端","內存","屏幕"]
try:
    from opencc import OpenCC; _cc=OpenCC("s2t")
except Exception: _cc=None  # 沒裝就只用 CN 清單；安裝：pip install opencc-python-reimplemented
OK_CHARS=set("台后里干只余于才几了向松系范准游冲云借吃周群床注峰秘杯丑霉粽")  # 繁體也常用、s2t 會誤改的字
EMOJI=re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
def check(post,src=None,kind="原創",recent=None):
    # recent：同帳號近 7 天已通過的稿（run.py 從產線紀錄帶入），用來擋「跟近期太像」（Josh 12-24「每個文章內容區隔大一點」）
    v=[]
    if re.search(r"冷知識|小知識",post.strip().split("\n")[0]): v.append("第一行有「冷知識」（Josh 12-24：前面不要都只打冷知識，W-18）")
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
    for name,p in MORE:
        m=re.search(p,post); m and v.append(f"{name}：{m[0]}")
    if len(re.findall(r"(?m)^\s*(?:[1-9１-９][.、．)）]|[A-Da-d][.、．)）:：])",post))>=2 and re.search(r"[？?]",post): v.append("像在出選擇題（W-10）")
    if len(EMOJI.findall(post))>1: v.append("emoji 超過 1 個")
    if len(post)>500: v.append("超過 500 字（J-09）")
    if kind=="改寫" and src:  # A-14：沿用結構，不抄句子（12-24）
        a,b=(re.sub(r"[\W_]","",t) for t in (post,src)); n=8
        same=next((a[i:i+n] for i in range(len(a)-n+1) if a[i:i+n] in b),None)
        same and v.append("和原文連續 8 字以上相同："+same+"…（近乎照抄，A-14）")
    if kind=="改寫" and src and len(post)>len(src)*1.3: v.append(f"改寫比原文長超過三成（{len(post)}/{len(src)}）")
    return v
