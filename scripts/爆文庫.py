# 爆文知識庫的欄位檢查與查詢。
#   python3 -I scripts/爆文庫.py 檢查                 檢查欄位，印出篇數
#   python3 -I scripts/爆文庫.py 找 <題材、寫法或讀者反應> [篇數]   給寫手和評審找同題材的真爆文
#   python3 -I scripts/爆文庫.py 對照 <類別或原文字詞> [篇數]   對照案例庫：普通、低互動、小帳號爆文、自家低曝光、自家高曝光低互動、自家評審高分低曝光、自家表現好
#   python3 -I scripts/爆文庫.py 留言 <貼文代碼、題材或寫法> [則數]   真實留言（真人寫的，跟知識庫的「推測留言」分開）
#   python3 -I scripts/爆文庫.py 收原文 <檔案> <日期>    瀏覽器蒐集.js 的結果檔（工具自動存的那個檔直接給路徑就行），篩選去重加進 素材庫/爆文原文庫.jsonl（還沒標註的第二層）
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
rows=lambda p:[json.loads(l) for l in open(p,encoding='utf-8').read().split('\n') if l.strip()] if os.path.exists(p) else []
SKIP=re.compile(r'[\u3040-\u30ff\uac00-\ud7af]|[这们说买觉给让谁钱妈爱发现孩儿]|[嘅喺咗唔冇佢哋啲嗰]|過世|往生|癌|安樂死|自殺|性侵|家暴|撞死|罷免|選輸|選完|立委|議員|市長|總統|選舉|候選|沈伯洋|賴瑞隆|賴清德|蔣萬安|柯文哲|韓國瑜|盧秀燕|陳其邁|謝龍介|民進黨|國民黨|民眾黨|共產黨|綠營|藍營|中共|統戰|政治|政見|政府|政黨|市政|衛福|選務|前瞻|移工|殉職|抗議|死刑|闢謠|致死|害死|疫情|主委|小水滴|青鳥|開幕|下單|團購|抽獎|[Ll]ine ?[Ii][Dd]|09\d{2}[- ]?\d{3}[- ]?\d{3}|https?://')
def take(f,day):
    """讚 300 以上、10 字以上（有圖或影片的要 20 字，字太少多半要看圖才懂）、300 字以內、繁體中文、沒有政治刑案悲劇、廣告和電話、兩個庫都沒有的才收"""
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from 選文 import BLOCK
    new=json.load(open(f,encoding='utf-8'))
    if isinstance(new,list): new=json.loads(json.loads(new[0]['text'].split('\n\n(captured')[0]).rstrip('x'))  # javascript_tool 超過大小自動存的檔
    new=new.get('爆文',new); old=rows(P)+rows(RAW); have={e['貼文代碼'] for e in old}; text={e['原文'][:40] for e in old}; n=0
    with open(RAW,'a',encoding='utf-8') as o:
        for c,x in new.items():
            t=x['原文'].strip()
            if c in have or t[:40] in text or (x.get('讚') or 0)<300 or len(t)<(10 if x['媒體']==19 else 20) or len(t)>300 or not re.search('[\u4e00-\u9fff]',t) or SKIP.search(t) or any(w in t for w in BLOCK): continue
            text.add(t[:40]); n+=1
            o.write(json.dumps({'貼文代碼':c,'作者':x['作者'],'讚數':x['讚'],'留言數':x.get('留言'),'轉分享':x.get('轉分享'),'媒體':x['媒體'],'原文':t,'關鍵字':x.get('關鍵字'),'蒐集日':day},ensure_ascii=False)+'\n')
    print(f'送進來 {len(new)}，收 {n}；知識庫 {len(rows(P))}＋原文庫 {len(rows(RAW))}＝{len(rows(P))+len(rows(RAW))}／10000')
def main():
    if sys.argv[1]=='收原文': return take(sys.argv[2],sys.argv[3])
    if sys.argv[1]=='原文':
        hit=sorted((e for e in rows(RAW) if sys.argv[2] in e['原文']),key=lambda e:-e['讚數']); n=int(sys.argv[3]) if len(sys.argv)>3 else 8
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
        print('缺欄位',bad or '無','重複',dup or '無'); sys.exit(bool(bad or dup))
    k=sys.argv[2]; n=int(sys.argv[3]) if len(sys.argv)>3 else 8
    for e in today(e for e in L if k in (e['題材'],e['寫法'],e['讀者反應']))[:n]:
        print(json.dumps(e,ensure_ascii=False))
main()
