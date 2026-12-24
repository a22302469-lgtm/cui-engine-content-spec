# 評審二選一（J-22）：同一批自家稿互相比，選出最可能紅的。另混 10 組「同作者爆／沒爆」當暗樁，答對不到 7 成那一輪不算數。
# 12-25 回測：同帳號實際瀏覽差 3 倍以上的 26 組舊文，轉傳 23、停滑 21、素人感 19 組答對（紀錄/回測_12-25.md）。
# 不跟別人的真爆文比：評審偏愛我們的稿，17 篇全贏，沒有參考價值。
#   python3 -I scripts/二選一.py 出題 <候選.json> <資料夾> <種子>
#   派 ROLES 每位一個獨立助手，照 scripts/prompts/評審二選一任務.md 作答，存成 <資料夾>/<角色>.json
#   python3 -I scripts/二選一.py 算 <資料夾>
# 候選.json：[{"id":"A-1","text":"主文","media":false}]，至少 5 篇。
import json,os,sys,random
KB=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'素材庫','爆文知識庫.jsonl')
ROLES=['轉傳','停滑','素人感']
ROUNDS,ANCHORS=2,10  # 每篇主動出題 2 次、也會被抽到 2 次，共比 4 場
def build(cand,d,seed):
    R=random.Random(int(seed)); L=[json.loads(l) for l in open(KB,encoding='utf-8')]; Q=[]
    C=json.load(open(cand,encoding='utf-8')); R.shuffle(C); assert len(C)>2*ROUNDS,'至少 5 篇'
    for g in range(1,ROUNDS+1):
        for i,c in enumerate(C):
            o=C[(i+g)%len(C)]; Q.append(('稿',(c['id'],o['id']),(c['text'],c.get('media')),(o['text'],o.get('media'))))
    pool=[e for e in L if e.get('同作者沒爆的文')]
    for e in R.sample(pool,min(ANCHORS,len(pool))): Q.append(('暗樁',e['貼文代碼'],(e['原文'],False),(e['同作者沒爆的文']['原文'],False)))
    R.shuffle(Q); key={}; o='# 兩篇選一篇\n'; f=lambda p:('[圖] ' if p[1] else '')+p[0].strip()
    for i,(kind,cid,me,rival) in enumerate(Q,1):
        n=f'{i:03d}'; side=R.choice('AB'); key[n]={'種類':kind,'id':cid,'這邊':side}
        a,b=(me,rival) if side=='A' else (rival,me); o+=f'\n## {n}\nA：{f(a)}\n---\nB：{f(b)}\n'
    os.makedirs(d,exist_ok=True); open(os.path.join(d,'題目.md'),'w',encoding='utf-8').write(o)
    json.dump(key,open(os.path.join(d,'答案.json'),'w',encoding='utf-8'),ensure_ascii=False); print(f'{len(Q)} 組；評審：{"、".join(ROLES)}')
def score(d):
    key=json.load(open(os.path.join(d,'答案.json'),encoding='utf-8'))
    J={r:json.load(open(os.path.join(d,r+'.json'),encoding='utf-8')) for r in ROLES}
    hit=lambda r,n:J[r][n]['pick']==key[n]['這邊']
    an=[n for n in key if key[n]['種類']=='暗樁']; g={}
    for r in ROLES: print(f'{r} 暗樁答對 {sum(hit(r,n) for n in an)}/{len(an)}')
    acc=sum(hit(r,n) for r in ROLES for n in an)/(len(an)*len(ROLES)); print(f'全體暗樁 {acc:.2f}', '' if acc>=.7 else '→ 低於 0.70，這輪不算數')
    for n,k in key.items():
        if k['種類']=='稿':
            me,rival=k['id']
            for r in ROLES: g.setdefault(me,[]).append(hit(r,n)); g.setdefault(rival,[]).append(not hit(r,n))
    for i,v in sorted(g.items(),key=lambda x:-sum(x[1])): print(f'{i} 勝 {sum(v)}/{len(v)}')
if sys.argv[1]=='出題': build(*sys.argv[2:5])
else: score(sys.argv[2])
