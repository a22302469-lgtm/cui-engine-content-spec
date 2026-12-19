# 評審考試：評審能不能分辨同帳號兩篇裡哪篇讚多。用法：
#   python3 -I 評審考試.py <素材json> <輸出json> [配對數上限]
# 兩種考法：①直接問「哪篇讚多」（兩種順序各問一次，避免位置偏誤）②用正式評審的四項分數，比總分。
# 亂猜＝50%。另附兩個笨方法當基準：長的贏、短的贏。
import json,sys,os,random,urllib.request,concurrent.futures as cf
D=os.path.dirname(os.path.abspath(__file__))
C=json.load(open(os.path.join(D,'模型配置.json'),encoding='utf-8'))
def call(model,prompt,mt=1200):
    body={"model":model,"messages":[{"role":"user","content":prompt}],"temperature":0,"max_tokens":mt,"reasoning":{"effort":"low"}}
    r=urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",data=json.dumps(body).encode(),
        headers={"Authorization":"Bearer sk-or-v1-dummy","Content-Type":"application/json"})
    for _ in range(2):
        try:
            j=json.load(urllib.request.urlopen(r,timeout=180))
            t=(j["choices"][0]["message"]["content"] or "").strip()
            if t: return t,j.get("usage",{}).get("cost",0)
        except Exception as e: t=str(e)
    return "",0
PAIR="""下面是同一個台灣 Threads 帳號在同一週發的兩篇貼文。其中一篇的讚數是另一篇的 3 倍以上。
你覺得哪一篇讚數比較多？只回答一個字母 A 或 B。

A：
{a}

B：
{b}"""
SCORE="""你是台灣 Threads 爆文評審。不要因為稿子短就扣分：真實爆文常常只有一兩句。
四項各 1–5 分：停下來（滑到第一句會不會停）、爆點（笑點反差或資訊強度）、想回（會不會想留言或標朋友）、像真人（不像 AI、不像廣告）。
只輸出一行 JSON：{{"scores":[停下來,爆點,想回,像真人]}}

貼文：
{t}"""
def pick(txt):
    t=txt.strip().upper()
    return 'A' if t.startswith('A') else 'B' if t.startswith('B') else None
def main():
    src,out=sys.argv[1:3]; n=int(sys.argv[3]) if len(sys.argv)>3 else 999
    pairs=json.load(open(src,encoding='utf-8'))['pairs'][:n]
    hi=lambda p:'a' if p['a']['likes']>p['b']['likes'] else 'b'
    res={"n":len(pairs),"judges":{},"baselines":{}}
    L=lambda p,k:len(p[k]['text'])
    res["baselines"]["長的贏"]=sum((('a' if L(p,'a')>L(p,'b') else 'b')==hi(p)) for p in pairs)/len(pairs)
    res["baselines"]["短的贏"]=1-res["baselines"]["長的贏"]
    cost=0
    for jm in C["judges"]:
        jobs=[]
        for i,p in enumerate(pairs):
            jobs.append((i,'ab',PAIR.format(a=p['a']['text'],b=p['b']['text'])))
            jobs.append((i,'ba',PAIR.format(a=p['b']['text'],b=p['a']['text'])))
        ans={}
        with cf.ThreadPoolExecutor(8) as ex:
            for (i,o,_),(t,c) in zip(jobs,ex.map(lambda j:call(jm,j[2],600),jobs)):
                cost+=c; x=pick(t)
                ans[(i,o)]=None if x is None else ({'A':'a','B':'b'}[x] if o=='ab' else {'A':'b','B':'a'}[x])
        right=0; consistent=0
        for i,p in enumerate(pairs):
            x,y=ans[(i,'ab')],ans[(i,'ba')]
            if x and x==y: consistent+=1; right+= (x==hi(p))
            else: right+=0.5  # 前後矛盾＝等於亂猜
        # 正式四項分數
        posts={}
        for p in pairs:
            for k in 'ab': posts[p[k]['url']]=p[k]['text']
        sc={}
        with cf.ThreadPoolExecutor(8) as ex:
            for u,(t,c) in zip(posts,ex.map(lambda u:call(jm,SCORE.format(t=posts[u])),posts)):
                cost+=c
                try: sc[u]=sum(json.loads(t[t.index('{'):t.rindex('}')+1])["scores"])
                except Exception: sc[u]=None
        r2=0
        for p in pairs:
            sa,sb=sc[p['a']['url']],sc[p['b']['url']]
            if sa is None or sb is None or sa==sb: r2+=0.5
            else: r2+=(('a' if sa>sb else 'b')==hi(p))
        res["judges"][jm]={"直接問哪篇讚多_正確率":right/len(pairs),"兩種順序答案一致率":consistent/len(pairs),
                          "正式四項總分_正確率":r2/len(pairs),"四項分數解析失敗篇數":sum(v is None for v in sc.values())}
    res["cost_usd"]=round(cost,3)
    json.dump(res,open(out,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print(json.dumps(res,ensure_ascii=False,indent=1))
if __name__=="__main__": main()
