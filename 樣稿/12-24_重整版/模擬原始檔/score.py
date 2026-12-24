import json,sys,os
d,items=sys.argv[1],json.load(open(sys.argv[2]));key=json.load(open(d+'_key.json'))
S={x:dict(停=0,讚=0,留言=0,轉=0,c=[],w=[]) for x in items};n=0
for b in range(10):
    f=f'{d}/out{b}.json'
    if not os.path.exists(f): print('缺',b);continue
    for p in json.load(open(f)):
        n+=1;K=key[str(b)]
        for i in p['stop']: S[K[i]]['停']+=1
        for i in p['like']: S[K[i]]['讚']+=1
        for i,t in p['comment'].items(): S[K[i]]['留言']+=1;S[K[i]]['c'].append(t)
        for i,t in p['share'].items(): S[K[i]]['轉']+=1;S[K[i]]['w'].append(t)
for x in S: S[x]['總']=S[x]['停']+S[x]['讚']+3*S[x]['留言']+3*S[x]['轉']
print('人數',n)
for x,v in sorted(S.items(),key=lambda z:-z[1]['總']): print(items[x]['k'],x,*[f"{m}{v[m]}" for m in('總','停','讚','留言','轉')],'|',' / '.join(v['c'][:3])[:90])
H=[x for x in items if items[x]['k']=='H'];L=[x for x in items if items[x]['k']=='L']
for m in('總','停','讚','留言','轉'):
    a=sum((S[h][m]>S[l][m])+.5*(S[h][m]==S[l][m]) for h in H for l in L)/max(1,len(H)*len(L));print('分辨力',m,round(a,2))
json.dump(S,open(d+'_score.json','w'),ensure_ascii=False)
