# 固定流程（v3）：Claude 本人照 prompts/改寫.txt 寫 3 版 → 每版用 claude 模式送擋稿層並留紀錄 → 排名由 Claude 本人盲選。
# rewrite 模式只在模型配置.json 列了外部模型時才會寫稿（目前沒有）。用法：
#   python3 -I run.py rewrite <帳號代號> <素材檔> <原文讚數>            # Gemini 寫並送擋稿層
#   python3 -I run.py self    <帳號代號> <素材檔或-> <原文讚數或0> <稿件檔> <照發|改寫|原創>  # 12-20 起預設：程式擋稿＋留紀錄，不花錢
#   python3 -I run.py claude  <帳號代號> <素材檔> <原文讚數> <稿件檔>   # 舊：送外部 AI 擋稿（OpenRouter 已不儲值，停用）
# Claude 本人寫稿前，要先讀 prompts/改寫.txt 照著寫，不能自己另訂寫法。
# 素材檔＝原文純文字。結果印成 JSON。金鑰由環境 Network secret 帶入（這裡用假值）。
import json,sys,os,random,urllib.request
D=os.path.dirname(os.path.abspath(__file__))
C=json.load(open(os.path.join(D,'模型配置.json'),encoding='utf-8'))
P=json.load(open(os.path.join(D,'personas.json'),encoding='utf-8'))
R=open(os.path.join(D,'rules.txt'),encoding='utf-8').read()
T=lambda n:open(os.path.join(D,'prompts',n),encoding='utf-8').read()
def call(model,prompt,s):
    body={"model":model,"messages":[{"role":"user","content":prompt}],**s}
    r=urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",data=json.dumps(body).encode(),
        headers={"Authorization":"Bearer sk-or-v1-dummy","Content-Type":"application/json"})
    j=json.load(urllib.request.urlopen(r,timeout=180))
    txt=(j["choices"][0]["message"]["content"] or "").strip(); c=j.get("usage",{}).get("cost",0)
    if not txt and s.get("max_tokens",0)<4000:  # 思考吃光輸出額度時，加大額度重試一次
        t2,c2=call(model,prompt,{**s,"max_tokens":4000}); return t2,c+c2
    return txt,c
def fill(t,**k):
    for a,b in k.items(): t=t.replace("{"+a+"}",str(b))
    return t
def judge(src,cand):
    out=[]
    for jm0 in C["judges_gate_only"]:
        flip=random.random()<0.5; a,b=(cand,src) if flip else (src,cand); v=None; c=0
        for jm in (jm0,C["judge_fallback"]):  # 評審回空白或格式錯，換備用評審
            txt,c1=call(jm,fill(T('評審.txt'),orig_len=len(src),a=a,b=b),C["judge_settings"]); c+=c1
            try: v=json.loads(txt[txt.index('{'):txt.rindex('}')+1]); break
            except Exception: v=None
        if v is None: out.append({"judge":jm0,"error":txt[:200],"cost":c}); continue
        k='A' if flip else 'B'; o='B' if flip else 'A'
        sc=v.get("scores_"+k,[0,0,0,0]); veto=v.get("veto_"+k,"")
        pref=v.get("prefer","")
        lose = pref==o
        ok = not veto  # 擋稿層只看否決；分數與對標只做紀錄（評審考試證明它們排名不準）
        out.append({"judge":jm,"veto":veto,"scores":sc,"loses_to_original":lose,"pass":ok,"cost":c})
    return out
if __name__=="__main__":
    mode,acct,srcf,likes=sys.argv[1:5]
    src=open(srcf,encoding='utf-8').read().strip() if srcf!='-' else ''; res=[]
    if mode=="self":
        sys.path.insert(0,D); from 擋稿 import check
        post=open(sys.argv[5],encoding='utf-8').read().strip(); kind=sys.argv[6] if len(sys.argv)>6 else '原創'
        # 近 7 天的稿＝真的發過的（發文履歷）＋排著要發的（送終審檔）。沒採用的草稿不算，不然改過的稿會被自己的舊版擋掉
        import glob,re,datetime as _dt; LG=os.path.join(os.path.dirname(D),'紀錄'); now=_dt.datetime.now(_dt.timezone.utc)
        AT={'@threadsengine01':'CE','@kp888168':'KP','@hange440':'柚子','@yingwei.security':'YI','@caijiayan509':'佳妍','@lixinyan9696':'李欣妍','@huangxinyan994':'黃欣妍','@nickientingeregu':'昔峻','@otte4195422':'阿哲'}
        rec7=[e['text'] for e in json.load(open(os.path.join(LG,'發文履歷.json'),encoding='utf-8')).values() if AT.get(e['account'])==acct and (now-_dt.datetime.fromisoformat(e['published_at'].replace('Z','+00:00'))).days<7]
        for f in glob.glob(os.path.join(LG,'送終審','*.md')):
            if os.path.basename(f)[:10]<(now-_dt.timedelta(days=7)).date().isoformat(): continue
            for b in re.split(r'^## ',open(f,encoding='utf-8').read(),flags=re.M)[1:]:
                m=re.search(r'```\n(.*?)\n```',b,re.S)
                if b.split(' ')[0]==acct and m and m[1].strip()!=post: rec7.append(m[1])
        v=check(post,src or None,kind,rec7)
        res.append({"writer":"claude-in-session","kind":kind,"post":post,"cost":0,"gate":"程式擋稿","veto":v,
                    "pass":not v,"next":"程式通過後由 Claude 照開工卡三之四審核並排名"})
    if mode=="claude":
        post=open(sys.argv[5],encoding='utf-8').read().strip(); j=judge(src,post)
        res.append({"writer":"claude-in-session","hook":"","post":post,"cost":0,"judges":j,
                    "pass":bool(j) and all(x.get("pass") for x in j)})
    for m,n in (C["versions"].items() if mode=="rewrite" else []):
        if m=="claude-in-session": continue
        for _ in range(n):
            txt,c=call(m,fill(T('改寫.txt'),persona=P[acct],rules=R,likes=likes,orig_len=len(src),source=src),C["writer_settings"])
            post=txt.split("貼文：",1)[-1].strip() if "貼文：" in txt else ""
            hook=txt.split("爆點：",1)[-1].split("\n",1)[0].strip() if "爆點：" in txt else ""
            j=judge(src,post) if post else []
            res.append({"writer":m,"hook":hook,"post":post,"cost":c,"judges":j,
                        "pass":bool(j) and all(x.get("pass") for x in j)})
    # 產線紀錄：每次執行都留一筆，含模型配置版本與指令檔指紋，事後可查是哪一版產出的
    import hashlib,datetime
    fp={n:hashlib.sha256(T(n).encode()).hexdigest()[:10] for n in ('改寫.txt','評審.txt')}
    rec={"time":datetime.datetime.now(datetime.timezone.utc).isoformat(),"mode":mode,"acct":acct,"likes":likes,
         "source":src,"config":C["version"],"prompts":fp,"results":res}
    L=os.path.join(os.path.dirname(D),'紀錄'); os.makedirs(L,exist_ok=True)
    open(os.path.join(L,'產線紀錄.jsonl'),'a',encoding='utf-8').write(json.dumps(rec,ensure_ascii=False)+"\n")
    print(json.dumps(res,ensure_ascii=False,indent=1))
