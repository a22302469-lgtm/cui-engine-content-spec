# 每篇文從來源到成效串成一筆（唯一編號＝M 編號），順便算寫手、評審、模擬觀眾的考核數字。只讀別的紀錄，不改它們。
#   python3 -I scripts/全程紀錄.py        產生 紀錄/全程紀錄.json、紀錄/全程紀錄.md
# 來源：紀錄/送終審/*.md（稿、代號、模擬分、及格線、M 編號、原型、策略）、紀錄/二選一名次_*.md、紀錄/評分原始/*/二選一/（互比原始作答）、紀錄/發文履歷.json（成效）、紀錄/原型標籤.json（題材、寫法）
# 送終審檔每篇要有一行「原型：<爆文知識庫的貼文代碼>｜策略：<S 編號或無>｜等級：<S/A/B/C>」，沒有、或代碼不在爆文知識庫裡，就列在缺項；下一行「六題：給誰看｜為什麼停｜為什麼看完｜為什麼留言或轉｜最像哪篇、差在哪」（五格都要有字）。
import json,os,re,glob,statistics as st
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L=os.path.join(R,'紀錄')
norm=lambda t:re.sub(r'\s+','',t or '')
SHAPE='故事反轉'
ACC={'CE':'@threadsengine01','KP':'@kp888168','柚子':'@hange440','YI':'@yingwei.security'}
def rank(v):
    s=sorted(v); return [sum(x<a for x in s)+(sum(x==a for x in s)-1)/2 for a in v]
def corr(a,b):
    """排名相關；不滿 5 筆或沒有高低差就不算"""
    if len(a)<5 or len(set(a))<2 or len(set(b))<2: return None
    return round(st.correlation(rank(a),rank(b)),2)
def duels():
    """每批互比的原始作答（評分原始/<批>/二選一/）→ {主文: 勝場}；三位沒交齊、暗樁答對不到 7 成的那輪不算（J-22）"""
    won={}; js=lambda p:json.load(open(p,encoding='utf-8'))
    for p in sorted(glob.glob(f'{L}/評分原始/*/二選一/答案.json')):
        d=os.path.dirname(p); key=js(p); J=[js(f'{d}/{r}.json') for r in ('轉傳','停滑','素人感') if os.path.exists(f'{d}/{r}.json')]
        an=[j[n]['pick']==k['這邊'] for j in J for n,k in key.items() if k['種類']=='暗樁']
        if len(J)<3 or not an or sum(an)/len(an)<.7: continue
        w={}; text={}
        for n,a,b in re.findall(r'^## (\d+)\nA：(.*?)\n---\nB：(.*?)(?=\n\n## \d|\s*\Z)',open(f'{d}/題目.md',encoding='utf-8').read(),re.M|re.S):
            if key[n]['種類']!='稿': continue
            me,rival=key[n]['id']; t=(a,b) if key[n]['這邊']=='A' else (b,a); text[me],text[rival]=[norm(x.removeprefix('[圖] ')) for x in t]
            for j in J: i=me if j[n]['pick']==key[n]['這邊'] else rival; w[i]=w.get(i,0)+1
        won.update({text[i]:w.get(i,0) for i in text})
    return won
def drafts():
    duel={}; raw=duels()
    for f in glob.glob(f'{L}/回測_*.md')+glob.glob(f'{L}/二選一名次_*.md'):
        for line in open(f,encoding='utf-8'):
            if '滿分 12' in line: duel.update({k.strip():int(n) for k,n in re.findall(r'([A-Z]{1,2}-[A-Z一-鿿a-z]+) (\d+)',line)})
    for f in sorted(glob.glob(f'{L}/送終審/*.md')):
        day=os.path.basename(f)[:10]
        for part in re.split(r'^## ',open(f,encoding='utf-8').read(),flags=re.M)[1:]:
            m=re.match(r'(\S+) (\d\d:\d\d)（(.*)）　M id：(\S+)',part)
            if not m: continue
            note=m[3]; text=re.search(r'```\n(.*?)```',part,re.S); code=re.match(r'[A-Z]{1,2}-[A-Z一-鿿a-z]+',note)
            sim=re.search(r'模擬 (\d+)',note); won=re.search(r'3 人互比 (\d+)/12',note); avg=re.search(r'評審平均 ?(\d+)',note); line=re.search(r'線 (\d+)',note); src=re.search(r'^原型：(\S+?)｜策略：(\S+?)｜等級：([SABCD])',part,re.M)
            six=re.search(r'^六題：(.+)$',part,re.M)
            yield dict(M編號=m[4],帳號=ACC.get(m[1],m[1]),預定=f'{day} {m[2]}',代號=code[0] if code else '',型態='影片' if note.startswith('影片') else '圖' if re.search(r'^圖：(?!無|沒)\S',part,re.M) else '文字',
                主文=text[1].strip() if text else '',模擬分=int(sim[1]) if sim else None,及格線=int(line[1]) if line else None,備註=note,二選一=int(won[1]) if won else raw.get(norm(text[1]) if text else '',duel.get(code[0]) if code else None),評審平均=int(avg[1]) if avg else None,
                原型=src[1] if src else None,策略=src[2] if src else None,等級=src[3] if src else None,六題=six[1] if six and len([x for x in six[1].split('｜') if x.strip()])>=5 else None)
def react(done):
    """讚和別人留言看公開頁（自家互動.jsonl，同一篇取最後一次），M 的讚不準"""
    own={}
    for l in open(f'{L}/自家互動.jsonl',encoding='utf-8'):
        if l.strip(): e=json.loads(l); own['@'+e['帳號'],norm(e['原文開頭'])[:20]]=e
    x=[(d['最新']['views'],own[k]) for d in done if 100<=d['最新']['views']<10000 and (k:=(d['帳號'],norm(d['主文'])[:20])) in own]
    n=sum(a for a,_ in x)
    return f'{len(x)} 篇，每千瀏覽 {1000*sum(e["讚"] or 0 for _,e in x)/n:.1f} 讚、別人留言共 {sum(e["別人留言"] or 0 for _,e in x)} 則、完全沒讚 {sum(not e["讚"] for _,e in x)} 篇' if n else '還沒有'
def main():
    led=json.load(open(f'{L}/發文履歷.json',encoding='utf-8')); tag=json.load(open(f'{L}/原型標籤.json',encoding='utf-8')); out=[]
    kb={json.loads(l)['貼文代碼'] for l in open(f'{os.path.dirname(L)}/素材庫/爆文知識庫.jsonl',encoding='utf-8') if l.strip()}
    find={(e['account'],norm(e['text'])):(i,e) for i,e in led.items()}
    for d in drafts():
        i,e=find.get((d['帳號'],norm(d['主文'])),(None,{})); d.update(Threads編號=i,成效24h=e.get('24h'),成效7d=e.get('7d'),最新=e.get('最新'),判定=e.get('判定'),題材=tag.get(i,{}).get('theme'),寫法=tag.get(i,{}).get('shape'))
        d['缺']=[k for k in ('原型','策略','六題','模擬分') if d[k] is None]+(['原型不在知識庫'] if d['原型'] and d['原型'] not in kb else [])+([] if i or not d['主文'] else ['還沒有成效']); out.append(d)
    json.dump(out,open(f'{L}/全程紀錄.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
    done=[d for d in out if d['成效24h']]; v=lambda D:[d['成效24h']['views'] for d in D]
    main4=[e for e in led.values() if e['account'] in ACC.values() and '24h' in e]; allv=[e['24h']['views'] for e in main4]
    sim=[d for d in done if d['模擬分'] is not None]; du=[d for d in done if d['二選一'] is not None]; av=[d for d in done if d['評審平均'] is not None]; f=lambda x:'樣本不足' if x is None else x
    o=['# 全程紀錄（程式產生，不要手改）','一篇一列，編號是 M 編號。',f'\n共 {len(out)} 篇走完整流程的稿，{len(done)} 篇已滿 24 小時。','\n## 考核數字','| 看誰 | 數字 | 目標 |','|---|---|---|',
       f'| 寫手（四個主力帳號全部舊文） | {len(allv)} 篇，24 小時瀏覽中位 {st.median(allv) if allv else "無"}，最高 {max(allv,default=0)}，破千 {sum(x>=1000 for x in allv)} 篇 | 中位 ≥300，先有 1 篇破千 |',
       f'| 寫手（走完整流程的稿） | {len(done)} 篇，中位 {st.median(v(done)) if done else "還沒有"} | 要高於上一列 |',
       f'| 評審（二選一名次對實際瀏覽） | {f(corr([d["二選一"] for d in du],v(du)))}（{len(du)} 篇） | ≥0.3；滿 30 篇看趨勢、滿 50 篇才決定去留（J-22） |',
       f'| 評審（12 位平均分對實際瀏覽） | {f(corr([d["評審平均"] for d in av],v(av)))}（{len(av)} 篇，不同批混算） | ≥0.3；滿 15 篇才下結論 |',
       *(f'| 模擬觀眾（分數對實際瀏覽，{k}） | {f(corr([d["模擬分"] for d in x],v(x)))}（{len(x)} 篇，不同批混算，僅供參考） | 文字、圖片分開判（J-23），不看合計；≥0.3；滿 50 篇才決定，<0.2 停用 |' for k,x in ((k,[d for d in sim if d['型態']==k]) for k in ('文字','圖'))),
       f'| 讀者有沒有反應（走流程、100 瀏覽以上、不算破萬） | {react(done)} | 每月往上；外部一般貼文每千瀏覽約 15 讚（S-017） |',
       f'| 紀錄完整（有寫原型和策略；12-28 以前那 25 篇是舊稿） | {sum(d["原型"] is not None for d in out)}/{len(out)} | 12-25 10:23 起寫的稿 100% |',
       f'| 內容策略總監（寫稿前有答六題，不算事後補填） | {sum(bool(d["六題"]) and not d["六題"].endswith("（補填）") for d in out)}/{len(out)} | 12-25 10:23 起寫的稿 100% |',
       '\n## 每一篇','| 預定 | 帳號 | 代號 | 型態 | 原型 | 策略等級 | 模擬 | 二選一 | 24h 瀏覽 | 缺 |','|---|---|---|---|---|---|---|---|---|---|']
    # 同寫法才能比：舊稿裡有很多早就停用的寫法（導購、一句話、徵答），拿全部舊稿比會高估流程的功勞
    ran={d['Threads編號'] for d in done}; o.insert(-3,f'| 流程有沒有幫上忙（只比「{SHAPE}」、滿 24 小時的） | '+'；'.join(f'{n} {len(x)} 篇中位 {st.median(x) if x else "無"}' for n,x in (('走流程',[e['24h']['views'] for i,e in led.items() if i in ran and tag.get(i,{}).get('shape')==SHAPE and e['account'] in ACC.values()]),('沒走流程',[e['24h']['views'] for i,e in led.items() if i not in ran and '24h' in e and tag.get(i,{}).get('shape')==SHAPE and e['account'] in ACC.values()])))+' | 走流程要明顯高，每組 30 篇才下結論 |')
    s=lambda x:'—' if x is None or x=='' else str(x)
    o+=[f"| {d['預定']} | {d['帳號']} | {s(d['代號'] or d['主文'][:8].replace(chr(10),' '))} | {d['型態']} | {s(d['原型'])} | {s(d['等級'])} | {s(d['模擬分'])} | {s(d['二選一'])} | {s((d['成效24h'] or {}).get('views'))} | {'、'.join(d['缺']) or '無'} |" for d in sorted(out,key=lambda d:d['預定'])]
    open(f'{L}/全程紀錄.md','w',encoding='utf-8').write('\n'.join(o)+'\n'); print('\n'.join(o[:14]))
if __name__=='__main__': main()
