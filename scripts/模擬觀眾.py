# 模擬 500 位觀眾（J-19）。做法、及格線、限制見 紀錄/百人模擬.md
# 1. python3 -I scripts/模擬觀眾.py 建 <輸出目錄> <候選.json> <種子> [人數，預設 500]   候選.json：{"名稱":"主文\n[圖 絕對路徑]", ...}
# 2. 每 25 人開一個獨立助手（500 人＝20 個），第 b 個讀 scripts/prompts/模擬觀眾.md 和 <輸出目錄>/feed<b>.md，輸出 <輸出目錄>/out<b>.json
# 3. python3 -I scripts/模擬觀眾.py 算 <輸出目錄> [<另一批目錄> ...]   多批會取平均
import json,os,random,re,shutil,statistics,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOBS=['工廠作業員','護理師','超商店員','國小老師','工程師','業務','會計','家庭主婦','美髮師','外送員','公務員','設計師','餐飲內場','保險業務','自營小店老闆','行政助理','物流司機','牙助','房仲','倉管','待業中']
LIKES=['追劇','貓狗','棒球','動漫','美妝','育兒','股票','旅遊','咖啡','健身','手遊','韓團','做菜','汽機車','星座','迷因','烘焙','植物','登山','什麼都看一點']
FAMILY=['單身獨居','跟爸媽住','有伴侶沒結婚','已婚無小孩','已婚有幼兒','單親','跟室友住']
MOOD=['上班偷滑','睡前放空','通勤','無聊想找人聊','心情不好','等吃飯']
# 專案指示角色七的十種人；數字是比例，不是平均分（多數人本來就是快速滑過）
TYPE={'滑很快，一秒沒感覺就走':20,'題材跟自己生活有關就會看完':14,'對家常題材沒興趣':14,'容易心想「我也是」':10,'愛在留言區講話':8,'看到有趣的就傳給朋友':8,'討厭廣告，像在賣東西就滑走':8,'討厭 AI 文，太工整太剛好就滑走':6,'懷疑一切，常覺得是編的':6,'生活經驗或立場跟作者相反':6}
def person(r,i):
    lo,hi=r.choices([(16,19),(20,24),(25,34),(35,44),(45,54),(55,68)],[8,24,32,20,11,5])[0]; age=r.randint(lo,hi)
    job='學生' if age<20 else r.choice(['大學生','研究生']) if age<25 and r.random()<.4 else '退休' if age>61 else r.choice(JOBS)
    home=r.choice(['跟爸媽住','跟室友住']) if age<25 else r.choice(FAMILY if age<40 else FAMILY+['已婚小孩國中以上']*3)
    return f"{i+1:03}｜{age}歲{r.choice('男女')}｜{job}｜{home}｜喜歡{'、'.join(r.sample(LIKES,2))}｜{r.choices(list(TYPE),list(TYPE.values()))[0]}｜{r.choice(MOOD)}"
PER=25
def pairs(names):
    """新舊版配對：「W01-2舊」配「W01-2」或「W01-2v2」這種。配不到就停，不准默默略過（12-28：W11-3v2 配 W11-3舊 沒印新舊比，看不出差別的稿就排了）"""
    out=[]
    for o in names:
        if not o.endswith('舊'): continue
        new=[x for x in names if re.fullmatch(re.escape(o[:-1])+r'(v\d+)?',x)]
        if not new: sys.exit(f'「{o}」找不到對應的新版，候選名稱要取成「{o[:-1]}」或「{o[:-1]}v2」')
        out+=[(x,o) for x in new]
    return out
def build(out,cand,seed,n=500):
    n=int(n)
    r=random.Random(int(seed)); os.makedirs(out,exist_ok=True)
    items=json.load(open(f'{ROOT}/素材庫/校準題/校準題.json')); items={k:dict(v,t=v['t'].replace('{根}',ROOT)) for k,v in items.items()}
    pairs(list(json.load(open(cand))))
    items.update({'N_'+k:{'k':'N','t':t} for k,t in json.load(open(cand)).items()})
    names={}  # 圖改成中性檔名，助手才看不出哪張是我們的
    def hide(m):
        p=m.group(0)
        if p not in names: names[p]=f'{os.path.abspath(out)}/{r.randrange(10**6):06}'+os.path.splitext(p)[1]; shutil.copy(p,names[p])
        return names[p]
    for v in items.values(): v['t']=re.sub(r'/[^\s\]，；]+\.(?:jpg|png)',hide,v['t'])
    people=[person(r,i) for i in range(n)]; key={}
    for b in range(n//PER):
        order=list(items); r.shuffle(order); key[b]={f'{i+1:02}':x for i,x in enumerate(order)}
        s=f'# 這 {PER} 個人各自在滑 Threads\n'+'\n'.join(people[b*PER:b*PER+PER])+f'\n\n# 他們會依序滑到這 {len(order)} 則（作者都是沒聽過的小帳號）\n'
        s+=''.join(f'\n## {i+1:02}\n{items[x]["t"]}\n' for i,x in enumerate(order)); open(f'{out}/feed{b}.md','w').write(s)
    json.dump({'key':key,'kind':{x:items[x]['k'] for x in items},'n':n},open(out.rstrip('/')+'_答案勿給助手.json','w'),ensure_ascii=False)
def score(out):
    a=json.load(open(out.rstrip('/')+'_答案勿給助手.json')); a['分組']=[]; S={x:{'停':0,'讚':0,'留言':0,'轉':0,'句':[],'反感':[]} for x in a['kind']}; n=0
    for b in range(len(a['key'])):
        g={}; a['分組'].append(g)  # 每個助手那 25 人給每篇的分數，新舊版比較用
        for p in json.load(open(f'{out}/out{b}.json')):
            n+=1; K=a['key'][str(b)]; p={'stop':[],'like':[],'comment':{},'share':{},'bad':{},**p}  # 沒有的欄位有人會整個省略
            wrong=[i for f in ('stop','like','comment','share','bad') for i in p.get(f,()) if i not in K]
            if wrong: print(f'{out}/out{b} 第 {p["p"]} 人寫了不存在的題號 {wrong}，略過'); p={f:({i:t for i,t in p.get(f,{}).items() if i in K} if f in ('comment','share','bad') else [i for i in p[f] if i in K]) for f in ('stop','like','comment','share','bad')}
            for i in p['stop']: S[K[i]]['停']+=1
            for i in p['like']: S[K[i]]['讚']+=1; g[K[i]]=g.get(K[i],0)+1
            for i,t in p['comment'].items(): S[K[i]]['留言']+=1; S[K[i]]['句'].append(t)
            for i in p['share']: S[K[i]]['轉']+=1; g[K[i]]=g.get(K[i],0)+3
            for i,t in p.get('bad',{}).items(): S[K[i]]['反感'].append('→'.join(t) if isinstance(t,list) else t)
    assert n==a['n'],f'{out} 只有 {n} 人'
    for v in S.values(): v['總']=100*(v['讚']+3*v['轉'])/n  # 每 100 人。只算讚和轉：56 篇舊文回測，模擬留言和停留跟實際瀏覽關係弱（J-23，紀錄/回測_12-25.md）
    return a['kind'],S,a['分組']
def report(dirs):
    R=[score(d) for d in dirs]; kind={k:v for x,_,_ in R for k,v in x.items()}
    avg={x:[s[x]['總'] for _,s,_ in R if x in s] for x in kind}; m={x:sum(v)/len(v) for x,v in avg.items()}
    H=[m[x] for x in kind if kind[x]=='H']; L=[m[x] for x in kind if kind[x]=='L']
    auc=sum((h>l)+.5*(h==l) for h in H for l in L)/(len(H)*len(L))
    old=statistics.median(H); mid=max(1.5*old,10); top=max(L)  # 及格線＝同一場 12 篇真爆文中位數的 1.5 倍（12-30 改：32 篇已發純文字，低於 1.5 倍的 6 篇有 4 篇不到 100 瀏覽，1.5 倍以上 26 篇只有 1 篇；紀錄/文案水準檢視_2026-12-30.md）。最低 10 分：同場好稿一多，真爆文會被擠到 1.5–3 分、線跟著掉（s42、s45），以前十場的線都在 10.2 以上。舊線＝中位數本身
    print(f'分辨力 {auc:.2f}（0.5＝亂猜；低於 0.70 這批作廢重跑）　及格線（真爆文中位的 1.5 倍，最低 10）{mid:.1f}　真沒流量文最高 {top:.0f}（影片稿要兩個都過）　舊線（真爆文中位）{old:.1f}，只供對照')
    for x in sorted((x for x in kind if kind[x]=='N'),key=lambda x:-m[x]):
        s=[r[x] for _,r,_ in R if x in r]; w='過' if m[x]>=mid else '重改'
        print(f"{w}　{x[2:]}　{m[x]:.0f} {[round(y) for y in avg[x]]}　舊線{'過' if m[x]>=old else '沒過'}　停{sum(v['停'] for v in s)} 讚{sum(v['讚'] for v in s)} 留{sum(v['留言'] for v in s)} 轉{sum(v['轉'] for v in s)}　{' / '.join(t for v in s for t in v['句'])[:100]}")
        bad=[t for v in s for t in v['反感']]
        if bad: print(f"　　反感 {len(bad)}：{'｜'.join(bad[:4])}")
    only=[x[2:] for x in kind if kind[x]=='N' and old<=m[x]<mid]; print('擦線（只過舊線）：'+('、'.join(only) or '無')+'　（不發，換題材）')
    # 候選名稱是「某篇」（或「某篇v2」）和「某篇舊」時，直接比新舊（同一批人兩版都看過）
    for x,o in pairs(list(kind)):
        d=[4*(g.get(x,0)-g.get(o,0)) for k,_,G in R if x in k and o in k for g in G]; e=statistics.stdev(d)/len(d)**.5; v=statistics.mean(d)
        print(f"新舊比　{x[2:]}　新 {m[x]:.0f}、舊 {m[o]:.0f}，差 {v:+.1f}（誤差 ±{2*e:.1f}）　{'新版真的比較好' if v>2*e else '新版比較差，用舊版或丟掉' if v<-2*e else '看不出差別，不能說改好了，不准排'}")
if __name__=='__main__':
    build(*sys.argv[2:6]) if sys.argv[1]=='建' else report(sys.argv[2:])
