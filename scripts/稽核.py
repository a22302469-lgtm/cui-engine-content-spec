# 每日稽核＋發文履歷。用法：
#   python3 -I 稽核.py <成效快照.json> [今天日期 YYYY-MM-DD]
# 成效快照＝每天由 Claude 用 M 的 get_top_posts（days=8, limit=50, metric=views）讀每個帳號，存成
#   {"抓取時間": "...Z", "accounts": {"@帳號": [M 回傳的 posts...]}}
# 這支程式做三件事（都不靠 AI 判斷）：
#   1. 發文履歷：每篇文一筆，記下 24 小時、7 天的成效（第一次看到它滿 24h／7d 時的數字）。
#   2. 稽核：產線帳號發出的文，有沒有對到「產線紀錄」裡擋稿過關的稿；對不到或對到沒過關的就標紅。
#   3. 沒爆檢討（L-07）：每篇滿 24h 的文，跟帳號最近 10 篇瀏覽中位數比，判定 爆／正常／文章問題／帳號問題／帳號未暖。
# 手動發帳號在 紀錄/手動發文帳號.json，格式 {"@帳號":{"起":"YYYY-MM-DD","已確認手動":[文中字串]}}：已確認手動的那幾篇，加上從「起」那天起沒對到產線、網頁排程、M 排程紀錄的貼文標「手動發」，不標紅，也不算進帳號基準與原型成效（Josh 12-25 03:31 按卡：YI 有他或同事自己發的文）。
#   M 排程紀錄（紀錄/M排程紀錄.json）由每次稽核從 紀錄/M排程快照.json 累積；經 M 發出但沒走流程的照樣標紅。
# 產線帳號清單在 紀錄/產線帳號.json，格式 {"@帳號":"從哪天起 YYYY-MM-DD（台北）"}：從那天起每篇都要走產線，不然標紅；其他帳號只記成效。
# M 網頁排的稿（1 元文、導購串文）看 紀錄/網頁排程.json：同帳號、時間差 15 分鐘內就算我們排的。
import json,sys,os,re,statistics,datetime as dt
D=os.path.dirname(os.path.abspath(__file__)); L=os.path.join(os.path.dirname(D),'紀錄')
os.makedirs(os.path.join(L,'日報'),exist_ok=True)
norm=lambda t:re.sub(r'\s+','',t or '')
def load(p,default):
    return json.load(open(p,encoding='utf-8')) if os.path.exists(p) else default
def T(s): return dt.datetime.fromisoformat(s.replace('Z','+00:00'))

def main():
    snap=json.load(open(sys.argv[1],encoding='utf-8'))
    now=T(snap["抓取時間"]); day=sys.argv[2] if len(sys.argv)>2 else now.astimezone(dt.timezone(dt.timedelta(hours=8))).date().isoformat()
    ledger_p=os.path.join(L,'發文履歷.json'); ledger=load(ledger_p,{})
    pipeline_accts=load(os.path.join(L,'產線帳號.json'),{})
    tpe=dt.timezone(dt.timedelta(hours=8)); short={'@threadsengine01':'CE','@kp888168':'KP','@hange440':'柚子','@yingwei.security':'YI','@caijiayan509':'佳妍'}
    web=[(w['acct'],T(w['when'])) for w in load(os.path.join(L,'網頁排程.json'),[])]
    manual=load(os.path.join(L,'手動發文帳號.json'),{})
    mlog_p=os.path.join(L,'M排程紀錄.json'); mlog=load(mlog_p,{})
    for s in load(os.path.join(L,'M排程快照.json'),{}).get('schedules',[]): mlog[s['id']]={'account':s['account'],'publish_at':s['publish_at']}
    json.dump(mlog,open(mlog_p,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    via_m=lambda acct,t:any(s['account']==short.get(acct) and abs((T(s['publish_at'])-t).total_seconds())<=900 for s in mlog.values())
    # 產線紀錄：正規化文字 → 是否過擋稿、寫手、時間
    made={}
    lp=os.path.join(L,'產線紀錄.jsonl')
    if os.path.exists(lp):
        for line in open(lp,encoding='utf-8'):
            r=json.loads(line)
            for x in r.get("results",[]):
                if x.get("post"): made[norm(x["post"])]={"pass":x.get("pass"),"writer":x.get("writer"),"time":r["time"],"source":r.get("source","")[:60]}
    alarms=[]; rows=[]
    for acct,posts in snap["accounts"].items():
        for p in posts:
            pid=p["post_id"]; age=(now-T(p["published_at"])).total_seconds()/3600
            e=ledger.setdefault(pid,{"account":acct,"published_at":p["published_at"],"text":p["text"]})
            m=made.get(norm(p["text"]))
            e["產線"]= "過擋稿" if m and m["pass"] else ("沒過擋稿" if m else "沒走產線")
            if m: e["寫手"]=m["writer"]
            elif any(a==short.get(acct) and abs((T(p["published_at"])-w).total_seconds())<=900 for a,w in web): e["產線"]="網頁排程稿"
            elif acct in manual and (any(k in p["text"] for k in manual[acct].get("已確認手動",[])) or (T(p["published_at"]).astimezone(tpe).date().isoformat()>=manual[acct]["起"] and not via_m(acct,T(p["published_at"])))): e["產線"]="手動發"
            met={k:p.get(k,0) for k in ("views","likes","replies","reposts","quotes")}
            e["最新"]=dict(met,抓取=snap["抓取時間"],小時=round(age,1))
            if age>=24 and "24h" not in e: e["24h"]=dict(met,小時=round(age,1))
            if age>=168 and "7d" not in e: e["7d"]=dict(met,小時=round(age,1))
            if acct in pipeline_accts and T(p["published_at"]).astimezone(tpe).date().isoformat()>=pipeline_accts[acct] and e["產線"] not in ("過擋稿","網頁排程稿","手動發") and not e.get("已警報"):
                alarms.append(f"{acct} {p['published_at'][:16]}「{norm(p['text'])[:20]}…」：{e['產線']}"); e["已警報"]=True
    # 沒爆檢討（L-07）
    by={}
    for pid,e in ledger.items(): by.setdefault(e["account"],[]).append(e)
    for acct,es in by.items():
        es.sort(key=lambda e:e["published_at"])
        for i,e in enumerate(es):
            if "24h" not in e: continue
            if e.get("產線")=="手動發":
                if not e.get("判定","").startswith("手動發"): e["判定"]="手動發（不評，成績分開看）"; rows.append((acct,e))
                continue
            if "判定" in e: continue
            prev=[x["24h"]["views"] for x in es[:i] if "24h" in x and x.get("產線")!="手動發"][-10:]
            v=e["24h"]["views"]
            if len(prev)<3: e["判定"]="樣本不足（帳號前 3 篇不判定）"
            elif max(prev+[v])<20: e["判定"]="帳號未暖（不評文章好壞，只看互動率）"
            else:
                base=statistics.median(prev); last3=[x["24h"]["views"] for x in es[max(0,i-2):i+1] if "24h" in x]
                if v>=2*base: e["判定"]="爆了（以這個帳號來說）→ 進範本候選"
                elif len(last3)==3 and all(x<base/2 for x in last3): e["判定"]="帳號問題（連 3 篇低於基準一半）→ 停新寫法，請 Josh 看帳號狀態"
                elif v<base/2: e["判定"]="文章問題 → 進反例庫，記原因"
                else: e["判定"]="正常"
                e["帳號基準"]=base
            rows.append((acct,e))
    json.dump(ledger,open(ledger_p,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    # 日報
    out=[f"# 日報 {day}（台北）\n",f"成效抓取時間：{snap['抓取時間']}（M 成效每 30 分鐘更新）\n"]
    out.append("## 稽核\n"+("\n".join("- 🔴 "+a for a in alarms) if alarms else "- 產線帳號沒有發現沒走產線或沒過擋稿的文")+"\n")
    out.append("## 今天新判定的文（滿 24 小時）\n| 帳號 | 發文 | 開頭 | 瀏覽 | 讚 | 留言 | 量測時已發幾小時 | 判定 | 產線 |\n|---|---|---|---|---|---|---|---|---|")
    for acct,e in rows:
        h=e["24h"]; out.append(f"| {acct} | {e['published_at'][5:16]} | {norm(e['text'])[:14]} | {h['views']} | {h['likes']} | {h['replies']} | {h['小時']} | {e['判定']} | {e['產線']} |")
    if not rows: out.append("| — | — | 今天沒有新滿 24 小時的文 | | | | | | |")
    open(os.path.join(L,'日報',f'{day}.md'),'w',encoding='utf-8').write("\n".join(out)+"\n")
    print("\n".join(out))
if __name__=="__main__": main()
