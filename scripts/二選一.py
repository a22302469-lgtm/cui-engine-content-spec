# 評審二選一（J-22）：把候選稿和同題材、真的爆過的貼文放一起，讓評審盲選。只記名次，不當放行關卡：
# 12-25 首次實測 17 篇自家稿全部贏過半數左右的真爆文，表示評審仍偏愛我們的稿。
#   python3 -I scripts/二選一.py 出題 <候選.json> <資料夾> <種子>
#   派 ROLES 每位一個獨立助手，照 scripts/prompts/評審二選一任務.md 作答，存成 <資料夾>/<角色>.json
#   python3 -I scripts/二選一.py 算 <資料夾>
# 候選.json：[{"id":"A-1","text":"主文","media":false,"theme":"題材"}]，題材選項見 scripts/prompts/爆文標註任務.md。
# 每篇對 3 篇真爆文；另混 10 組「同作者爆／沒爆」當暗樁，評審在暗樁答對不到 7 成，那一輪不算數。
import json,os,sys,random
KB=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'素材庫','爆文知識庫.jsonl')
ROLES=['轉傳','酸民','停滑','老梗','身分認同','素人感']
RIVALS,ANCHORS=3,10
def build(cand,d,seed):
    R=random.Random(int(seed)); L=[json.loads(l) for l in open(KB,encoding='utf-8')]; Q=[]; used=set()
    for c in json.load(open(cand,encoding='utf-8')):
        free=[e for e in L if e['貼文代碼'] not in used and e['讚數']>=1000]
        same=[e for e in free if e['題材']==c['theme']]; R.shuffle(same); R.shuffle(free)
        same.sort(key=lambda e:bool(e['有圖或影片'])!=bool(c.get('media')))
        for e in (same+[e for e in free if e not in same])[:RIVALS]:
            used.add(e['貼文代碼']); Q.append(('稿',c['id'],(c['text'],c.get('media')),(e['原文'],e['有圖或影片'])))
    pool=[e for e in L if e.get('同作者沒爆的文') and e['貼文代碼'] not in used]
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
        if k['種類']=='稿': g.setdefault(k['id'],[]).extend(hit(r,n) for r in ROLES)
    for i,v in sorted(g.items(),key=lambda x:-sum(x[1])): print(f'{i} 勝 {sum(v)}/{len(v)}')
if sys.argv[1]=='出題': build(*sys.argv[2:5])
else: score(sys.argv[2])
