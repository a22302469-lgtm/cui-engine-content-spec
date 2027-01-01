# 發文前總檢查：把 M 上還沒發的稿逐篇對 Josh 的規範，不靠人記得。
# 用法：python3 -I scripts/排程檢查.py <M排程快照.json> [現在時間 ISO，測試用]
# 快照＝每日例行用 M 的 list_schedules（不帶 account_id）讀到的清單，存成
#   {"抓取時間":"...Z","schedules":[{"id","account":"CE","publish_at":"...Z","開頭":"主文前 10 字"}],"待發數":{"CE":13,…M 上每個帳號}}
#   待發數＝每個帳號 analytics_insights 的 breakdown.scheduled。清單會被截斷，這個數字不會，用來抓「M 上有、我們沒紀錄」的稿。
# 主文、圖或影片、模擬分數從 紀錄/送終審/<日期>.md 讀；M 網頁排的稿（1 元文、導購串文）從 紀錄/網頁排程.json 讀。
# M 的 list_schedules 不列「網頁上排的稿」（12-25 推論：讀到過 32 篇，待發數多出來的剛好是網頁稿；先前「最多 25 篇」是錯的）。所以送終審檔有、清單沒有＝真的不見了，標 🔴。
# 不見了先查誰撤的、為什麼，不要自己補排；撤稿的人要把送終審檔標題改成「## 已撤 …（誰、幾點、為什麼）」。
# 🔴＝違反規範，要處理；🟡＝提醒。有 🔴 時結束碼 1。
import json,sys,os,re,glob,datetime as dt
D=os.path.dirname(os.path.abspath(__file__)); L=os.path.join(os.path.dirname(D),'紀錄'); sys.path.insert(0,D)
from 擋稿 import check,_cc
MAIN=('CE','KP','柚子','YI'); AT={'@threadsengine01':'CE','@kp888168':'KP','@hange440':'柚子','@yingwei.security':'YI'}
T=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00')); TPE=dt.timezone(dt.timedelta(hours=8))
load=lambda n,d:json.load(open(os.path.join(L,n),encoding='utf-8')) if os.path.exists(os.path.join(L,n)) else d
norm=lambda t:re.sub(r'\s+','',t or '')
def finals():
    out={}
    for f in sorted(glob.glob(os.path.join(L,'送終審','*.md'))):
        for b in re.split(r'\n(?=## )',open(f,encoding='utf-8').read())[1:]:
            h=re.match(r'## (\S+) (\d\d:\d\d)（(.*)）\s*M id：(\S+)',b); m=re.search(r'```\n(.*?)\n```',b,re.S)
            if b.startswith('## 已撤'): continue
            if not(h and m): print('🟡 送終審檔格式看不懂：',os.path.basename(f),b.split('\n')[0][:60]); continue
            when=dt.datetime.fromisoformat(os.path.basename(f)[:10]+'T'+h[2]).replace(tzinfo=TPE); tail=b[m.end():]
            s=re.search(r'模擬[^0-9；，]*(?:（[^）]*）)?\s*(\d+)',h[3]); line=re.search(r'／線 (\d+)',h[3])
            out[h[4]]={'acct':h[1],'when':when,'text':m[1],'模擬':s and int(s[1]),'線':line and int(line[1]),'邊緣':'邊緣' in h[3],
                       '型態':'影片' if '影片：' in tail else '圖' if re.search(r'^圖：(?!無|沒)\S',tail,re.M) else '純文字'}
    return out
def main():
    snap=json.load(open(sys.argv[1],encoding='utf-8')); now=T(sys.argv[2]) if len(sys.argv)>2 else dt.datetime.now(dt.timezone.utc)
    F=finals(); W=load('網頁排程.json',[]); EX=load('排程例外.json',{}); red=[];yel=[]
    if _cc is None: red.append('沒裝簡體字檢查：先 pip install opencc-python-reimplemented')
    if (now-T(snap['抓取時間'])).total_seconds()>10800: red.append('快照超過 3 小時，請重讀 M 再存一次（不可以只改內容）')
    posts=[]; ids=set()
    for s in snap['schedules']:
        ids.add(s['id']); f=F.get(s['id']); w=T(s['publish_at'])
        if w<now: continue
        name=f"{s['account']} {w.astimezone(TPE):%m-%d %H:%M}「{s.get('開頭','')[:10]}」"
        posts.append({'acct':s['account'],'when':w,'text':f and f['text'],'name':name,'id':s['id'],'型態':f and f['型態']})
        if not f:
            if s['account'] in MAIN and s['id'] not in {x['id'] for x in W}: red.append(f'{name}：送終審檔沒有這篇，不知道誰排的、有沒有過評審（P-02、M-01）')
            continue
        if f['acct']!=s['account'] or f['when']!=w: red.append(f'{name}：和送終審檔的帳號或時間不同（{f["acct"]} {f["when"]:%m-%d %H:%M}）')
        if s.get('開頭') and not norm(f['text']).startswith(norm(s['開頭'])): red.append(f'{name}：M 上的字和送終審檔不同')
        if f['模擬'] is None: red.append(f'{name}：沒寫 500 人模擬分數（J-19）')
        elif f['線'] and f['模擬']<f['線']: (yel if f['邊緣'] else red).append(f'{name}：模擬 {f["模擬"]} 低於及格線 {f["線"]}（J-19）'+('；有註明邊緣，沒有更好的稿才發（百人模擬.md）' if f['邊緣'] else ''))
    for i,f in F.items():
        if f['when']>now and i not in ids: red.append(f"{f['acct']} {f['when']:%m-%d %H:%M}「{norm(f['text'])[:10]}」：送終審檔有、M 清單沒有。先查誰撤的，不要自己補排")
    for w in W:
        when=T(w['when'])
        if when>now and w['id'] not in ids: posts.append({'acct':w['acct'],'when':when,'text':w.get('text'),'name':f"{w['acct']} {when.astimezone(TPE):%m-%d %H:%M} {w['說明']}（網頁排）",'id':w['id'],'型態':None})
    cnt=snap.get('待發數')
    if not cnt: red.append('快照沒有「待發數」，抓不到清單以外的稿（M-01）')
    else:
        got=T(snap['抓取時間']); mine={}
        for p in posts:
            if p['when']>got: mine[p['acct']]=mine.get(p['acct'],0)+1
        for i,f in F.items():
            if f['when']>max(now,got) and i not in ids: mine[f['acct']]=mine.get(f['acct'],0)+1
        for a in sorted(set(cnt)|set(mine)):
            m,o=cnt.get(a,0),mine.get(a,0)
            if m>o: red.append(f'{a}：M 說待發 {m} 篇，我們只有 {o} 篇的紀錄，有 {m-o} 篇來路不明（M-01）；到 M 網頁排程頁找出來，補進 網頁排程.json')
            elif m<o: red.append(f'{a}：M 說待發 {m} 篇，我們有 {o} 篇的紀錄，有 {o-m} 篇可能被刪或沒排成')
    # 酷澎 1 元活動只到 12/31（B-03）；之後確認有延長才改這個日期
    for p in posts:
        if p['text'] and str(p['when'].astimezone(TPE).date())>'2026-12-31' and re.search(r'(首購|新用戶|新戶|酷澎).{0,20}1 ?元|1 ?元.{0,20}(首購|新用戶|新戶|酷澎)',p['text'],re.S): red.append(f"{p['name']}：1 元活動只到 12/31，這篇在那之後發（B-03）")
    # 擋稿：和同帳號近 7 天已發的、以及其他待發稿比（W-18）
    led=[e for e in load('發文履歷.json',{}).values() if (now-T(e['published_at'])).days<7]
    for p in posts:
        if not p['text']: continue
        recent=[e['text'] for e in led if AT.get(e['account'])==p['acct']]+[q['text'] for q in posts if q['text'] and q['acct']==p['acct'] and q['when']<p['when']]
        for v in check(p['text'],None,'原創',recent):
            ex=EX.get(p['id']); 
            if ex and ex['擋稿原因'] in v: yel.append(f"{p['name']}：{v}（例外：{ex['為什麼']}）")
            else: red.append(f"{p['name']}：{v}")
    # 過擋稿的稿記進產線紀錄（開工卡二：沒有紀錄的稿不能發；每日稽核靠這份比對）
    lp=os.path.join(L,'產線紀錄.jsonl'); last={}
    for t,k,v in sorted((r['time'],norm(x.get('post')),bool(x.get('pass'))) for r in map(json.loads,open(lp,encoding='utf-8')) for x in r['results']): last[k]=v
    # 最近一次是過的才不重記；先前沒過、這次總檢查過了要補一筆，不然稽核會誤報「沒過擋稿」（12-26 CE、YI 兩篇）
    ok=[p for p in posts if p['text'] and not last.get(norm(p['text'])) and not any(r.startswith(p['name']) for r in red)]
    with open(lp,'a',encoding='utf-8') as h:
        for p in ok: h.write(json.dumps({'time':now.isoformat(),'mode':'排程檢查','acct':p['acct'],'likes':'0','source':'','results':[{'writer':'claude-in-session','kind':'送終審定稿','post':p['text'],'gate':'程式擋稿','veto':[],'pass':True}]},ensure_ascii=False)+'\n')
    # 每帳號每天 ≤4 篇、間隔 ≥60 分（W-24）；今天已發的也算
    done=[{'acct':AT.get(e['account']),'when':T(e['published_at']),'name':'已發'} for e in led if AT.get(e['account'])]
    by={}
    for p in posts+done: by.setdefault((p['acct'],p['when'].astimezone(TPE).date()),[]).append(p)
    for (a,d),P in sorted(by.items(),key=lambda x:(x[0][1],x[0][0])):
        P.sort(key=lambda p:p['when'])
        if not any(p['when']>now for p in P): continue
        if len(P)>4: red.append(f'{a} {d:%m-%d} 共 {len(P)} 篇，超過 4 篇（W-24）')
        for x,y in zip(P,P[1:]):
            gap=(y['when']-x['when']).total_seconds()/60
            if y['when']>now and gap<60: red.append(f"{y['name']}：和前一篇只隔 {gap:.0f} 分鐘（W-24）")
    # 同帳號 7 天內開頭不重複（W-18）、另一半／我媽／主管／婆婆同一天最多 1 篇（W-22）。只看主力帳號；題材看主文前 40 字
    TOPIC={'另一半':'老公|老婆|先生說|男友|女友','媽媽':'我媽|你媽','主管':'主管|老闆','婆婆':'婆婆'}
    flow=[dict(p,字=norm(p['text'])) for p in posts if p['text'] and p['acct'] in MAIN]+[{'acct':AT[e['account']],'when':T(e['published_at']),'name':'已發的那篇','字':norm(e['text'])} for e in led if AT.get(e['account'])]
    flow.sort(key=lambda p:p['when'])
    for i,p in enumerate(flow):
        if p['when']<=now: continue
        for q in flow[:i]:
            if q['acct']!=p['acct'] or (p['when']-q['when']).days>=7: continue
            w=q['when'].astimezone(TPE)
            if q['字'][:4]==p['字'][:4]: (yel if q['name']=='已發的那篇' else red).append(f"{p['name']}：開頭和 {w:%m-%d %H:%M} 那篇一樣「{p['字'][:4]}」（W-18）")
            if w.date()==p['when'].astimezone(TPE).date():
                for k,v in TOPIC.items():
                    if re.search(v,p['字'][:40]) and re.search(v,q['字'][:40]): red.append(f"{p['name']}：同一天已有「{k}」題材（{w:%H:%M}，W-22）")
    # 同一個殼不能太多（W-31，12-30）：四個主力帳號同一天合起來看。真爆文有對話的只有 20%，我們 12/27～30 是九成，讀者看到第 6～8 篇就膩
    day={}
    for p in posts:
        if p['text'] and p['acct'] in MAIN and str(p['when'].astimezone(TPE).date())>='2026-12-31': day.setdefault(p['when'].astimezone(TPE).date(),[]).append(p['text'])
    for f in F.values():  # 當天已發的也算進分母，不然發掉沒對話的那篇，剩下的比例會假超標（1/1 12:15 誤報）
        d=f['when'].astimezone(TPE).date()
        if d in day and f['when']<=now and f['acct'] in MAIN: day[d].append(f['text'])
    for d,X in sorted(day.items()):
        a=sum('「' in x.strip().split('\n')[-1] for x in X); b=sum('「' in x for x in X)
        if len(X)>=4 and a>len(X)/2: red.append(f'{d:%m-%d} 有 {a}／{len(X)} 篇最後一行是別人講一句話，超過一半，換寫法（W-31）')
        if len(X)>=4 and b>len(X)*3/4: red.append(f'{d:%m-%d} 有 {b}／{len(X)} 篇靠對話，超過四分之三，換寫法（W-31）')
    # 每個時段都要有合格稿（W-32，Josh 12-30）：明天以後的送終審檔，主力帳號少於 2 篇就是空時段；備稿庫要隨時有貨
    # 只看明天；18:00 前那批還在寫，先標黃，18:00 後還缺才標紅
    t8=now.astimezone(TPE); d=t8.date()+dt.timedelta(days=1); A=[f['acct'] for f in F.values() if f['when'].astimezone(TPE).date()==d]
    for a in MAIN:
        if A.count(a)<2: (red if t8.hour>=18 else yel).append(f'{d:%m-%d} {a} 只有 {A.count(a)} 篇，時段空著：先用 紀錄/備稿庫.json，沒有就當天再寫一輪（W-32）')
    fresh=[b['帳號'] for b in load('備稿庫.json',[]) if b['狀態'].startswith('可用') and (now.astimezone(TPE).date()-dt.date.fromisoformat(b['測試日'])).days<=14]
    lack=[a for a in MAIN if a not in fresh]
    if lack: yel.append('備稿庫沒有可用的稿：'+'、'.join(lack)+'（W-32，每個主力帳號至少留 1 篇）')
    n={k:sum(p['型態']==k and p['acct'] in MAIN for p in posts) for k in ('純文字','圖','影片')}; tot=sum(n.values()) or 1
    print('待發主力流量文：'+'、'.join(f'{k} {v} 篇（{v/tot:.0%}）' for k,v in n.items())+'；目標 40/30/30（A-15）')
    print(f'檢查 {len(posts)} 篇，🔴 {len(red)}、🟡 {len(yel)}'); [print('🔴',x) for x in red]; [print('🟡',x) for x in yel]
    sys.exit(bool(red))
main()
