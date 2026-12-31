# 每日稽核＋發文履歷。用法：
#   python3 -I 稽核.py <成效快照.json> [今天日期 YYYY-MM-DD]
# 成效快照＝每天由 Claude 用 M 的 get_top_posts（days=8, limit=50, metric=views）讀每個帳號，存成
#   {"抓取時間": "...Z", "粉絲": {"@帳號": 數字}, "accounts": {"@帳號": [M 回傳的 posts...]}}   粉絲＝list_accounts 的 stats.followers
#   "狀態": {"@帳號": "active"}  狀態＝list_accounts 的 status，照抄；不是 active 或帳號不見了就標紅（L-20）
#   text 要存 M 回傳的完整原文，不准寫摘要：摘要對不到產線紀錄，會被誤判成「沒走產線」。
# 這支程式做三件事（都不靠 AI 判斷）：
#   1. 發文履歷：每篇文一筆，記下 24 小時、7 天的成效（第一次看到它滿 24h／7d 時的數字）。
#   2. 稽核：產線帳號發出的文，有沒有對到「產線紀錄」裡擋稿過關的稿；對不到或對到沒過關的就標紅。
#   3. 沒爆檢討（L-07）：每篇滿 24h 的文，跟帳號最近 10 篇瀏覽中位數比，判定 爆／正常／文章問題／帳號問題／帳號未暖。
#   4. 早讀：發了 12–24 小時的文先列出來。自家舊資料：這時的瀏覽已是 38 小時後的 96%（22 篇的中位，最低 61%）；但那 22 篇都是低瀏覽文，CE「阿嬤退炸雞」12 小時 753、23 小時 5.7 萬，會爆的可能更晚才起來。只拿來提早看方向，判定仍等滿 24 小時。
#      晚起來的：滿 24 小時後瀏覽又翻倍而且破 1,000 的另外列，避免被當成低曝光反例。
#   5. 帳號近況：每個帳號最近 7 天和再前 7 天的篇數、瀏覽中位、最高，以及粉絲數（存 紀錄/粉絲數.json）。
#   7. 帳號狀況（L-20）：授權失效、疑似流量下滑（連兩天每天平均都不到再前 7 天中位的一半）、帳號問題；三種任一種，那個帳號暫停導購。
#   6. 四個主力帳號判「爆了」「文章問題」的文，自動收進 素材庫/對照案例庫.jsonl（自家表現好／自家低曝光），原因由週一檢討補。
# 手動發帳號在 紀錄/手動發文帳號.json，格式 {"@帳號":{"起":"YYYY-MM-DD","已確認手動":[文中字串]}}：已確認手動的那幾篇，加上從「起」那天起沒對到產線、網頁排程、M 排程紀錄的貼文標「手動發」，不標紅，也不算進帳號基準與原型成效（Josh 12-25 03:31 按卡：YI 有他或同事自己發的文）。
#   M 排程紀錄（紀錄/M排程紀錄.json）由每次稽核從 紀錄/M排程快照.json 累積；經 M 發出但沒走流程的照樣標紅。
# L-07 門檻（12-25 變更單 L-07a）：滿 24 小時瀏覽 <100 不叫「爆了」；連 3 篇低但最近 48 小時內有文回到基準一半以上，不叫帳號問題。
# 產線帳號清單在 紀錄/產線帳號.json，格式 {"@帳號":"從哪天起 YYYY-MM-DD（台北）"}：從那天起每篇都要走產線，不然標紅；其他帳號只記成效。
# M 網頁排的稿（1 元文、導購串文）看 紀錄/網頁排程.json：同帳號、時間差 15 分鐘內就算我們排的。
import json,sys,os,re,statistics,datetime as dt
D=os.path.dirname(os.path.abspath(__file__)); L=os.path.join(os.path.dirname(D),'紀錄')
os.makedirs(os.path.join(L,'日報'),exist_ok=True)
norm=lambda t:re.sub(r'\s+','',t or '')
def load(p,default):
    return json.load(open(p,encoding='utf-8')) if os.path.exists(p) else default
def T(s): return dt.datetime.fromisoformat(s.replace('Z','+00:00'))

MAIN={'@hange440','@kp888168','@threadsengine01','@yingwei.security'}
def slump(es,day):
    """滿 24 小時的最近兩個發文日（前天、大前天）每天平均都不到再前 7 天中位的一半，回傳說明；手動發的不算，基準不到 20 或不到 3 篇不判"""
    tpe=dt.timezone(dt.timedelta(hours=8)); d={}
    for e in es:
        if "24h" in e and e.get("產線")!="手動發": d.setdefault(T(e["published_at"]).astimezone(tpe).date(),[]).append(e["24h"]["views"])
    b=dt.date.fromisoformat(day)-dt.timedelta(days=2); a=b-dt.timedelta(days=1)
    old=[v for k,vs in d.items() if a-dt.timedelta(days=7)<=k<a for v in vs]
    if a not in d or b not in d or len(old)<3: return None
    base=statistics.median(old); x,y=statistics.mean(d[a]),statistics.mean(d[b])
    if base>=20 and x<base/2 and y<base/2: return f"疑似流量下滑：{a:%m-%d} 平均 {x:.0f}、{b:%m-%d} 平均 {y:.0f}，平常 {base:.0f}"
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
    def via_m(acct,t):  # M 排程 15 分鐘內才算；同帳號另一篇離那筆排程更近，就算那篇的（12-30 YI 手動發 10:35 被 10:40 的排程誤算成 M 發、標紅）
        ts=[T(x["published_at"]) for x in snap["accounts"].get(acct,[])]
        for s in mlog.values():
            if s['account']!=short.get(acct): continue
            st=T(s['publish_at']); d=abs((st-t).total_seconds())
            if d<=900 and all(abs((st-u).total_seconds())>=d for u in ts): return True
        return False
    # 產線紀錄：正規化文字 → 是否過擋稿、寫手、時間
    made={}
    lp=os.path.join(L,'產線紀錄.jsonl')
    if os.path.exists(lp):
        for r in sorted(map(json.loads,open(lp,encoding='utf-8')),key=lambda r:r["time"]):  # 同一篇以發出前最近一次為準（發出後又被拿去測，會因為跟自己重複而不過，12-31 冒出 3 個假紅燈）；檔案會被合併，順序不可靠
            for x in r.get("results",[]):
                if x.get("post"): made.setdefault(norm(x["post"]),[]).append({"pass":x.get("pass"),"writer":x.get("writer"),"time":r["time"],"source":r.get("source","")[:60]})
    alarms=[]; rows=[]
    for acct,posts in snap["accounts"].items():
        for p in posts:
            pid=p["post_id"]; age=(now-T(p["published_at"])).total_seconds()/3600
            e=ledger.setdefault(pid,{"account":acct,"published_at":p["published_at"],"text":p["text"]})
            ms=made.get(norm(p["text"]),[]); m=([x for x in ms if T(x["time"])<=T(p["published_at"])] or ms or [None])[-1]
            e["產線"]= "過擋稿" if m and m["pass"] else ("沒過擋稿" if m else "沒走產線")
            if m: e["寫手"]=m["writer"]
            elif any(a==short.get(acct) and abs((T(p["published_at"])-w).total_seconds())<=900 for a,w in web): e["產線"]="網頁排程稿"
            elif acct in manual and (any(k in p["text"] for k in manual[acct].get("已確認手動",[])) or (T(p["published_at"]).astimezone(tpe).date().isoformat()>=manual[acct]["起"] and not via_m(acct,T(p["published_at"])))): e["產線"]="手動發"
            met={k:p.get(k,0) for k in ("views","likes","replies","reposts","quotes")}
            e["最新"]=dict(met,抓取=snap["抓取時間"],小時=round(age,1))
            if age>=24 and "24h" not in e: e["24h"]=dict(met,小時=round(age,1))
            if age>=168 and "7d" not in e: e["7d"]=dict(met,小時=round(age,1))
            if acct in pipeline_accts and T(p["published_at"]).astimezone(tpe).date().isoformat()>=pipeline_accts[acct] and e["產線"] not in ("過擋稿","網頁排程稿","手動發") and e.get("已警報",day)==day:  # 記第一次標紅的日子，同一天重跑要照樣標，隔天才不重複
                alarms.append(f"{acct} {p['published_at'][:16]}「{norm(p['text'])[:20]}…」：{e['產線']}"); e["已警報"]=day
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
                recover=any(x is not e and x.get("產線")!="手動發" and 0<=(now-T(x["published_at"])).total_seconds()/3600<=48 and x["最新"]["views"]>=base/2 for x in es)
                if v>=2*base and v>=100: e["判定"]="爆了（以這個帳號來說）→ 進範本候選"
                elif v>=2*base: e["判定"]="比平常好，但還太低（滿 24 小時不到 100），不當範本"
                elif len(last3)==3 and all(x<base/2 for x in last3) and recover: e["判定"]="文章問題（連 3 篇低，但最近 48 小時有文回到平常，不是帳號問題）→ 進反例庫，記原因"
                elif len(last3)==3 and all(x<base/2 for x in last3): e["判定"]="帳號問題（連 3 篇低於基準一半）→ 停新寫法，請 Josh 看帳號狀態"
                elif v<base/2: e["判定"]="文章問題 → 進反例庫，記原因"
                else: e["判定"]="正常"
                e["帳號基準"]=base
            rows.append((acct,e))
    for _,e in rows: e["判定日"]=day
    rows=[(e["account"],e) for e in ledger.values() if e.get("判定日")==day]  # 同一天重跑，早上判過的也要列
    json.dump(ledger,open(ledger_p,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    # 判定收進對照案例庫（S-17），同一篇不重複收
    cp=os.path.join(os.path.dirname(L),'素材庫','對照案例庫.jsonl'); cases=[json.loads(l) for l in open(cp,encoding='utf-8') if l.strip()]; seen={c['貼文代碼'] for c in cases}; added=0
    with open(cp,'a',encoding='utf-8') as f:
        for pid,e in ledger.items():
            kind='自家表現好' if e.get('判定','').startswith('爆了') else '自家低曝光' if e.get('判定','').startswith('文章問題') else None
            if not kind or pid in seen or e['account'] not in MAIN or not e['text'].strip(): continue
            c=dict.fromkeys(cases[0]); c.update(貼文代碼=pid,類別=kind,作者=e['account'],讚數=e['24h']['likes'],瀏覽=e['24h']['views'],原文=e['text'],發文日=T(e['published_at']).astimezone(tpe).date().isoformat(),來源='M 後台滿 24 小時',蒐集日=day,文字能獨立=None,帳號基準=e.get('帳號基準'),原因='')
            f.write(json.dumps(c,ensure_ascii=False)+'\n'); added+=1
    # 日報
    out=[f"# 日報 {day}（台北）\n",f"成效抓取時間：{snap['抓取時間']}（M 成效每 30 分鐘更新）\n"]
    out.append("## 稽核\n"+("\n".join("- 🔴 "+a for a in alarms) if alarms else "- 產線帳號沒有發現沒走產線或沒過擋稿的文")+"\n")
    out.append("## 今天新判定的文（滿 24 小時）\n| 帳號 | 發文 | 開頭 | 瀏覽 | 讚 | 留言 | 量測時已發幾小時 | 判定 | 產線 |\n|---|---|---|---|---|---|---|---|---|")
    for acct,e in rows:
        h=e["24h"]; out.append(f"| {acct} | {e['published_at'][5:16]} | {norm(e['text'])[:14]} | {h['views']} | {h['likes']} | {h['replies']} | {h['小時']} | {e['判定']} | {e['產線']} |")
    if not rows: out.append("| — | — | 今天沒有新滿 24 小時的文 | | | | | | |")
    out.append(f"\n今天收進對照案例庫：{added} 篇")
    early=[(a,p,(now-T(p["published_at"])).total_seconds()/3600) for a,ps in snap["accounts"].items() for p in ps]
    early=sorted((x for x in early if 12<=x[2]<24),key=lambda x:-x[1]["views"])
    out+=["\n## 早讀（發了 12–24 小時，多數低瀏覽文這時已跑完九成，爆文可能更晚才起來；只看方向，不下判定）\n| 帳號 | 開頭 | 瀏覽 | 已發幾小時 |\n|---|---|---|---|"]+[f"| {a} | {norm(p['text'])[:14]} | {p['views']} | {h:.0f} |" for a,p,h in early]
    late=sorted((e for e in ledger.values() if "24h" in e and e["最新"]["views"]>=1000 and e["最新"]["views"]>=2*e["24h"]["views"]),key=lambda e:-e["最新"]["views"])
    if late: out+=["\n## 晚起來的（滿 24 小時後瀏覽又翻倍、破 1,000；上面的判定只看 24 小時，這些不能當反例）\n| 帳號 | 開頭 | 24 小時 | 現在 | 24 小時判定 |\n|---|---|---|---|---|"]+[f"| {e['account']} | {norm(e['text'])[:14]} | {e['24h']['views']} | {e['最新']['views']} | {e.get('判定','')} |" for e in late]
    fp=os.path.join(L,'粉絲數.json'); fans=load(fp,{})
    if snap.get("粉絲"): fans[day]=snap["粉絲"]; json.dump(dict(sorted(fans.items())),open(fp,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    else: out.append("\n- 🟡 快照沒有「粉絲」，這天的粉絲數沒記到")
    # 帳號狀況（L-20）
    state=snap.get("狀態"); prev=[d for d in sorted(fans) if d<day and fans[d]]; bad={}
    if state is None: out.append("\n- 🟡 快照沒有「狀態」，今天沒查到帳號授權")
    else:
        for a in sorted(set(state)|set(snap["accounts"])|set(fans[prev[-1]] if prev else [])):
            if state.get(a)!="active": bad.setdefault(a,[]).append(f"🔴 疑似要重新授權（M 狀態：{state[a]}）" if a in state else "🔴 從 M 的帳號清單消失")
    for a in sorted(set(snap["accounts"])):
        es=by.get(a,[]); w=slump(es,day)
        if w: bad.setdefault(a,[]).append("🟡 "+w)
        j=[e for e in es if e.get("判定") and e.get("產線")!="手動發"]
        if j and j[-1]["判定"].startswith("帳號問題"): bad.setdefault(a,[]).append("🔴 最近一篇判定是帳號問題（連 3 篇低於平常一半）")
    out.append("\n## 帳號狀況（L-20）\n"+("\n".join(f"- {a}：{'；'.join(w)}" for a,w in bad.items()) or "- 沒有異常")+"\n- 導購暫停："+("、".join(bad) or "無"))
    def week(es,a,b):
        v=[e["24h"]["views"] for e in es if "24h" in e and a<=(now-T(e["published_at"])).days<b]
        return f"{len(v)} 篇／{statistics.median(v):.0f}／{max(v)}" if v else "—"
    def total(es): return sum((e.get("最新") or {}).get("views") or 0 for e in es if 0<=(now-T(e["published_at"])).days<7)  # 瀏覽有沒有換到粉絲：和左邊的粉絲變化一起看
    past=[d for d in sorted(fans) if d<=(dt.date.fromisoformat(day)-dt.timedelta(days=7)).isoformat()]; first=past[-1] if past else min(fans,default=None)
    out.append("\n## 帳號近況（篇數／瀏覽中位／最高（滿 24 小時那一刻），滿 24 小時的文）\n| 帳號 | 最近 7 天 | 再前 7 天 | 粉絲 | 粉絲變化 | 最近 7 天總瀏覽 |\n|---|---|---|---|---|---|")
    for a in sorted(by,key=lambda a:-(fans.get(day,{}).get(a) or 0)):
        f=fans.get(day,{}).get(a); f0=fans.get(first,{}).get(a) if first else None
        out.append(f"| {a} | {week(by[a],0,7)} | {week(by[a],7,14)} | {'—' if f is None else f} | {'—' if f is None or f0 is None or first==day else f'{f-f0:+d}（從 {first}）'} | {total(by[a])} |")
    open(os.path.join(L,'日報',f'{day}.md'),'w',encoding='utf-8').write("\n".join(out)+"\n")
    print("\n".join(out))
if __name__=="__main__": main()
