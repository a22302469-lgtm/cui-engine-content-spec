# 每天查 12 個崗位有沒有交出東西、有沒有交到下一個人手上，順便列每日品質表。只看檔案裡的實際內容，不看誰說做完了。
# 用法：python3 -I 營運制度/崗位檢查.py [日期 YYYY-MM-DD]     寫 紀錄/崗位日報/<日期>.md；有 🔴 結束碼 1
#   不給日期：台北 11:53 後查今天，之前查昨天（10:23 例行要跑完才有東西可查）。10:23 收尾時請給當天日期。
# 用法二：python3 -I 營運制度/崗位檢查.py 題目 <批>     派寫手以前先跑，只看 題目.json；有 🔴 就先補好再派（12-28 派 12-29 批時漏了心理學角色，稿寫完才發現）
# 用法三：python3 -I 營運制度/崗位檢查.py 六題 <批> <六題檔名，不含 .json>   寫手存好六題、動筆以前跑，✅ 才准寫
# 用法四：python3 -I 營運制度/崗位檢查.py 同日 <發文日>   排進 M 以前跑，查四個主力帳號當天有沒有撞題
# D＝檢查的日子，N＝隔天（10:23 寫的是隔天的稿）。🔴＝沒交；🟡＝沒達標但有寫原因，或上線前的舊稿。
# 每日檢討紀錄.md 的「## D」那段要有這幾行，行首字固定：爆文：／策略：／真實留言：／依數據改：／M 四項：／少發：／時事：／海巡：（少發、時事沒有就寫「無」）
import json,os,re,sys,glob,tarfile,statistics,subprocess,importlib.util,datetime as dt
H=os.path.dirname(os.path.abspath(__file__)); B=os.path.dirname(H); L=os.path.join(B,'紀錄'); TPE=dt.timezone(dt.timedelta(hours=8))
S=os.path.join(os.environ.get('CUI_ROOT','/mnt/project-files'),'governance/營運制度')
MAIN={'@threadsengine01':'CE','@kp888168':'KP','@hange440':'柚子','@yingwei.security':'YI'}
read=lambda p:open(p,encoding='utf-8').read() if os.path.exists(p) else ''
js=lambda p,d:json.loads(read(p) or json.dumps(d))
rows_=lambda n:[json.loads(l) for l in read(os.path.join(B,'素材庫',n)).split('\n') if l.strip()]
_s=importlib.util.spec_from_file_location('full',os.path.join(B,'scripts/全程紀錄.py')); full=importlib.util.module_from_spec(_s); _s.loader.exec_module(full)
_s=importlib.util.spec_from_file_location('tui',os.path.join(B,'scripts/退稿.py')); tui=importlib.util.module_from_spec(_s); _s.loader.exec_module(tui)
_s=importlib.util.spec_from_file_location('lib',os.path.join(B,'scripts/爆文庫.py')); lib=importlib.util.module_from_spec(_s); _s.loader.exec_module(lib)
OLD=('2026-12-26至28','2026-12-27至28補','2026-12-27至27補','2026-12-26時事寒流')  # 12-26 重驗前做的，重驗結果已經判過，下面新加的欄位不回頭查
KB=lambda:{e['貼文代碼'] for e in rows_('爆文知識庫.jsonl')}
def topics(f):
    """題目.json 本身合不合格：派寫手以前（用法二）和每天檢查用同一套"""
    t=js(f'{L}/評分原始/{f}/題目.json',[]); psy=js(os.path.join(B,'scripts/prompts/心理學角色.json'),{})
    if not t: return [f'{f} 沒有題目.json']
    bad=[x['寫手'] for x in t if x.get('原型代碼') not in KB()] if f[:10]>='2027-01-04' else []
    return ([f"{f} 派的原型代碼不在知識庫：{'、'.join(bad)}"] if bad else [])+([f'{f} 有人的六題和別人一字不差'] if len({x.get('六題') for x in t})<len(t) else [])+([] if any(k in x.get('角色','') for x in t for k in psy) else [f'{f} 沒有心理學角色'])
def grades(f):
    t=js(f'{L}/評分原始/{f}/題目.json',[])
    return ([f'{f} 題目沒寫等級'] if any(x.get('等級') not in list('SABCD') for x in t) else [])+([f'{f} 策略全部填無'] if t and all((x.get('策略') or '無').startswith('無') for x in t) else [])
def batch(f,N):
    """一批稿的紀錄夠不夠讓別人重查：等級、策略、想過的梗、評審合計分辨力（重驗結果_2026-12-26.md 第 5、6、9 站）"""
    d=f'{L}/評分原始/{f}'; t=js(f'{d}/題目.json',[]); out=grades(f)
    few=[x['寫手'] for x in t if len(js(f"{d}/梗/{x['寫手']}.json",[]))<30]
    if few: out.append(f"{f} 想過的梗沒存滿 30 個：{'、'.join(few)}")
    return out
def topic(f):
    """一批的題目：題目.json 加上之後另存的 題目_第二輪.json 等（題目檔存好就不准再改，要加題就另存）"""
    return {x['寫手']:x for g in sorted(glob.glob(f'{L}/評分原始/{f}/題目*.json')) for x in js(g,[])}
def drafts_of(f): return {x['id']:x for g in sorted(glob.glob(f'{L}/評分原始/{f}/寫手/*.json')) for x in js(g,[]) if isinstance(x,dict) and 'id' in x}
def sixq(f):
    """一篇一份的六題：<批>/六題/<和寫手檔同名>.json，寫手挑好梗、動筆前先存（重驗結果_第七次_2026-12-31.md 第 5 站）"""
    return {x['id']:x for g in sorted(glob.glob(f'{L}/評分原始/{f}/六題/*.json')) for x in js(g,[]) if isinstance(x,dict) and 'id' in x}
base=lambda i:re.sub(r'(?<=\d)v\d+$','',i)   # W04-3v2 是 W04-3 的改稿，故事一樣，六題用原稿那份
def same6(Q):
    """六題一篇一份：整份一樣，或五格裡有三格一字不差，就是照抄"""
    part={i:{words(x) for x in q.split('｜') if words(x)} for i,q in Q.items() if q}; k=sorted(part)
    return [f'{a} 和 {b}' for n,a in enumerate(k) for b in k[n+1:] if len(part[a]&part[b])>=3]
def proto_ok(f,n):
    """寫手存好六題、動筆以前跑：每份六題的原型代碼都要查得到，才准寫；通過就留一份有時間的紀錄（第九次驗收：原型是稿子排好之後才補進知識庫的）"""
    q=js(f'{L}/評分原始/{f}/六題/{n}.json',[]); kb=KB(); bad=[f"{x.get('id')}：{x.get('原型代碼')}" for x in q if x.get('原型代碼') not in kb]
    if not q: return [f'沒有 六題/{n}.json']
    p=f'{L}/評分原始/{f}/六題核對/{n}.json'
    if not bad and not os.path.exists(p): os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w',encoding='utf-8').write(json.dumps({x['id']:x['原型代碼'] for x in q},ensure_ascii=False))
    return bad
def same_day(N,P):
    """W-18：同一天四個主力帳號的稿要有人並排看過，梗一樣就換稿，不是錯開時間（第九次驗收：兩篇都是說謊被手機拆穿）。紀錄/送終審/同日比對/<日期>.json：{"稿":{"帳號 時段":"全文"},"撞":[["哪篇","哪篇","哪裡一樣"]]}"""
    d=js(f'{L}/送終審/同日比對/{N}.json',None); main=[p for p in P if p['帳號'] in MAIN or p['帳號'] in MAIN.values()]
    if d is None: return [f'{N} 沒有同日比對']
    seen={words(t) for t in d.get('稿',{}).values()}; text=re.split(r'^## ',read(f'{L}/送終審/{N}.md'),flags=re.M); out=['撞題：'+' ╱ '.join(x) for x in d.get('撞',[])]+[f"{p['帳號']} {p['預定'][-5:]} 沒比過" for p in main if words(p['主文']) not in seen]
    for n,a in enumerate(main):
        for b in main[n+1:]:
            if a['帳號']==b['帳號'] and a['原型'] and a['原型']==b['原型'] and not any('同原型：' in x for x in text if b['M編號'] in x.split('\n')[0] or a['M編號'] in x.split('\n')[0]): out.append(f"{a['帳號']} {a['預定'][-5:]} 和 {b['預定'][-5:]} 同一天同一個原型，沒寫「同原型：」原因")
    return out
def late_topic(f):
    """題目、六題要比同一輪的稿早存。只在寫稿的資料夾準，複製過的檔時間會變"""
    A=f'{L}/評分原始/{f}'; out=[]; at=os.path.getmtime
    for q in sorted(glob.glob(f'{A}/六題/*.json')) if f>'2027-01-02' else []:  # 1/2 批的加派差 0.04～0.09 秒，正常的差 6 秒以上
        n=os.path.basename(q); z=f"{A}/八選三/{n.replace('_第一輪','')}"
        if os.path.exists(z) and at(z)-at(q)<3: out.append(f'{n} 的六題和 8 篇完整稿同時存，看不出先答題才動筆')
    for z in sorted(glob.glob(f'{A}/八選三/*.json')) if f[:10]>='2027-01-04' else []:
        n=os.path.basename(z); G=[g for g in (f'{A}/六題核對/{n}',f"{A}/六題核對/{n[:-5]}_第一輪.json") if os.path.exists(g)]
        if not G: out.append(f'{n} 動筆前沒跑六題核對')
        elif at(G[0])>at(z): out.append(f'{n} 的六題核對比 8 篇完整稿晚')
    for w in sorted(glob.glob(f'{A}/寫手/*.json')):
        n=os.path.basename(w); six=f'{A}/六題/{n}'; r=re.search(r'_(第.輪)\.json$',n); who=n.split('.')[0].split('_')[0]
        T=[g for g in glob.glob(f'{A}/題目*.json') if who in {x['寫手'] for x in js(g,[])} and (os.path.basename(g)=='題目.json' or not re.search('第.輪',g) or r and r[1] in g)]
        out+=[f'{os.path.basename(g)} 比 {n} 晚存' for g in T+([six] if os.path.exists(six) else []) if at(g)>at(w)]
    return out
def critics(f):
    """每篇稿有幾位互批寫了毛病和改法"""
    n={}
    for g in glob.glob(f'{L}/評分原始/{f}/互批*/*編號對照*.json'):
        no=js(g,{})
        for c in glob.glob(os.path.dirname(g)+'/C*.json'):
            for k,v in js(c,{}).get('每篇',{}).items():
                if v.get('毛病') and v.get('改法'): n[no.get(k)]=n.get(no.get(k),0)+1
    return n
def flow(f):
    """排進 M 以前：初稿全部小測過、每篇 2 位互批、沒過的都有重寫（驗收表第 7 站，重驗結果_第六次_2026-12-30.md）"""
    W=drafts_of(f); res={}
    for g in sorted(glob.glob(f'{L}/評分原始/{f}/小測/*_結果.txt')): res.update({i:a for a,i in re.findall(r'^(過|重改)　(\S+)　',read(g),re.M)})
    pair=[set(re.findall(r'"N_([^"]+)"',read(g))) for g in glob.glob(f'{L}/評分原始/{f}/小測/*_答案勿給助手.json')+glob.glob(f'{L}/評分原始/{f}/模擬/*_答案勿給助手.json')]
    alone=[i for i in W if base(i)!=i and not any(i in s and s&{base(i),i+'舊',base(i)+'舊'} for s in pair)]
    n=critics(f); redo=set(); late={i for g in glob.glob(f'{L}/評分原始/{f}/寫手/*第*輪.json') for i in (x['id'] for x in js(g,[]))}
    for x in W.values(): v=x.get('重寫自') or []; redo|={v} if isinstance(v,str) else set(v)
    why=js(f'{L}/評分原始/{f}/不再重寫.json',{}); lack=lambda t,q:[f"{f} {t} {len(q)} 篇：{'、'.join(sorted(q))}"] if q else []
    return ([] if W else [f'{f} 沒有寫手檔'])+lack('沒小測',[i for i in W if i not in res])+lack('互批不到 2 位',[i for i in W if n.get(i,0)<2])+lack('第一輪沒過又沒重寫（重寫稿要填「重寫自」）',[i for i in W if res.get(i)=='重改' and i not in redo and i not in late])+lack('改稿沒有和舊版同場比',alone)+lack('第二輪以後沒過，沒重寫也沒寫原因（不再重寫.json）',[i for i in late if res.get(i)=='重改' and i not in redo and not why.get(i)])
def origin(P,fs,N):
    """要發的每一篇，不管新寫或備稿，原本那一批都要先有六題、有 2 位互批"""
    out=[]; text=read(f'{L}/送終審/{N}.md'); out+=[x+' 六題照抄' for x in same6({f"{p['帳號']} {p['備註'].split('，')[0]}":p['六題'] or '' for p in P})]
    for p in P:
        part=next((x for x in re.split(r'^## ',text,flags=re.M) if p['M編號'] in x.split('\n')[0]),''); m=re.search(r'^來源批：(\S+)',part,re.M); i=p['備註'].split('，')[0]; name=f"{p['帳號']} {p['預定'][-5:]} {i}"
        if any(i in read(f'{L}/評分原始/{g}/改字稿.json') and i not in drafts_of(g) for g in ([m[1]] if m else fs)): i=base(i)  # 擋稿只擋一個詞、改字後存在 改字稿.json 的，六題和互批看原稿
        F=[m[1]] if m else fs; f=next((f for f in F if i in drafts_of(f)),None)
        if not f: out.append(f'{name} 在 {"、".join(F)} 找不到寫手檔（備稿要寫「來源批：」）'); continue
        if f>='2027-01-02' or N>='2027-01-03':  # 1/3 起連舊批的備稿也要一篇一份（重驗結果_第八次_2027-01-01.md 第 5 站）
            q=sixq(f).get(i) or sixq(f).get(base(i)) or {}
            if words(q.get('六題',''))!=words(p['六題'] or '') or not q: out.append(f'{name} 送終審的六題，和動筆前存在 六題/ 的那份不同或沒有')
            elif N>='2027-01-04' and q.get('原型代碼')!=p['原型']: out.append(f'{name} 送終審的原型和動筆前六題寫的不同')
        elif not topic(f).get(i.split('-')[0],{}).get('六題') and not topic(f).get(i,{}).get('六題'): out.append(f'{name} 動筆前沒答六題')
        if critics(f).get(i,0)<2: out.append(f'{name} 沒有 2 位互批')
    return out
def source(P,fs,N):
    """送終審寫的原型，要和寫手檔真正用的、題目.json 派的一樣；不一樣就要在那一段寫「原型改了」和原因。不是寫手寫的稿（臨時換題）也要先補題目.json。有圖的稿，看意思要連圖上的字一起看（重驗結果_2026-12-28.md 第 5 站、漏洞 1）"""
    out=[]; T={}; W={}; seen={}
    for f in fs:
        T.update(topic(f)); W.update(drafts_of(f))
    for g in glob.glob(f'{L}/評分原始/*/看意思*.json'): seen.update({words(v['看過的文字']):v for v in js(g,{}).values() if isinstance(v,dict) and v.get('看過的文字')})
    text=read(f'{L}/送終審/{N}.md'); T0,W0=T,W
    for p in P:
        part=next((x for x in re.split(r'^## ',text,flags=re.M) if p['M編號'] in x.split('\n')[0]),''); name=f"{p['帳號']} {p['預定'][-5:]}"
        if m:=re.search(r'^來源批：(\S+)',part,re.M): T,W=topic(m[1]),drafts_of(m[1])
        else: T,W=T0,W0
        i=re.match(r'([A-Z]\d+加?)-[A-Z]?\d',p['備註']); img=re.search(r'^圖：(.*)$',part,re.M)
        if img and not img[1].startswith('無') and not (seen.get(words(p['主文'])) or {}).get('圖上的字','').strip(): out.append(f'{name} 看意思沒看圖上的字')
        if i and i[0] in W:
            used=set(re.findall(r'(?<![\w-])D[\w-]{10}(?![\w-])',W[i[0]].get('proto','')))
            if (p['原型'] not in used or T.get(i[1],{}).get('原型代碼')!=p['原型']) and '原型改了' not in part: out.append(f'{name} 原型和寫手檔或題目不同，沒寫「原型改了」')
        elif p['備註'].split('，')[0] not in T: out.append(f'{name} 這批沒有寫手檔也沒有題目，換題要先補題目.json')
    return out
def spread(N,P):
    """主角與題材類看實際排上去的稿：同帳號 4 天內同一種主角最多一半；長輩、監視器類各最多當天三成"""
    tag={}
    for k in range(4):
        day=str(dt.date.fromisoformat(N)-dt.timedelta(days=k))
        for part in re.split(r'^## ',read(f'{L}/送終審/{day}.md'),flags=re.M)[1:]:
            i=re.search(r'M id：(\S+)',part.split('\n')[0]); m=re.search(r'^主角：(\S+?)｜類：(長輩|監視器|其他)',part,re.M)
            if i and m and not part.startswith('已撤'): tag[i[1]]=(day,part.split()[0],m[1],m[2])
    out=[f"{p['帳號']} {p['預定'][-5:]} 沒寫「主角：」" for p in P if p['帳號'] in MAIN and p['M編號'] not in tag]
    for a in MAIN.values():
        T=[v[2] for v in tag.values() if v[1]==a]
        out+=[f'{a} 4 天 {len(T)} 篇，{x} 當主角 {T.count(x)} 篇' for x in set(T) if len(T)>=4 and T.count(x)*2>len(T)]
    T=[v[3] for v in tag.values() if v[0]==N and v[1] in MAIN.values()]
    return out+[f'{N} {x}類 {T.count(x)}／{len(T)} 篇，超過三成' for x in ('長輩','監視器') if T.count(x)>1 and T.count(x)>.3*len(T)]
def diary(D):
    """當天檢討紀錄那段，整理成 {行首: 內容}"""
    t=''.join(p for p in re.split(r'^(?=## )',read(os.path.join(B,'每日檢討紀錄.md')),flags=re.M) if p.startswith(f'## {D}'))
    return {k:v.strip() for k,v in re.findall(r'^[-\s*]*(爆文|策略|真實留言|依數據改|M 四項|少發|時事|海巡|退稿)：(.*)$',t,re.M)}
words=lambda t:re.sub(r'\W','',t.replace('\\n',''))
def raw(P,word):
    """哪幾篇找不到評審或模擬的原始檔。照文字找，不看資料夾名字（稿會改排到別天、用舊批次的備用）：
    同一個資料夾裡要有主文，而且評審 ≥10 份分數、模擬 ≥20 份作答（每份 25 人，共 500 人）。12-25至28 那批壓縮成一包、沒存全文，用稿子代號找"""
    A=f'{L}/評分原始'; t=[]
    for f in {os.path.dirname(x) for x in glob.glob(f'{A}/**/'+('分數_*.json' if word=='評審' else 'out*.json'),recursive=True)}:
        if len(glob.glob(f+('/分數_*.json' if word=='評審' else '/out*.json')))>=(10 if word=='評審' else 20): t.append(words(''.join(read(x) for x in glob.glob(f'{f}/*.json')+glob.glob(f'{f}/*.md'))))
    old=''
    if os.path.exists(f'{A}/2026-12-25至28/原始分數.tar.xz'):
        with tarfile.open(f'{A}/2026-12-25至28/原始分數.tar.xz') as z: old=''.join(z.extractfile(m).read().decode('utf-8','ignore') for m in z if m.isfile() and word in m.name)
    def saved(p):
        s=[words(l) for l in p['主文'].split('\n') if words(l)]; c=p['代號']  # 評完只改一兩個錯字的，八成以上的行一樣就算
        return any(sum(l in x for l in s)>=.8*len(s) for x in t) or bool(re.fullmatch('[A-Z]{1,2}-[A-Z]{1,2}',c) and re.search(f'(?<![A-Z]){c}(?![A-Z])',old))
    return [p for p in P if not saved(p)]
def check(D):
    N=str(dt.date.fromisoformat(D)+dt.timedelta(days=1)); Y=str(dt.date.fromisoformat(D)-dt.timedelta(days=1)); d=diary(D); out=[]
    add=lambda job,c,t:out.append((job,c,t))
    pool=rows_('每日爆文池.jsonl'); kb=rows_('爆文知識庫.jsonl'); code={e['貼文代碼'] for e in kb}
    n=sum(e['蒐集日']==D for e in pool); add('爆文研究','✅' if n>=40 else '🟡' if n>=20 or d.get('爆文') else '🔴',f'今天蒐集 {n} 篇（目標 40）'+(f"；{d['爆文']}" if n<40 and d.get('爆文') else ''))
    raw_=rows_('爆文原文庫.jsonl'); read_={e['貼文代碼'] for e in rows_('讀意思紀錄.jsonl') if e['結果']=='留'}; old_={e['貼文代碼'] for e in raw_+kb if e['蒐集日']<D}; n=len({e['貼文代碼'] for e in raw_+kb if e['蒐集日']==D}&read_-old_); T=len(({e['貼文代碼'] for e in raw_}|code)&read_); add('爆文研究','✅' if n>=200 or T>=10000 else '🟡' if n else '🔴',f'爆文合計 {T}／10000（Josh 12-25 03:17），今天知識庫＋原文庫加 {n} 篇（每天至少 200，同一篇只算一次）；只算有人讀過意思的')
    n=len(({e['貼文代碼'] for e in raw_+rows_('對照案例庫.jsonl')}|code)-read_); add('知識庫管理','🔴' if n else '✅',f'還沒有人讀過意思的貼文 {n} 篇（字表擋不到政治暗語和悲劇，讀完才算數）')
    if D>'2026-12-30':
        seen={c for g in glob.glob(f'{L}/讀意思/{D}_串文*.json') for c in js(g,{}).get('串文',{})}; n=len({e['貼文代碼'] for e in raw_+kb if e['蒐集日']==D}&read_-old_-seen); add('知識庫管理','🔴' if n else '✅',f'今天收的貼文，沒看作者自己串文的 {n} 篇（賣東西的連結多半在串文）')
    if D>='2027-01-01':
        ok={e['貼文代碼'] for e in rows_('讀意思紀錄.jsonl') if e.get('理由')}; n=sorted(({e['貼文代碼'] for e in raw_+kb if e['蒐集日']==D}&read_-old_&set(lib.asks(D)))-ok); add('知識庫管理','🔴' if n else '✅',f'主文、作者串文或作者介紹有招攬、連結或政治字眼，留下卻沒寫理由的 {len(n)} 篇'+(f"：{'、'.join(n[:8])}" if n else ''))
    if D>='2027-01-03':
        n=sorted(({e['貼文代碼'] for e in raw_+kb if e['蒐集日']==D}&read_-old_)-set(lib.second(D))); add('知識庫管理','🔴' if n else '✅',f'今天留下的貼文，第二個人沒看過的 {len(n)} 篇')
    W=str(dt.date.fromisoformat(D)-dt.timedelta(days=6)); n=sum(W<=e['蒐集日']<=D and e.get('語言','中文')!='中文' for e in kb); add('爆文研究','✅' if n>=5 else '🔴',f'近 7 天外語爆文進知識庫 {n} 篇（至少 5，Josh 12-20）')
    n=sum(W<=e['蒐集日']<=D for e in rows_('導購範例庫.jsonl')); add('爆文研究','✅' if n>=5 else '🔴',f'近 7 天導購成功範例 {n} 篇（至少 5，S-19）')
    n=sum(r['date']==D for r in js(os.path.join(B,'策略資料收件紀錄.json'),{'records':[]})['records']); add('策略研究','✅' if n else '🟡' if d.get('策略') else '🔴',f'今天新增策略 {n} 條'+(f"；{d['策略']}" if not n and d.get('策略') else ''))
    left=[e for e in pool if e['蒐集日']<=D and e.get('貼文代碼') not in code and not e.get('不收原因')]; add('知識庫管理','🔴' if left else '✅',f'爆文池還有 {len(left)} 篇沒進知識庫也沒寫不收原因')
    side=rows_('對照案例庫.jsonl'); sc={e['貼文代碼'] for e in side}; led=js(f'{L}/發文履歷.json',{})
    miss=[i for i,e in led.items() if e['account'] in MAIN and e['published_at'][:10]>='2026-12-24' and re.match('爆了|文章問題',e.get('判定') or '') and i not in sc]; add('知識庫管理','🔴' if miss else '✅',f'自家表現好或差的貼文有 {len(miss)} 篇沒收進對照案例')
    P=[p for p in full.drafts() if p['預定'].startswith(N)]; new=[p for p in P if p['原型'] or N>'2026-12-28' or not (p['六題'] or '').endswith('（補填）')]  # 只有 12-28 以前、連原型都沒有的舊稿才放寬；之後寫「補填」也照新稿查
    bad=[p for p in new if not(p['六題'] and p['原型'] and p['等級'] and p['策略']) or p['原型'] not in code]; old=len(P)-len(new)
    add('內容策略總監','🔴' if bad or not P else '🟡' if old else '✅',f'{N} 的稿 {len(P)} 篇，沒答六題、沒寫原型策略等級，或原型查不到的 {len(bad)} 篇'+(f'；{old} 篇是制度上線前寫的，六題事後補填' if old else '')+''.join(f"；{p['帳號']} {p['預定'][-5:]}" for p in bad))
    # Josh 12-24 的清單圖卡（懸念標題＋多張圖卡）每週 1 篇，第一篇最晚 12-29
    F=str(dt.date.fromisoformat(N)-dt.timedelta(days=6)); n=sum('型態：清單圖卡' in read(f) for f in glob.glob(f'{L}/送終審/*.md') if F<=os.path.basename(f)[:10]<=N); add('內容策略總監','✅' if n else '🔴' if N>='2026-12-29' else '🟡',f'近 7 天清單圖卡 {n} 篇（每週至少 1）')
    web=[w for w in js(f'{L}/網頁排程.json',[]) if w['when'].startswith(N)]
    bad=[f"{w['acct']} {w['when'][5:16].replace('T',' ')} {w['說明'][:12]}" for w in js(f'{L}/網頁排程.json',[]) if w['when'][:10]>=N and (not w.get('text') or re.search('待.{0,2}審',w.get('狀態') or ''))]; near=[w for w in web if not w.get('text') or re.search('待.{0,2}審',w.get('狀態') or '')]
    add('M 操作','🔴' if near else '🟡' if bad else '✅',f'網頁上排的稿，沒有全文或還沒審完的 {len(bad)} 篇'+('：'+'、'.join(bad) if bad else ''))
    cnt={s:sum(p['帳號']==a for p in P)+sum(w['acct']==s for w in web) for a,s in MAIN.items()}; low=[f'{a} {c} 篇' for a,c in cnt.items() if c<2]
    why=d.get('少發','無'); add('寫手','✅' if not low else '🟡' if why!='無' else '🔴',f'{N} 每個主力帳號至少 2 篇'+(f"：{'、'.join(low)}不到；{'原因：'+why if why!='無' else '沒寫原因'}" if low else '，有做到'))
    if D>='2026-12-26':  # J-25、J-26：之前的稿沒有這些欄位
        fs=[os.path.basename(f) for f in glob.glob(f'{L}/評分原始/*') if (m:=re.fullmatch(r'(\d{4}-\d\d-)(\d\d)(?:至(\d\d))?補?',os.path.basename(f))) and N.startswith(m[1]) and m[2]<=N[-2:]<=(m[3] or m[2]) and m[0]!='2026-12-25至28']
        got={json.loads(l)['批次'] for l in read(f'{L}/退稿紀錄.jsonl').split('\n') if l.strip()}
        lack=[f'{f} 沒收進退稿紀錄' for f in fs if not any(g.startswith(f) for g in got)]+([] if d.get('退稿') else ['檢討紀錄沒寫「退稿：」'])
        add('評審','🔴' if lack else '✅','退稿理由回饋寫手（J-25）：'+('、'.join(lack) or '有收、有寫'))
        lack=[p for p in new if N>'2026-12-28' and not re.search(r'^預估瀏覽：\s*\d',read(f'{L}/送終審/{N}.md').split(p['M編號'])[-1].split('\n## ')[0],re.M)]
        add('內容策略總監','🔴' if lack else '✅',f'沒寫「預估瀏覽：」的 {len(lack)} 篇（J-26）')
        lack=[]; low=[]; seen=set()
        for f in fs:
            if f in ('2026-12-26至28','2026-12-27至28補'): continue  # 規定出來前做的，重驗結果_2026-12-25.md 已判沒過
            see=js(f'{L}/評分原始/{f}/看意思.json',{}); lack+=topics(f)
            if not os.path.exists(f'{L}/評分原始/{f}/題目.json'): continue
            if not see or any(len(v.get('逐題',{}))<13 for v in see.values()): lack.append(f'{f} 看意思沒有 13 題逐題回答')
        for f in [os.path.basename(x) for x in glob.glob(f'{L}/評分原始/{N}*')+[f'{L}/評分原始/{x}' for x in fs]]:
            if f in OLD or f in seen: continue
            seen.add(f); lack+=batch(f,N) if os.path.exists(f'{L}/評分原始/{f}/題目.json') else []
            if os.path.exists(f'{L}/評分原始/{f}/評審/_答案勿給評審.json') and (g:=tui.gate(f'{L}/評分原始/{f}'))<.7: low.append(f'{f} 評審合計 {g:.3f}')
        add('評審','🔴' if low else '✅','這場評審分得出好壞（合計 ≥0.70）：'+('、'.join(low)+'，不能拿來選稿' if low else '有達標或沒有新的一場'))
        if N>'2026-12-28':
            got={words(v.get('看過的文字','')) for f in glob.glob(f'{L}/評分原始/*/看意思*.json') for v in js(f,{}).values() if isinstance(v,dict)}
            miss=[p for p in P if words(p['主文']) not in got]; add('寫手','🔴' if miss else '✅','看意思看過的文字和要發的一字不差：'+('、'.join(f"{p['帳號']} {p['預定'][-5:]}" for p in miss)+' 對不上，要重看' if miss else '都對得上'))
            if N>'2026-12-29': w=source(P,fs,N); add('內容策略總監','🔴' if w else '✅','原型、題目、圖上的字對得上：'+('、'.join(w) or '有做到'))
            if N>'2026-12-31':
                w=[x for f in fs for x in flow(f)] if fs else [f'找不到 {N} 那批的評分原始']; add('寫手','🔴' if w else '✅','全部小測、每篇 2 位互批、沒過的有重寫：'+('；'.join(w) or '有做到'))
                w=origin(P,fs,N) if P else [f'{N} 沒有稿']; add('內容策略總監','🔴' if w else '✅','要發的每篇（含備稿）原本就先答六題、有互批：'+('、'.join(w) or '有做到'))
            if N>='2027-01-04': w=same_day(N,P); add('內容策略總監','🔴' if w else '✅','同一天四個主力帳號沒有撞題：'+('、'.join(w) or '有人並排看過，沒有'))
            w=spread(N,P); add('內容策略總監','🔴' if w else '✅','主角和題材分散（看實際排的稿）：'+('、'.join(w) or '有做到'))
        add('寫手','🔴' if lack else '✅','題目與看意思：'+('、'.join(lack) or '六題各寫各的、有心理學角色、13 題都答了'))
    for job,w in (('評審','評審'),('模擬觀眾','模擬')):
        miss=raw(P,w); add(job,'🔴' if miss else '✅' if P else '🟡',(f'{N} 的稿，每一位的原始分數'+('找不到：'+'、'.join(f"{p['帳號']} {p['預定'][-5:]}" for p in miss) if miss else '有存')) if P else f'{N} 沒有稿可評')
    bad=[p for p in P if p['模擬分'] is None or p['及格線'] and p['模擬分']<p['及格線']]; add('模擬觀眾','🔴' if bad else '✅',f'沒有模擬分數或沒過線的 {len(bad)} 篇')
    day=read(f'{L}/日報/{D}.md'); tag=js(f'{L}/原型標籤.json',{}); fans=js(f'{L}/粉絲數.json',{}); own=[i for i,e in led.items() if e['account'] in MAIN and e['最新']['小時']>=24 and i not in tag]
    lack=[k for k,v in (('日報',day),('早讀','## 早讀' in day),('粉絲數',D in fans),('「依數據改」',d.get('依數據改'))) if not v]; add('數據分析','🔴' if lack or len(own)>5 else '🟡' if own else '✅',('缺：'+'、'.join(lack) if lack else '日報、早讀、粉絲、依數據改都有')+f'；沒標寫法的舊文 {len(own)} 篇')
    snap=js(f'{L}/M排程快照.json',{}); t=snap.get('抓取時間') or ''; ok=re.fullmatch(r'[\d-]+T[\d:.]+(Z|[+-]\d\d:\d\d)',t) and str(dt.datetime.fromisoformat(t.replace('Z','+00:00')).astimezone(TPE).date())>=D and snap.get('待發數')
    lack=[k for k,v in (('當天的排程快照（或抓取時間格式不對）',ok),('「M 四項」檢查結果',d.get('M 四項'))) if not v]; add('M 操作','🔴' if lack else '✅','缺：'+'、'.join(lack) if lack else '排程快照和四項設定都查了')
    # 海巡開著不代表有在送（12-18～24 KP、YI 一週 0 則沒人發現）；時事每天要看過一次（Josh 12-09、12-10）
    sent={s:re.search(s+r'\s*(\d+)',d.get('海巡','')) for s in MAIN.values()}; lack=[s for s,m in sent.items() if not m]; zero=[s for s,m in sent.items() if m and m[1]=='0']
    add('M 操作','🔴' if lack or zero else '✅','海巡：'+('沒寫 '+'、'.join(lack)+' 昨天送出幾則' if lack else f"{'、'.join(zero)} 昨天 0 則；{d['海巡']}" if zero else d['海巡']))
    add('內容策略總監','✅' if d.get('時事') else '🔴','時事：'+(d.get('時事') or '沒寫今天看了哪些話題'))
    a=sum(e['蒐集日']==D for e in rows_('真實留言.jsonl')); b=sum(e['蒐集日']==D for e in side); add('資料蒐集','✅' if a>=5 and b>=5 else '🟡' if d.get('真實留言') else '🔴',f'今天新增真實留言 {a} 則、對照案例 {b} 篇（各至少 5）'+(f"；{d['真實留言']}" if min(a,b)<5 and d.get('真實留言') else ''))
    who={json.loads(l)['帳號'] for l in read(f'{L}/自家互動.jsonl').split('\n') if l.strip() and json.loads(l)['日期']==D}; lack=[s for a,s in MAIN.items() if a[1:] not in who]; add('資料蒐集','🔴' if lack else '✅','自家貼文的真人留言，今天沒查：'+'、'.join(lack) if lack else '四個主力帳號貼文的真人留言今天都查了')
    q=js(f'{S}/佇列.json',{'項目':[]})['項目']; late=[x for x in q if x['狀態']!='完成' and x.get('期限') and x['期限']<D]; lack=[f'{len(late)} 件待辦過期'] if late else []
    if D>'2026-12-25' and not read(f'{S}/日誌/{Y}.md'): lack.append('沒有前一天的巡查日誌')
    add('營運總監','🔴' if lack or not q else '✅','；'.join(lack) or '待辦沒有過期，巡查日誌有寫')
    sec=read(f'{S}/二次審查/{D}.md'); lack=[k for k in ('例行 09:47','例行 10:23') if k not in sec]; add('品質稽核','🔴' if lack else '✅',('沒有二次審查紀錄：'+'、'.join(lack)) if lack else '稽核和寫文都做了二次審查')
    r=subprocess.run([sys.executable,'-I',os.path.join(B,'scripts/測試擋稿.py')],capture_output=True,text=True); add('品質稽核','🔴' if r.returncode else '✅','擋稿考試：'+(r.stdout.split('\n')[0] or r.stderr[-120:]))
    return out
def quality():
    """每日品質表：同一把尺看每一天，哪天掉下來一眼看到"""
    by={}
    for p in full.drafts(): by.setdefault(p['預定'][:10],[]).append(p)
    o=['## 每日品質表（四個主力帳號，看發文日）','| 發文日 | 篇數 | 有原型 | 答了六題 | 有模擬分且過線 | 只過新線或重測才過 | 文字／圖／影片 |','|---|---|---|---|---|---|---|']
    for day in sorted(by)[-10:]:
        P=by[day]; k=len(P); f=lambda c:f'{sum(map(bool,c))}/{k}'
        o.append(f"| {day} | {k} | {f(p['原型'] for p in P)} | {f(p['六題'] for p in P)}"+f" | {f(p['模擬分'] is not None and (not p['及格線'] or p['模擬分']>=p['及格線']) for p in P)} | {f(re.search('邊緣|重測|只過新線',p.get('備註') or '') for p in P)} | {'／'.join(str(sum(p['型態']==t for p in P)) for t in ('文字','圖','影片'))} |")
    led=js(f'{L}/發文履歷.json',{}); v=[e['最新']['views'] for e in led.values() if e['account'] in MAIN and e['最新']['小時']>=24 and e['published_at'][:10]>=str(max(dt.date.fromisoformat(x['published_at'][:10]) for x in led.values())-dt.timedelta(days=7))]
    o+=['',f"**成果（四個主力帳號近 7 天、滿 24 小時的 {len(v)} 篇）：瀏覽中位 {statistics.median(v) if v else '無'}，最高 {max(v,default=0)}，破 500 {sum(x>=500 for x in v)} 篇，破 1,000 {sum(x>=1000 for x in v)} 篇。** 上面全綠只代表工作有交，不代表稿子好；好不好看這一行。"]
    return o+['','標準：原型、六題、模擬過線都要全滿；「只過新線或重測才過」越少越好，超過一半就要在檢討紀錄寫原因。']
def main():
    if sys.argv[1:2]==['題目']:
        bad=topics(sys.argv[2])+grades(sys.argv[2]); print('🔴 先補好再派寫手：'+'、'.join(bad) if bad else '✅ 題目可以派'); sys.exit(bool(bad))
    if sys.argv[1:2]==['六題']:
        bad=proto_ok(*sys.argv[2:4]); print('🔴 先別動筆。原型代碼只填代碼、要在知識庫查得到（爆文庫.py 找 <代碼>），查不到就換一篇，改好六題再跑一次：'+'、'.join(bad) if bad else '✅ 可以開始寫 8 篇'); sys.exit(bool(bad))
    if sys.argv[1:2]==['同日']:
        bad=same_day(sys.argv[2],[p for p in full.drafts() if p['預定'].startswith(sys.argv[2])]); print('🔴 '+'、'.join(bad) if bad else '✅ 沒有撞題'); sys.exit(bool(bad))
    if sys.argv[1:2]==['排稿']:
        f=sys.argv[2]; bad=flow(f)+late_topic(f)
        if f>='2027-01-02': Q=sixq(f); W=drafts_of(f); bad+=[f'沒有一篇一份的六題：{"、".join(m)}' for m in [[i for i in W if not (Q.get(i) or Q.get(base(i)))]] if m]+[x+' 六題照抄' for x in same6({i:q.get('六題','') for i,q in Q.items() if i in W})]
        print('🔴 先補好再排進 M：\n'+'\n'.join(bad) if bad else '✅ 可以排'); sys.exit(bool(bad))
    now=dt.datetime.now(TPE); D=sys.argv[1] if len(sys.argv)>1 else str((now-dt.timedelta(hours=11,minutes=53)).date()); R=check(D); red=sum(c=='🔴' for _,c,_ in R)
    o=[f'# 崗位日報 {D}（程式產生，不要手改）',f'🔴 {red}、🟡 {sum(c=="🟡" for _,c,_ in R)}、✅ {sum(c=="✅" for _,c,_ in R)}','','| 崗位 | 結果 | 看到什麼 |','|---|---|---|']+[f'| {a} | {c} | {t} |' for a,c,t in R]+['']+quality()
    os.makedirs(f'{L}/崗位日報',exist_ok=True); open(f'{L}/崗位日報/{D}.md','w',encoding='utf-8').write('\n'.join(o)+'\n'); print('\n'.join(o)); sys.exit(red>0)
if __name__=='__main__': main()
