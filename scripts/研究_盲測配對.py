import json,random,statistics as st,re
D="/mnt/project-files/business/AI寫文資料庫/研究資料/"
A=[json.loads(l) for l in open(D+'作者.jsonl')]+[json.loads(l) for l in open(D+'穩定帳號.jsonl')]
POL=r'選舉|投票|當選|落選|開票|民進黨|國民黨|民眾黨|藍營|綠營|立委|立法院|總統|市長|縣長|議員|罷免|政治|候選|沈伯洋|徐巧芯|謝龍介|佀廣洋|王妃|川普|中共|統一|共匪|普發|預算|黨|政府|殺|死亡|車禍|地震|癌'
ok=lambda p:p.get('caption') and not re.search(POL,p['caption'])
random.seed(11); pairs=[]
seen=set()
for i,a in enumerate(A):
    if a['author'] in seen: continue
    seen.add(a['author'])
    rec=[r for r in a['recent'] if r.get('caption')]
    if len(rec)<5: continue
    med=st.median(r['likes'] for r in rec) or 1
    h=[r for r in rec if r['likes']>=max(1000,10*med) and ok(r)]
    m=[r for r in rec if r['likes']<=med and ok(r)]
    if i%2==1 and h and m:
        H=random.choice(h);M=random.choice(m)
        flip=random.random()<.5
        pairs.append({'author':a['author'],'A':(M if flip else H),'B':(H if flip else M),'ans':'B' if flip else 'A'})
print(len(pairs))
json.dump(pairs,open('研究資料/評審盲測_同作者配對58組.json','w'),ensure_ascii=False)
for k,p in enumerate(pairs):
    f=lambda r:('[圖]' if r.get('has_media') else '[文]')+r['caption'].replace('\n',' / ')[:150]
    print(f"{k}|A {f(p['A'])}\n  |B {f(p['B'])}")
