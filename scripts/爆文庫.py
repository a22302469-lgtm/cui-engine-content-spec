# 爆文知識庫的欄位檢查與查詢。
#   python3 -I scripts/爆文庫.py 檢查                 檢查欄位，印出篇數
#   python3 -I scripts/爆文庫.py 找 <題材、寫法、讀者反應或貼文代碼> [篇數]   給寫手和評審找同題材的真爆文
#   python3 -I scripts/爆文庫.py 對照 <類別或原文字詞> [篇數]   對照案例庫：普通、低互動、小帳號爆文、自家低曝光、自家高曝光低互動、自家評審高分低曝光、自家表現好
#   python3 -I scripts/爆文庫.py 留言 <貼文代碼、題材或寫法> [則數]   真實留言（真人寫的，跟知識庫的「推測留言」分開）
#   python3 -I scripts/爆文庫.py 收原文 <檔案> <日期>    瀏覽器蒐集.js 的結果檔（工具自動存的那個檔直接給路徑就行），篩選去重加進 素材庫/爆文原文庫.jsonl（還沒標註的第二層）
#   python3 -I scripts/爆文庫.py 待讀 [篇數]             印出還沒有人讀過意思的貼文作者和全文（知識庫、原文庫、對照案例庫）
#   python3 -I scripts/爆文庫.py 複看 <讀完用的檔案> <日期>   印出第一個人要留的貼文，給另一個助手重看（作者介紹、串文一起印），結果存 紀錄/讀意思/<日期>_複看.json：{"代碼":"可以" 或 "政治：為什麼"、"廣告：為什麼"…}。沒有這個檔，讀完 不給存
#   python3 -I scripts/爆文庫.py 串文清單 <日期>      那天收的「作者:代碼」，給 雲端蒐集.js 看串文 用
#   python3 -I scripts/爆文庫.py 讀完 <檔案> <日期>      檔案是 {"貼文代碼":"留"、"留：理由"（主文、作者串文或個人頁介紹有招攬、連結、政治字眼的一定要寫理由，不然不給存） 或 "政治"／"刑案"／"死亡或失蹤"／"重病"／"廣告"／"自拍露臉"／"成人"／"醫療偏方"／"其他"}（自拍露臉＝重點是看本人的臉或身材；醫療偏方＝沒根據的治病、瘦身、養生說法；廣告＝廣告、業配、抽獎、接案、店家推銷、活動宣傳、叫人追蹤或湊讚；政治含政治人物和政府機關發的日常文），每篇都要自己讀過才寫；不是「留」的從庫裡拿掉，全文和原因存到 BACK
#   python3 -I scripts/爆文庫.py 原文 <字詞> [篇數]       在原文庫找含這個詞的真爆文，讚多的在前
# 目標（Josh 12-25 03:17）：知識庫＋原文庫合計一萬則，不花錢、每天加（他按卡）。原文庫只保證真的爆過、有全文；寫稿引用原型仍以標註過的知識庫為準。
# 檔案 素材庫/爆文知識庫.jsonl，一行一篇。必填欄位見 MUST；最高讚留言和同作者沒爆的文拿得到就填，拿不到留空，不准編；貼文網址＝https://www.threads.com/t/代碼。
# 找、對照、留言都照日期換一批，同一天結果固定，隔天不同。對照會附同作者爆的那篇（同作者爆文原文），沒有就是 null；
#   「文字能獨立」是 true 的排前面（只看文字就懂），false 的多半要看圖或認識那個圈子，null 是還沒人判。
import json,os,re,sys,collections,random,datetime
P=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'素材庫','爆文知識庫.jsonl')
MUST=('貼文代碼','讚數','原文','題材','寫法','共鳴點','轉給誰','骨架','讀者反應','時效','蒐集日')
def today(L):
    L=list(L); random.Random(str(datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).date())).shuffle(L); return L
RAW=os.path.join(os.path.dirname(P),'爆文原文庫.jsonl')
SEEN=os.path.join(os.path.dirname(P),'讀意思紀錄.jsonl'); BACK=os.path.join(os.environ.get('CUI_ROOT','/mnt/project-files'),'governance/營運制度/知識庫剔除備份.jsonl')  # 備份有別人的私事，不放公開倉庫
LIBS=[P,RAW,os.path.join(os.path.dirname(P),'對照案例庫.jsonl')]; WHY=('政治','刑案','死亡或失蹤','重病','廣告','自拍露臉','成人','醫療偏方','其他')
rows=lambda p:[json.loads(l) for l in open(p,encoding='utf-8').read().split('\n') if l.strip()] if os.path.exists(p) else []
SKIP=re.compile(r'[\u3040-\u30ff\uac00-\ud7af]|[这们说买觉给让谁钱妈爱发现孩儿]|[嘅喺咗唔冇佢哋啲嗰]|過世|往生|離世|告別式|靈骨塔|頭七|安寧病房|化療|中風|截肢|加護病房|癌|安樂死|自殺|性侵|家暴|撞死|罷免|選輸|選完|立委|議員|市長|總統|選舉|候選|沈伯洋|賴瑞隆|賴清德|蔣萬安|柯文哲|韓國瑜|盧秀燕|陳其邁|謝龍介|民進黨|國民黨|民眾黨|共產黨|綠營|藍營|中共|統戰|政治|政見|政府|政黨|市政|衛福|選務|前瞻|移工|殉職|抗議|死刑|闢謠|致死|害死|疫情|主委|小水滴|青鳥|飄帶|洋流|李四川|世堅|盧嬤|朝方|噗馬|撲馬|競總|謝票|選務|外勞|兇嫌|石虎|開幕|約砲|裸照|色情|情色|偏方|下單|團購|抽獎|抽\d+位|免費入場|快閃店|追蹤我|歡迎追蹤|先追蹤|\d+ ?個?讚|[Ll]ine ?[Ii][Dd]|09\d{2}[- ]?\d{3}[- ]?\d{3}|https?://')
def unread():
    seen={e['貼文代碼'] for e in rows(SEEN)}; return [e for p in LIBS for e in rows(p) if e['貼文代碼'] not in seen]
SELL=re.compile(r'諮詢|服務|規劃|課程|報名|付費|出售|販售|團購|開團|私訊|下單|折扣|優惠|工商|分潤|賣場|預購|訂購|預約|抽獎|追蹤|逛逛|免運|現貨|連結|報價|營業|地址|歡迎前往|https?://|政治|政府|選舉|投票|立委|議員|總統|藍綠|藍色綠色|中共|台灣國',re.I)
OWNER=re.compile(r'立委|立法委員|議員|市長|縣長|里長|政黨|黨部|發言人|候選|理事長|官方|本店|門市|專賣|專門|茶行|工作室|品牌|賣貨便|蝦皮|團購|合作|邀約|業配|廠商|下單|訂購|購買|代購|報名|課程|諮詢|預約|服務|變現|副業|創業|自媒體|APP|Line|官網|https?://|保護台灣|台獨|統一',re.I)
PITCH=re.compile(r'關注我|追蹤|按讚|上線|開賣|預購|團購|優惠|折扣|賣貨便|下單|訂購|報名|抽獎|私訊|新歌|新書|我是一家|我們家的|[發傳留]\s*\S{1,4}\s*[給到]我|教你|快來|一起玩|加好友|加粉|國台灣|國家|主體意識|政治|政府|選舉|https?://',re.I)
def asks(day):
    """那天看過的貼文，主文、作者自己的串文、個人頁介紹裡有招攬、連結或政治字眼的：代碼→那幾句。要留就得寫理由（第八、第九次驗收：只查串文漏掉 5 篇問題在主文或作者身分的）"""
    T,B=threads(day),bios(day); out={}
    for e in (e for p in LIBS[:2] for e in rows(p) if e['貼文代碼'] in T):
        c=e['貼文代碼']; h=[x for x in T[c] if SELL.search(x) or PITCH.search(x)]
        if day>='2027-01-02':
            b=B.get((e.get('作者') or '').lstrip('@'),''); h+=['［主文］'+e['原文']]*bool(SELL.search(e['原文']) or PITCH.search(e['原文']))+['［作者介紹］'+b]*bool(OWNER.search(b))
        if h: out[c]=h
    return out
def saved(day,key):
    import glob
    return {c:v for g in sorted(glob.glob(os.path.join(os.path.dirname(os.path.dirname(P)),'紀錄','讀意思',day+'_串文*.json'))) for c,v in json.load(open(g,encoding='utf-8')).get(key,{}).items()}
threads=lambda day:saved(day,'串文')
bios=lambda day:saved(day,'介紹')
def show(e):
    """一篇貼文連作者介紹、作者自己的串文一起印，讀的人不用另外翻檔"""
    day=e.get('蒐集日') or ''; b=bios(day).get((e.get('作者') or '').lstrip('@')); t=threads(day).get(e['貼文代碼'])
    return ' | '.join([e['貼文代碼'],str(e.get('作者')),e['原文'].replace('\n','/')]+(['作者介紹：'+b.replace('\n','/')] if b else [])+(['作者串文：'+' ◆ '.join(x.replace('\n','/') for x in t)] if t else []))
def second(day):
    """另一個助手重看過的結果：代碼→可以／原因"""
    f=os.path.join(os.path.dirname(os.path.dirname(P)),'紀錄','讀意思',day+'_複看.json'); return json.load(open(f,encoding='utf-8')) if os.path.exists(f) else {}
def judged(f,day):
    ans=json.load(open(f,encoding='utf-8')); why={c:v[2:].strip() for c,v in ans.items() if v.startswith('留：')}; ans={c:'留' if c in why else v for c,v in ans.items()}; have={e['貼文代碼'] for p in LIBS for e in rows(p)}
    bad=[c for c,v in ans.items() if v not in ('留',)+WHY or c not in have]
    if bad: sys.exit(f'沒有存：這些代碼不在庫裡，或原因不是 留／{"／".join(WHY)}：{bad}')
    miss=sorted({e['貼文代碼'] for p in LIBS[:2] for e in rows(p) if e['蒐集日']==day}&{c for c,v in ans.items() if v=='留'}-set(threads(day)))
    if miss: sys.exit(f'沒有存：這 {len(miss)} 篇還沒看作者自己的串文，先跑 雲端蒐集.js 看串文：{miss[:10]}')
    if day>='2027-01-03':
        fresh={e['貼文代碼'] for p in LIBS[:2] for e in rows(p) if e['蒐集日']==day}&{c for c,v in ans.items() if v=='留'}; B=bios(day); S=second(day)
        nobio=[e['貼文代碼'] for p in LIBS[:2] for e in rows(p) if e['貼文代碼'] in fresh and e['作者'].lstrip('@') not in B]
        if nobio: sys.exit(f'沒有存：這 {len(nobio)} 篇沒有作者的個人頁介紹，重跑 看串文：{nobio[:10]}')
        gap=sorted(fresh-set(S)); no={c:S[c] for c in fresh if c in S and S[c]!='可以' and not why.get(c)}
        if gap: sys.exit(f'沒有存：這 {len(gap)} 篇還沒有第二個人看過，先跑 爆文庫.py 複看 <這個檔> {day}：{gap[:10]}')
        if no: sys.exit('沒有存：第二個人說不該留。照他的原因剔除，真的要留就寫「留：理由」：\n'+'\n'.join(f'{c}　{v}' for c,v in no.items()))
    lack={c:h for c,h in asks(day).items() if ans.get(c)=='留' and not why.get(c)}
    if lack: sys.exit('沒有存：這幾篇主文、作者串文或作者介紹裡有像招攬、連結、政治的話。是就填「廣告」或「政治」，不是就填「留：為什麼不算」，拿不準就剔除：\n'+'\n'.join(f'{c}　'+' ◆ '.join(x.replace('\n',' ')[:150] for x in h[:4]) for c,h in lack.items()))
    own={e['貼文代碼'] for e in rows(LIBS[2]) if e['類別'].startswith('自家')}  # 自家貼文是成績紀錄，看不懂也要留（12-26 有 2 篇被當「其他」剔掉）
    ans={c:'留' if c in own else v for c,v in ans.items()}
    out={c for c,v in ans.items() if v!='留'}
    for p in LIBS+[os.path.join(os.path.dirname(P),'真實留言.jsonl')]:
        L=rows(p); cut=[e for e in L if e['貼文代碼'] in out]
        if not cut: continue
        with open(BACK,'a',encoding='utf-8') as o: o.writelines(json.dumps({'原因':ans[e['貼文代碼']],'剔除日':day,'原本在':os.path.basename(p),'內容':e},ensure_ascii=False)+'\n' for e in cut)
        open(p,'w',encoding='utf-8').write(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in L if e['貼文代碼'] not in out))
    pool=os.path.join(os.path.dirname(P),'每日爆文池.jsonl'); L=rows(pool)
    if any(e.get('貼文代碼') in out for e in L):
        for e in L:
            if e.get('貼文代碼') in out: e['不收原因']='讀過意思後剔除：'+ans[e['貼文代碼']]
        open(pool,'w',encoding='utf-8').write(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in L))
    with open(SEEN,'a',encoding='utf-8') as o: o.writelines(json.dumps({'貼文代碼':c,'結果':v,'日期':day,**({'理由':why[c]} if why.get(c) else {})},ensure_ascii=False)+'\n' for c,v in ans.items())
    print(f'讀完 {len(ans)} 篇，剔除 {len(out)} 篇；還沒讀 {len(unread())} 篇')
def take(f,day):
    """讚 300 以上、10 字以上（有圖或影片的要 20 字，字太少多半要看圖才懂）、300 字以內、繁體中文、沒有政治刑案悲劇、廣告和電話、兩個庫都沒有的才收"""
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from 選文 import BLOCK
    new=json.load(open(f,encoding='utf-8'))
    if isinstance(new,list): new=json.loads(json.loads(new[0]['text'].split('\n\n(captured')[0]).rstrip('x'))  # javascript_tool 超過大小自動存的檔
    new=new.get('爆文',new); old=rows(P)+rows(RAW); have={e['貼文代碼'] for e in old+rows(SEEN)}; text={e['原文'][:40] for e in old}; n=0
    with open(RAW,'a',encoding='utf-8') as o:
        for c,x in new.items():
            t=x['原文'].strip()
            if c in have or t[:40] in text or (x.get('讚') or 0)<300 or len(t)<(10 if x['媒體']==19 else 20) or len(t)>300 or not re.search('[\u4e00-\u9fff]',t) or SKIP.search(t) or any(w in t for w in BLOCK): continue
            text.add(t[:40]); n+=1
            o.write(json.dumps({'貼文代碼':c,'作者':x['作者'],'讚數':x['讚'],'留言數':x.get('留言'),'轉分享':x.get('轉分享'),'媒體':x['媒體'],'原文':t,'關鍵字':x.get('關鍵字'),'蒐集日':day},ensure_ascii=False)+'\n')
    print(f'送進來 {len(new)}，收 {n}；知識庫 {len(rows(P))}＋原文庫 {len(rows(RAW))}＝{len(rows(P))+len(rows(RAW))}／10000；其中還沒讀過意思 {len(unread())} 篇，讀完才算數（爆文庫.py 待讀）')
def main():
    if sys.argv[1]=='收原文': return take(sys.argv[2],sys.argv[3])
    if sys.argv[1]=='讀完': return judged(sys.argv[2],sys.argv[3])
    if sys.argv[1]=='複看':
        keep={c for c,v in json.load(open(sys.argv[2],encoding='utf-8')).items() if v.startswith('留')}
        for e in (e for p in LIBS[:2] for e in rows(p) if e['貼文代碼'] in keep and e['蒐集日']==sys.argv[3]): print(show(e))
        return
    if sys.argv[1]=='串文清單':
        return print(' '.join(dict.fromkeys(f"{e['作者'].lstrip('@')}:{e['貼文代碼']}" for p in LIBS[:2] for e in rows(p) if e['蒐集日']==sys.argv[2])))
    if sys.argv[1]=='待讀':
        L=unread(); n=int(sys.argv[2]) if len(sys.argv)>2 else len(L)
        for e in L[:n]: print(show(e))
        return print(f'還沒讀 {len(L)} 篇，印出 {min(n,len(L))} 篇')
    if sys.argv[1]=='原文':
        new={e['貼文代碼'] for e in unread()}; hit=sorted((e for e in rows(RAW) if sys.argv[2] in e['原文'] and e['貼文代碼'] not in new),key=lambda e:-e['讚數']); n=int(sys.argv[3]) if len(sys.argv)>3 else 8
        for e in hit[:n]: print(json.dumps(e,ensure_ascii=False))
        return print(f'符合 {len(hit)}／共 {len(rows(RAW))}')
    side={'對照':'對照案例庫','留言':'真實留言'}.get(sys.argv[1])
    if side:
        k=sys.argv[2]; n=int(sys.argv[3]) if len(sys.argv)>3 else 8
        L=[json.loads(l) for l in open(os.path.join(os.path.dirname(P),side+'.jsonl'),encoding='utf-8') if l.strip()]
        key=('貼文代碼','題材','寫法') if side=='真實留言' else ('類別',)
        hit=[e for e in L if k in [e.get(x) for x in key]] or [e for e in L if k in (e.get('原文') or e.get('留言') or '')]
        for e in (sorted(today(hit),key=lambda e:(not e.get('文字能獨立'),not e.get('同作者爆文原文'))) if side=='對照案例庫' else today(hit))[:n]: print(json.dumps(e,ensure_ascii=False))
        print(f'符合 {len(hit)}／共 {len(L)}'); return
    L=[json.loads(l) for l in open(P,encoding='utf-8') if l.strip()]
    if sys.argv[1]=='檢查':
        bad=[(e.get('貼文代碼'),[k for k in MUST if not e.get(k)]) for e in L if any(not e.get(k) for k in MUST)]
        dup=[c for c,n in collections.Counter(e['貼文代碼'] for e in L).items() if n>1]
        print(f'共 {len(L)} 篇；有真實最高讚留言 {sum(bool(e.get("最高讚留言")) for e in L)}；有同作者沒爆對照 {sum(bool(e.get("同作者沒爆的文")) for e in L)}')
        print('讀者反應',collections.Counter(e['讀者反應'] for e in L).most_common()); print('題材',collections.Counter(e['題材'] for e in L).most_common()); print('寫法',collections.Counter(e['寫法'] for e in L).most_common())
        print('缺欄位',bad or '無','重複',dup or '無','還沒讀過意思',len(unread())); sys.exit(bool(bad or dup or unread()))
    k=sys.argv[2]; n=int(sys.argv[3]) if len(sys.argv)>3 else 8
    hit=[e for e in L if k in (e['貼文代碼'],e['題材'],e['寫法'],e['讀者反應'])] or [e for e in L if k in e['原文']]
    for e in today(hit)[:n]: print(json.dumps(e,ensure_ascii=False))
    if not hit and re.fullmatch(r'D[\w-]{10}',k): return print('這個代碼不在知識庫，不能當原型。'+('它在原文庫，要先照 S-15 標註搬進知識庫，或換一篇' if any(e['貼文代碼']==k for e in rows(RAW)) else '換一篇'))
    if not hit: print('找不到。題材：'+'、'.join(sorted({e['題材'] for e in L}))+'；寫法：'+'、'.join(sorted({e['寫法'] for e in L})))
if __name__=='__main__': main()
