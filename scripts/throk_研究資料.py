#!/usr/bin/env python3
"""用 Throk REST API 撈研究資料（爆文／作者對照組／穩定帳號），直接寫成 JSONL。
需求：環境已放行 premium-api.throk.ai，且把 Throk API 金鑰存成 Network secret（主機 premium-api.throk.ai、標頭 Authorization: Bearer sk-throk-…）。
用法：python3 -I throk_研究資料.py [輸出資料夾] [點數上限]
預設輸出 /mnt/project-files/business/AI寫文資料庫/研究資料/，上限 4000 點。可重跑：已抓過的作者會跳過。
"""
import json, os, sys, time, statistics, urllib.request, urllib.parse
BASE = "https://premium-api.throk.ai"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/mnt/project-files/business/AI寫文資料庫/研究資料/"
CAP = int(sys.argv[2]) if len(sys.argv) > 2 else 4000
os.makedirs(OUT, exist_ok=True)
spent = 0
LOG = open(os.path.join(OUT, "撈取紀錄.txt"), "a")

def api(path, params):
    global spent
    q = urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(f"{BASE}{path}?{q}", headers={"Authorization": "Bearer dummy-replaced-by-proxy", "User-Agent": "curl/8.5.0", "Accept": "application/json"})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.load(r)
            c = d.get("credits_consumed") or (d.get("metadata") or {}).get("credits_consumed") or 0
            spent += c
            LOG.write(f"{time.strftime('%F %T')} {path} {q[:120]} credits={c} total={spent}\n"); LOG.flush()
            return d
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503): time.sleep(5 * (i + 1)); continue
            raise SystemExit(f"API 錯誤 {e.code}: {e.read()[:300]}")
    raise SystemExit("API 一直失敗，停止")

# 政治、刑案、名人粗篩（分析那邊還會再用 AI 判一次）
BLOCK = ["沈伯洋","蔣萬安","賴清德","蔡英文","柯文哲","黃國昌","民進黨","國民黨","民眾黨","立法院","立委","議員","市長","總統","選舉","選票","罷免","政府","政策","青鳥","小水滴","洋流","藍白","台派","統戰","中共","共產黨","習近平","川普","八炯","國安","兩岸","統一","台獨",
         "殺人","命案","兇手","性侵","詐騙集團","判刑","判決","無期徒刑","死刑","起訴","檢察官","法院","警方","逮捕","遇害","身亡"]
def bad(t): return any(w in (t or "") for w in BLOCK)

def nmedia(p):
    m = p.get("media_url")
    if not m: return 0
    return len(m) if isinstance(m, list) else 1

def row(p, u, followers=None):
    return {"code": p.get("code"), "lang": "zh-Hant", "likes": p.get("like_count"), "replies": p.get("reply_count"),
            "reshares": p.get("reshare_count"), "posted_ts": p.get("post_timestamp"), "caption": p.get("caption"),
            "is_reply": p.get("is_reply", False), "has_media": nmedia(p), "author": (u or {}).get("username"), "followers": followers}

# ---------- A. 爆文 ----------
A_PATH = os.path.join(OUT, "爆文.jsonl")
A = {}
if os.path.exists(A_PATH):
    for l in open(A_PATH): r = json.loads(l); A[r["code"]] = r
now = int(time.time()); start = now - 30 * 86400
A_BUDGET = int(CAP * 0.72)
def add(items):
    for it in items:
        p, u = it.get("post", it), it.get("user") or {}
        if p.get("is_reply") or (p.get("like_count") or 0) < 1000 or bad(p.get("caption")): continue
        A.setdefault(p["code"], row(p, u))
if len(A) < 1500:
    # 1) 熱門串文：每 3 天一窗、每窗 100 篇（70+2×70=210 點）
    for w0 in range(start, now, 3 * 86400):
        if spent > A_BUDGET * 0.4: break
        d = api("/post/hot", {"size": 100, "from_timestamp": w0, "to_timestamp": min(w0 + 3 * 86400, now), "sort": "like:desc", "language": "zh-Hant"})
        add(d.get("content", []))
    # 2) 生活關鍵字：讚數由高到低翻頁，碰到 1000 讚以下就換下一組
    groups = [["家人","我媽","我爸","阿嬤","阿公","媽媽","爸爸"], ["小孩","兒子","女兒","老婆","老公","男友","女友"],
              ["貓","狗","毛孩"], ["老闆","同事","主管","上班","客人"], ["早餐","捷運","超商","全聯","好市多","便當"],
              ["室友","朋友","同學","老師","學校"], ["冷知識","原來","居然","竟然","才知道"]]
    for g in groups:
        page = 1
        while spent < A_BUDGET and len(A) < 1700:
            d = api("/post/search", {"keywords": g, "size": 100, "page": page, "from_timestamp": start, "include_details": "true",
                                     "sort": "like:desc", "language": "zh-Hant", "post_type": "thread"})
            c = d.get("content", [])
            add(c)
            if not c or min((x["post"].get("like_count") or 0) for x in c) < 1000: break
            page += 1
with open(A_PATH, "w") as f:
    for r in A.values(): f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("A 爆文", len(A), "篇，累計點數", spent)

# ---------- B. 作者 ----------
B_PATH = os.path.join(OUT, "作者.jsonl")
B = {}
if os.path.exists(B_PATH):
    for l in open(B_PATH): r = json.loads(l); B[r["author"]] = r
top_authors = []
for r in sorted(A.values(), key=lambda x: -(x["likes"] or 0)):
    if r["author"] and r["author"] not in top_authors: top_authors.append(r["author"])
    if len(top_authors) >= 300: break
with open(B_PATH, "a") as f:
    for a in top_authors:
        if a in B or spent >= CAP - 300: continue
        d = api(f"/user/{urllib.parse.quote(a)}", {"num_threads": 10, "num_replies": 0})
        u = d.get("user") or {}
        rec = {"author": a, "followers": u.get("follower_count"),
               "recent": [{"code": t.get("code"), "likes": t.get("like_count"), "caption": t.get("caption"), "has_media": nmedia(t), "posted_ts": t.get("post_timestamp")} for t in d.get("threads", [])]}
        B[a] = rec; f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
# 回填 A 的粉絲數，粉絲 > 20 萬的移出 A
for r in A.values():
    if r["author"] in B: r["followers"] = B[r["author"]]["followers"]
A = {k: v for k, v in A.items() if not (v["followers"] and v["followers"] > 200000)}
with open(A_PATH, "w") as f:
    for r in A.values(): f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("B 作者", len(B), "人；A 去掉 20 萬粉以上後", len(A), "篇；累計點數", spent)

# ---------- C. 穩定帳號 ----------
C_PATH = os.path.join(OUT, "穩定帳號.jsonl")
done = set()
if os.path.exists(C_PATH):
    for l in open(C_PATH): done.add(json.loads(l)["author"])
cand = []
for a, rec in B.items():
    if rec["followers"] and rec["followers"] > 200000: continue
    ls = [t["likes"] or 0 for t in rec["recent"]]
    if len(ls) < 6: continue
    med = max(statistics.median(ls), 1)
    hits = sum(1 for x in ls if x >= 10 * med)
    if hits >= 2: cand.append((hits, a))
cand = [a for _, a in sorted(cand, reverse=True)][:40]
with open(C_PATH, "a") as f:
    for a in cand:
        if a in done or spent >= CAP: continue
        d = api(f"/user/{urllib.parse.quote(a)}", {"num_threads": 25, "num_replies": 0})
        u = d.get("user") or {}
        rec = {"author": a, "followers": u.get("follower_count"),
               "recent": [{"code": t.get("code"), "likes": t.get("like_count"), "replies": t.get("reply_count"), "caption": t.get("caption"), "has_media": nmedia(t), "posted_ts": t.get("post_timestamp")} for t in d.get("threads", [])]}
        f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
print("C 穩定帳號候選", len(cand), "人；本次共花", spent, "點")
bal = api("/balance", {})
print("剩餘點數", bal)
