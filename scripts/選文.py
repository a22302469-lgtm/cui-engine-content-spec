# 每日選文（v1 2026-12-20）。規則依據：S-10 爆發倍數、S-11 抄文只當參考、S-12 外語素材、A-09 七成附圖、W-11 不碰政治。
# 用法：
#   python3 -I 選文.py score <候選.json>            # 算分排序，印出清單，不動任何檔案
#   python3 -I 選文.py save  <候選.json> <代碼...>   # 存原圖、傳 Cloudinary、寫進素材庫
# 候選.json 由 Claude 從 Throk 結果整理（只留需要的欄位），格式：
#   [{"code","lang","likes","posted_ts","caption","author","followers","author_recent_likes":[...],
#     "media":[media01.throk.ai 網址...],"is_reply":false,"copies":null}]
import re,json,sys,os,statistics,time,subprocess,datetime
D=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(D)
SHARED="/mnt/project-files/business/AI寫文資料庫/素材庫"
LIB=os.path.join(SHARED,"矩陣測試素材庫_2026-12-20.json"); IMG=os.path.join(SHARED,"原圖")
CLOUD="https://api.cloudinary.com/v1_1/shfj9wjy/image/upload"; PRESET="ml_default"
BLOCK=["選舉","立委","總統","議員","政黨","民進黨","國民黨","民眾黨","藍白","綠營","統戰","兩岸","共軍","罷免","投票","當選","落選","開票","監票","選情","選前","候選","市長","縣長",
       "賴清德","柯文哲","蔡英文","韓國瑜","黃國昌","馬英九","侯友宜","盧秀燕","蔣萬安","習近平","藍綠","綠共","中共","台獨","九二共識","公投","核四",
       "砍人","虐童","分屍","殺人","兇殺","性侵","自殺","命案","車禍","身亡","遺體","地震","空難","槍擊","詐騙集團","川普","進次郎"]
CELEB_FOLLOWERS=200_000

def ratio(c):
    rec=[x for x in c.get("author_recent_likes") or [] if x is not None]
    if not rec: return None
    m=statistics.median(rec)
    return c["likes"]/max(m,1)

FAM=r"我媽|我爸|老媽|老爸|阿嬤|阿公|奶奶|爺爺|外婆|外公|我姊|我姐|我妹|我哥|我弟|老公|老婆|男友|女友|男朋友|女朋友|兒子|女兒|小孩|姪|阿姨|舅"

def score(c,now):
    why=[]
    if c.get("is_reply"): return None,"是留言不是貼文"
    hit=[w for w in BLOCK if w in c.get("caption","")]
    if hit: return None,"擋：政治／刑案／災難字 "+"、".join(hit)
    if (c.get("followers") or 0)>CELEB_FOLLOWERS: return None,"擋：大帳號（粉絲>20萬），不當範本"
    r=ratio(c)
    if r is None: return None,"缺作者近期讚數，算不出爆發倍數"
    if r<10: return None,f"擋：爆發倍數 {r:.0f} 倍 <10（S-10）"
    s=4 if r>=1000 else 3 if r>=100 else 1; why.append(f"倍數 {r:.0f}")
    if c.get("media"): s+=2; why.append(f"有圖 {len(c['media'])} 張")
    age=(now-c.get("posted_ts",now))/3600
    if age<=48: s+=1; why.append(f"新鮮 {age:.0f} 小時")
    if c.get("lang","zh")!="zh": s+=1; why.append("外語（中文圈較新）")
    cap=c.get("caption","")
    # S-13（12-20 夜間研究，同作者爆文 vs 平常文倍數）
    if re.search(FAM,cap): s+=1; why.append("家人伴侶長輩 2.8 倍")
    if re.search(r"結果|原來|沒想到|竟然|居然",cap): s+=1; why.append("反轉 2.5 倍")
    if re.search(r"按讚|分享|追蹤|http|#",cap): s-=1; why.append("叫人按讚分享或有連結標籤 扣分")
    if c.get("copies") is not None: why.append(f"已被照抄 {c['copies']} 次（只參考）")
    return s,"、".join(why)

def cmd_score(path):
    now=time.time(); out=[]
    for c in json.load(open(path,encoding="utf-8")):
        s,why=score(c,now); out.append((s if s is not None else -1,c,why))
    out.sort(key=lambda x:-x[0])
    for s,c,why in out:
        tag="可用" if s>=0 else "不用"
        print(f"{tag}\t{s}\t{c['code']}\t{c['likes']}讚\t{why}\t{c.get('caption','')[:30].replace(chr(10),' ')}")

def sh(*a): return subprocess.run(a,capture_output=True,text=True).stdout

def cmd_save(path,codes):
    cands={c["code"]:c for c in json.load(open(path,encoding="utf-8"))}
    lib=json.load(open(LIB,encoding="utf-8")); have={x["網址"].rsplit("/",1)[-1] for x in lib["素材"]}
    os.makedirs(IMG,exist_ok=True); now=time.time()
    for code in codes:
        c=cands[code]
        if code in have: print(code,"已在素材庫，略過"); continue
        files=[];urls=[]
        for i,u in enumerate(c.get("media") or [],1):
            f=os.path.join(IMG,f"{code}_{i}.jpg"); sh("curl","-s","-m","60","-o",f,u)
            if not os.path.exists(f) or os.path.getsize(f)<1000: print(code,i,"原圖下載失敗"); continue
            j=json.loads(sh("curl","-s","-m","90","-X","POST",CLOUD,"-F",f"upload_preset={PRESET}",
                            "-F",f"public_id=cui/{code}_{i}","-F",f"file=@{f}") or "{}")
            url=j.get("secure_url")
            if not url: print(code,i,"Cloudinary 上傳失敗",j); continue
            files.append(os.path.relpath(f,SHARED)); urls.append(url.replace("/upload/","/upload/w_1440,q_auto/"))
        if c.get("media") and len(urls)<len(c["media"]): print(code,"圖沒存齊，照發不能用（T-01 補註）")
        r=ratio(c); s,why=score(c,now)
        lib["素材"].append({"讚數級別":"", "讚數":c["likes"], "題材":"", "摘要":c.get("caption","")[:40],
            "網址":"https://threads.com/post/"+code, "發文時間":datetime.datetime.fromtimestamp(c.get("posted_ts",now)).strftime("%Y-%m-%d %H:%M"),
            "過期日":"", "來源":f"Throk 選文.py {datetime.date.today()}", "已使用":False,"使用帳號":"","使用日期":"",
            "類型":"待判（Claude 照 S-07 判）","效期":"","需查證事實":False,"同帳號已用過":[],"最近一次使用日":"",
            "語言":c.get("lang","zh"),"作者粉絲":c.get("followers"),"爆發倍數":round(r) if r else None,"選文分數":s,"選文理由":why,
            "原文全文":c.get("caption",""),"原圖檔":files,"圖片網址":urls,"已被照抄":c.get("copies")})
        print(code,"存好",len(urls),"張圖")
    lib["meta"]["總數"]=len(lib["素材"])
    json.dump(lib,open(LIB,"w",encoding="utf-8"),ensure_ascii=False,indent=1)

if __name__=="__main__":
    m=sys.argv[1]
    if m=="score": cmd_score(sys.argv[2])
    elif m=="save": cmd_save(sys.argv[2],sys.argv[3:])
