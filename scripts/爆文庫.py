# 爆文知識庫的欄位檢查與查詢。
#   python3 -I scripts/爆文庫.py 檢查                 檢查欄位，印出篇數
#   python3 -I scripts/爆文庫.py 找 <題材、寫法或讀者反應> [篇數]   給寫手和評審找同題材的真爆文
#   python3 -I scripts/爆文庫.py 對照 <類別或原文字詞> [篇數]   對照案例庫：普通、低互動、小帳號爆文、自家低曝光、自家高曝光低互動、自家評審高分低曝光、自家表現好
#   python3 -I scripts/爆文庫.py 留言 <貼文代碼、題材或寫法> [則數]   真實留言（真人寫的，跟知識庫的「推測留言」分開）
#   python3 -I scripts/爆文庫.py 收原文 <檔案> <日期>    瀏覽器蒐集.js 的結果檔（工具自動存的那個檔直接給路徑就行），篩選去重加進 素材庫/爆文原文庫.jsonl（還沒標註的第二層）
#   python3 -I scripts/爆文庫.py 待讀 [篇數]             印出還沒有人讀過意思的貼文作者和全文（知識庫、原文庫、對照案例庫）
#   python3 -I scripts/爆文庫.py 串文清單 <日期>      那天收的「作者:代碼」，給 雲端蒐集.js 看串文 用
#   python3 -I scripts/爆文庫.py 讀完 <檔案> <日期>      檔案是 {"貼文代碼":"留"、"留：理由"（作者串文有招攬、連結、政治字眼的一定要寫理由，不然不給存） 或 "政治"／"刑案"／"死亡或失蹤"／"重病"／"廣告"／"自拍露臉"／"成人"／"醫療偏方"／"其他"}（自拍露臉＝重點是看本人的臉或身材；醫療偏方＝沒根據的治病、瘦身、養生說法；廣告＝廣告、業配、抽獎、接案、店家推銷、活動宣傳、叫人追蹤或湊讚；政治含政治人物和政府機關發的日常文），每篇都要自己讀過才寫；不是「留」的從庫裡拿掉，全文和原因存到 BACK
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
def asks(day):
    """那天看過的作者自己串文裡，有招攬、連結或政治字眼的貼文：代碼→那幾句。要留就得寫理由（重驗結果_第八次_2027-01-01.md：「歡迎諮詢」有抓到，讀的人還是填留）"""
    return {c:h for c,v in threads(day).items() if (h:=[x for x in v if SELL.search(x)])}
def threads(day):
    import glob
    return {c:v for g in sorted(glob.glob(os.path.join(os.path.dirname(os.path.dirname(P)),'紀錄','讀意思',day+'_串文*.json'))) for c,v in json.load(open(g,encoding='utf-8')).get('串文',{}).items()}
def judged(f,day):
    ans=json.load(open(f,encoding='utf-8')); why={c:v[2:].strip() for c,v in ans.items() if v.startswith('留：')}; ans={c:'留' if c in why else v for c,v in ans.items()}; have={e['貼文代碼'] for p in LIBS for e in rows(p)}
    bad=[c for c,v in ans.items() if v not in ('留',)+WHY or c not in have]
    if bad: sys.exit(f'沒有存：這些代碼不在庫裡，或原因不是 留／{"／".join(WHY)}：{bad}')
    miss=sorted({e['貼文代碼'] for p in LIBS[:2] for e in rows(p) if e['蒐集日']==day}&{c for c,v in ans.items() if v=='留'}-set(threads(day)))
    if miss: sys.exit(f'沒有存：這 {len(miss)} 篇還沒看作者自己的串文，先跑 雲端蒐集.js 看串文：{miss[:10]}')
    lack={c:h for c,h in asks(day).items() if ans.get(c)=='留' and not why.get(c)}
    if lack: sys.exit('沒有存：這幾篇作者在自己串文裡寫了像招攬、連結或政治的話。是就填「廣告」或「政治」，不是就填「留：為什麼不算」，拿不準就剔除：\n'+'\n'.join(f'{c}　'+' ◆ '.join(x.replace('\n',' ')[:150] for x in h[:4]) for c,h in lack.items()))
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
    if sys.argv[1]=='串文清單':
        return print(' '.join(dict.fromkeys(f"{e['作者'].lstrip('@')}:{e['貼文代碼']}" for p in LIBS[:2] for e in rows(p) if e['蒐集日']==sys.argv[2])))
    if sys.argv[1]=='待讀':
        L=unread(); n=int(sys.argv[2]) if len(sys.argv)>2 else len(L)
        for e in L[:n]: print(e['貼文代碼'],'|',e.get('作者'),'|',e['原文'].replace('\n','/'))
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
    hit=[e for e in L if k in (e['題材'],e['寫法'],e['讀者反應'])] or [e for e in L if k in e['原文']]
    for e in today(hit)[:n]: print(json.dumps(e,ensure_ascii=False))
    if not hit: print('找不到。題材：'+'、'.join(sorted({e['題材'] for e in L}))+'；寫法：'+'、'.join(sorted({e['寫法'] for e in L})))
if __name__=='__main__': main()
