# 我們自己的貼文：哪種原型有用、哪種該停。用法：python3 -I scripts/原型成效.py
# 讀 紀錄/發文履歷.json 和 紀錄/原型標籤.json，寫 紀錄/原型成效.md。
# 標籤格式 {"貼文編號":{"theme":"題材","shape":"寫法"}}，選項見 scripts/prompts/爆文標註任務.md；沒標的會列在最後。
# 倍數＝那篇瀏覽 ÷ 同帳號其他貼文的瀏覽中位數，才不會被帳號大小影響。只看四個主力帳號、滿 24 小時的貼文。
# 判定（L-14）與等級（L-16）的門檻是用自家 60 篇成績重抽 2 萬次估的，見 紀錄/回測_12-25.md。
import json,os,statistics as st
L=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'紀錄')
# 盲標對照（94 篇爆文比 122 篇普通文，紀錄/知識庫檢視_2026-12-25.md）：普通文反而明顯更常用的寫法，爆過再多次也最多算 B
WEAK={'吐槽抱怨'}
MAIN={'@hange440','@kp888168','@threadsengine01','@yingwei.security'}
load=lambda n:json.load(open(os.path.join(L,n),encoding='utf-8'))
views=lambda e:(e.get('24h') or e['最新'])['views']
def main():
    led=load('發文履歷.json'); tag=load('原型標籤.json')
    own={k:e for k,e in led.items() if e['account'] in MAIN and e.get('產線')!='手動發'}  # 手動發（Josh 或同事自己發）分開看
    old={k:e for k,e in own.items() if e['最新']['小時']>=24}
    rows=[]
    for k,e in old.items():
        other=[views(x) for j,x in old.items() if j!=k and x['account']==e['account']]
        if k in tag and len(other)>=3:
            rows.append((e['published_at'],tag[k]['theme'],tag[k]['shape'],views(e),views(e)/max(st.median(other),1)))
    rows.sort(); stop=set()
    out=['# 自家貼文：原型成效（程式產生，不要手改）','',f'主力四帳號滿 24 小時且有標籤 {len(rows)} 篇。倍數 1.0＝跟同帳號平常一樣。少於 5 篇的只是參考。','']
    for name,i in (('題材',1),('寫法',2)):
        g={}
        for r in rows: g.setdefault(r[i],[]).append(r)
        out+=[f'## 依{name}','','| 原型 | 篇數 | 倍數中位 | 瀏覽中位 | 最高瀏覽 | 判定 |','|---|---|---|---|---|---|']
        for n,v in sorted(g.items(),key=lambda x:-st.median(r[4] for r in x[1])):
            last=v[-3:]; mid=st.median(r[4] for r in v)
            j='' if i==1 or n=='導購' else '停用' if len(v)>=10 and mid<0.33 else '優先重測' if max(r[3] for r in v[-5:])>500 else '減量' if len(v)>=5 and mid<0.5 and all(r[4]<1 for r in last) else ''
            if j=='停用': stop.add(n)
            out.append(f'| {n} | {len(v)} | {st.median(r[4] for r in v):.2f} | {st.median(r[3] for r in v):.0f} | {max(r[3] for r in v)} | {j} |')
        out.append('')
    # 等級：題材＋寫法的組合。S＝自家 3 篇以上破千；A＝知識庫有 5 位以上不同作者爆過（作者不明的不算）；B＝1–4 位，或寫法在 WEAK 裡；C＝還沒有證據；D＝寫法已停用
    kb={}
    for l in open(os.path.join(os.path.dirname(L),'素材庫','爆文知識庫.jsonl'),encoding='utf-8'):
        if l.strip(): e=json.loads(l); kb.setdefault((e['題材'],e['寫法']),set()).update([e['作者']] if e['作者'] else [])
    big={}
    for r in rows: big[r[1],r[2]]=big.get((r[1],r[2]),0)+(r[3]>=1000)
    def grade(c): n=len(kb.get(c,())); return 'D' if c[1] in stop else 'S' if big.get(c,0)>=3 else 'A' if n>=5 and c[1] not in WEAK else 'B' if n else 'C'
    G={}
    for c in set(kb)|set(big):
        if c[1]!='導購': G.setdefault(grade(c),[]).append(c)
    out+=['## 等級（L-16）','','S＝自家至少 3 篇破千；A＝5 位以上不同作者爆過；B＝1–4 位，或吐槽抱怨（盲標顯示普通文更常用）；C＝沒有證據；D＝停用。A、B 是別人爆過，不代表我們會爆。','']
    for g in 'SABCD':
        cs=sorted(G.get(g,[]),key=lambda c:-len(kb.get(c,())))
        out.append(f'- **{g}（{len(cs)} 種）**：'+('、'.join(f'{a}×{b}（{len(kb.get((a,b),()))}）' for a,b in cs) if g!='B' else '用 scripts/爆文庫.py 找，不逐一列') if cs else f'- **{g}**：目前沒有')
    late=[grade((r[1],r[2])) for r in rows if r[2]!='導購'][-30:]
    if late: out+=['',f'最近 {len(late)} 篇（不含導購）：成熟 S＋A {sum(g in "SA" for g in late)/len(late):.0%}、成長 B {late.count("B")/len(late):.0%}、創新 C {late.count("C")/len(late):.0%}、停用 D {late.count("D")/len(late):.0%}。目標 60／30／10／0','']
    miss=[k for k in own if k not in tag]
    out+=['## 還沒標原型',''] + ([f'- {k}：{own[k]["text"][:30]!r}' for k in miss] or ['無'])
    open(os.path.join(L,'原型成效.md'),'w',encoding='utf-8').write('\n'.join(out)+'\n')
    print('\n'.join(out))
main()
