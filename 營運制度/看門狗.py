# 看門狗：查「該做的例行有沒有真的產出」「排定的稿有沒有真的發」「佇列有沒有過期」。只看證據，不看誰說做完了。
# 用法：python3 -I 看門狗.py <快照.json> [現在時間 ISO，測試用]
# 快照由巡查的對話用工具讀好存檔（缺哪一項就標 🟡 查不到，不會當成正常）：
#   {"抓取時間":"...Z",
#    "排程":{"trig_...":{"enabled":true,"last_fired_at":"...Z"}},          ← 排程清單裡 enabled 的每日／每週排程全部放
#    "主表L1":"主表「Claude 排程」L1 全文", "導購報表最後回覆":"...Z",      ← 該串最後一則回報的時間
#    "已發":[["M 編號","Threads 編號"],...], "已發起點":"...Z", "事件筆數":45,   ← M list_events 近 48 小時的 post.published：
#    "海巡":{"CE":{"enabled":true,"keywords":[...],"review_before_reply":false,"daily_cap":10,"persona":"..."},...},  ← M get_cloud_patrol 原樣，四個主力帳號
#    "發文失敗":["帳號 時間 原因",...]}                                       data.post_id、data.threads_post_id；筆數照 M 回傳的 count 填（含失敗），用來抓抄漏
# 重跑某一次（先 pip install -q opencc-python-reimplemented，沒裝會多一個假紅燈）：tar xzf <時間>_當時資料.tar.gz -C 空資料夾；CUI_ROOT=那個資料夾 python3 -I 那個資料夾/business/AI寫文資料庫/營運制度/看門狗.py <時間>.json <時間，例 2026-12-26T12:19:00+08:00>
# 結束碼 1＝有 🔴。
import json,sys,os,re,tarfile,datetime as dt
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); R=os.environ.get('CUI_ROOT','/mnt/project-files')
S=os.path.join(R,'governance/營運制度'); TPE=dt.timezone(dt.timedelta(hours=8))
T=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(TPE)
HAND=('@yingwei.security',)   # Josh 12-25 03:31：YI 不是經 M 發的那幾篇是他或同事手動發的
def last_due(r,now):
    """最近一次「排定時間＋寬限」已經過了的那一次"""
    h,m=map(int,r['時間'].split(':'))
    for k in range(8):
        t=(now-dt.timedelta(days=k)).replace(hour=h,minute=m,second=0,microsecond=0)
        if t+dt.timedelta(minutes=r['寬限'])<=now and t.isoweekday() in r.get('星期',range(1,8)): return t
def fill(s,t):
    n=t+dt.timedelta(days=1)
    return s.replace('{D+1}',f'{n:%Y-%m-%d}').replace('{D}',f'{t:%Y-%m-%d}').replace('{md}',f'{t:%m-%d}').replace('{m/d}',f'{t:%m/%d}')
def hits(s,t,text):
    """text 裡有幾筆 s；月日有沒有補 0 都算（01-01 也可以寫 1-1，但 1-1 不會算到 1-12）"""
    s=re.escape(fill(s.replace('{md}','\0').replace('{m/d}','\1'),t))
    for k,c in (('\0','-'),('\1','/')): s=s.replace(re.escape(k),rf'(?<!\d)0?{t.month}{c}0?{t.day}(?!\d)')
    return len(re.findall(s,text))
def proof(e,t,snap):
    """回傳 (狀態, 說明)；狀態 ok／缺／查不到"""
    if '檔案' in e:
        p=os.path.join(R,fill(e['檔案'],t)); name=os.path.basename(p)
        if not os.path.exists(p): return '缺',f'沒有 {name}'
        n=hits(e['含'],t,open(p,encoding='utf-8').read()) if e['含'] else 1; need=e.get('至少',1)
        if n>=need: return 'ok',f"{e['報數']} {n} 則" if '報數' in e else ''
        if e.get('可晚一天') and proof({k:v for k,v in e.items() if k!='可晚一天'},t-dt.timedelta(days=1),snap)[0]=='ok':   # 報表還沒出、照指示隔天補：第一天黃，連兩天沒有才紅
            return '查不到',f'{name} 沒有 {t:%m-%d} 的數字，前一天有，隔天要補；連兩天沒有就算缺'
        return ('查不到' if '可以沒有' in e else '缺'),f'{name} 裡 {t:%m-%d} 的紀錄只有 {n} 筆，至少要 {need}'+('，'+e['可以沒有'] if '可以沒有' in e else '')
    v=snap.get(e['快照'])
    if not v: return '查不到',f'快照沒有「{e["快照"]}」'
    if e.get('晚於排定'): return ('ok','') if T(v)>=t-dt.timedelta(minutes=5) else ('缺',f'最後一次是 {T(v):%m-%d %H:%M}')
    return ('ok','') if hits(e['含'],t,v) else ('查不到' if '可以沒有' in e else '缺',f'{e["快照"]} 找不到「{fill(e["含"],t)}」'+('，'+e['可以沒有'] if '可以沒有' in e else ''))
def routines(snap,now):
    out=[]; cfg=json.load(open(os.path.join(H,'例行清單.json'),encoding='utf-8'))['例行']; trig=snap.get('排程')
    for r in cfg:
        t=last_due(r,now); tag=f"{r['名稱']}（{t:%m-%d %H:%M}，{r['負責']}）"; s=(trig or {}).get(r['排程'])
        if trig is None: out.append(('🟡',f'{tag}：快照沒有排程清單，查不到')); continue
        if not s: out.append(('🔴',f'{tag}：排程不見了')); continue
        if not s['enabled']: out.append(('🔴',f'{tag}：排程被關掉')); continue
        fired=s.get('last_fired_at') and T(s['last_fired_at'])>=t-dt.timedelta(minutes=5)
        res=[proof(e,t,snap) for e in r['證據']]; bad=[x[1] for x in res if x[0]=='缺']; unk=[x[1] for x in res if x[0]=='查不到']; cnt=[x[1] for x in res if x[0]=='ok' and x[1]]
        if cnt: tag+='［新增 '+'、'.join(cnt)+'］'
        if bad: out.append(('🔴',f"{tag}：{'有叫醒但沒產出' if fired else '沒有叫醒'}，{'；'.join(bad+unk)}"+('（這項要 Josh 電腦開著）' if r['要電腦'] else '')))
        elif not fired: out.append(('🟡',f'{tag}：這次沒有叫醒紀錄'))
        elif unk: out.append(('🟡',f"{tag}：{'；'.join(unk)}"))
        else: out.append(('✅',tag+('' if r['證據'] else '：只確認有叫醒，'+r['只看排程'])))
    known={r['排程'] for r in cfg}
    out+=[('🟡',f'有一個沒登記的例行排程 {i}（{v.get("name","")}），請補進例行清單') for i,v in (trig or {}).items() if i not in known and v['enabled'] and not v.get('制度自己的')]
    return out
def planned(now):
    """應該發的稿：送終審檔＋網頁排的稿（1 元文、導購）"""
    for k in (1,0):
        d=now-dt.timedelta(days=k); p=os.path.join(R,f'business/AI寫文資料庫/紀錄/送終審/{d:%Y-%m-%d}.md')
        if os.path.exists(p):
            for a,h,m,i in re.findall(r'^## (\S+) (\d\d):(\d\d)（.*?M id：(\S+)',open(p,encoding='utf-8').read(),re.M):
                yield a,d.replace(hour=int(h),minute=int(m),second=0,microsecond=0),i
    p=os.path.join(R,'business/AI寫文資料庫/紀錄/網頁排程.json')
    if os.path.exists(p):
        for w in json.load(open(p,encoding='utf-8')): yield w['acct'],T(w['when']),w['id']
def posts(snap,now):
    if '已發' not in snap: return [('🟡','快照沒有 M 發文紀錄，查不到有沒有漏發')]
    fail=snap.get('發文失敗',[]); out=[('🔴','發文失敗：'+x) for x in fail]; since=T(snap['已發起點']); n=0
    if snap.get('事件筆數')!=len(snap['已發'])+len(fail): out.append(('🔴',f"快照抄漏：M 回傳 {snap.get('事件筆數')} 筆，快照有 {len(snap['已發'])+len(fail)} 筆，請重抄"))
    mid={x[0] for x in snap['已發']}; tid={x[1] for x in snap['已發']}
    for a,w,i in planned(now):
        if not max(since,now-dt.timedelta(hours=40))<w<now-dt.timedelta(minutes=20): continue
        if re.fullmatch(r'\w{20}',i): n+=1
        else: out.append(('🟡',f'{a} {w:%m-%d %H:%M} 沒有記 M 編號，無法核對有沒有發')); continue
        if i not in mid: out.append(('🔴',f'{a} {w:%m-%d %H:%M} 該發沒發（M 編號 {i}）'))
    out.append(('✅',f'核對了 {n} 篇應該發的稿') if n else ('🟡','這次沒有到時間、可以核對的稿'))
    # 多出來的：帳號上有、M 沒有發過（M-01）。用最新一份成效快照
    D=os.path.join(R,'business/AI寫文資料庫/紀錄/成效快照'); f=sorted(x for x in os.listdir(D) if x.endswith('.json')) if os.path.isdir(D) else []
    if not f: return out+[('🟡','沒有成效快照，查不到有沒有來路不明的貼文')]
    s=json.load(open(os.path.join(D,f[-1]),encoding='utf-8')); m=0
    for a,P in s['accounts'].items():
        for x in P:
            if T(x['published_at'])<=since: continue
            m+=1
            if x['post_id'] in tid: continue
            name=f"{a} {T(x['published_at']):%m-%d %H:%M}「{re.sub(chr(10),' ',x['text'])[:14]}」不是經 M 發的"
            out.append(('✅',name+'（手動發）') if a in HAND else ('🔴',name+'，來源不明'))
    return out+[('✅' if m else '🟡',f'成效快照 {f[-1][:-5]} 裡比對了 {m} 篇有沒有來路不明的貼文')]
def queue(now):
    p=os.path.join(S,'佇列.json')
    if not os.path.exists(p): return [('🔴','佇列.json 不見了')]
    out=[]; q=json.load(open(p,encoding='utf-8'))['項目']; day=now.date(); D=dt.date.fromisoformat
    for x in q:
        tag=f"#{x['編號']} {x['事項']}"
        if x['狀態']=='完成':
            if not x.get('證據'): out.append(('🔴',f'{tag}：寫完成但沒有證據'))
            if len(x.get('二次審查',''))<8: out.append(('🔴',f'{tag}：寫完成但沒做二次審查（P-06）'))
            continue
        if x.get('期限'):
            left=(D(x['期限'])-day).days
            if left<0: out.append(('🔴',f'{tag}：過期 {-left} 天')); continue
            if left<=x.get('提前提醒',2): out.append(('🟡',f'{tag}：剩 {left} 天'))
        if x['狀態']=='進行中' and (day-D(x['更新日'])).days>4: out.append(('🟡',f'{tag}：進行中但 {(day-D(x["更新日"])).days} 天沒動'))
    return out+[('✅',f"佇列：{'、'.join(f'{s} {sum(x["狀態"]==s for x in q)}' for s in ('待辦','進行中','等 Josh','完成'))}")]
KEYS=re.compile(r'sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|AKIA[0-9A-Z]{16}|AIza[\w-]{35}|xox[abprs]-[\w-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY')
def exposed(root=os.path.dirname(H)):
    """倉庫是公開的（Josh 12-25 03:52 同意維持），所以每天查有沒有金鑰混進來；只報檔名，不印內容"""
    bad=[]; n=0
    for d,ds,fs in os.walk(root):
        ds[:]=[x for x in ds if x not in ('.git','__pycache__')]
        for f in fs:
            p=os.path.join(d,f)
            if os.path.getsize(p)>5_000_000: continue
            n+=1
            if KEYS.search(open(p,encoding='utf-8',errors='ignore').read()): bad.append(os.path.relpath(p,root))
    return [('🔴',f'{x} 裡有像金鑰的字串，倉庫是公開的，要立刻移除並換掉那把金鑰') for x in bad] or [('✅',f'掃過 {n} 個檔，沒有像金鑰的字串')]
def second(snap,now):
    """二次審查（P-06）：昨天叫醒過的例行，有沒有在當天的紀錄留一行"""
    d=now.date()-dt.timedelta(days=1); trig=snap.get('排程') or {}
    if d<dt.date(2026,12,25): return []
    p=os.path.join(S,f'二次審查/{d}.md'); s=open(p,encoding='utf-8').read() if os.path.exists(p) else ''
    cfg=json.load(open(os.path.join(H,'例行清單.json'),encoding='utf-8'))['例行']
    # 12-25 凌晨才上路，04:03 以前跑的不算
    due=[r for r in cfg if r['排程'] in trig and trig[r['排程']]['enabled'] and d.isoweekday() in r.get('星期',range(1,8)) and (d>dt.date(2026,12,25) or r['時間']>'04:03')]
    # 只看每行開頭 40 字（去掉寫紀錄的時間）；「23:13 例行」「15:47＋20:34」兩種寫法也算
    heads=[h for h in (re.sub(r'^- (\d\d:\d[\dx]｜)?','',l)[:40] for l in s.splitlines()) if '例行' in h]
    miss=[r for r in due if not any(r['時間'] in h for h in heads)]
    return [('🟡',f"{d:%m-%d} {r['名稱']}（{r['時間']}，{r['負責']}）沒有二次審查紀錄") for r in miss]+[('✅' if s else '🔴',f"{d:%m-%d} 二次審查紀錄 {s.count(chr(10)+'- ')+s.startswith('- ')} 筆")]
def rounds(now):
    """全面檢查：有沒有按時做、有沒有一直看同樣的角度、上一輪的改善有沒有回頭驗"""
    p=os.path.join(S,'全面檢查/檢查地圖.json')
    if not os.path.exists(p): return [('🔴','檢查地圖.json 不見了')]
    R_=json.load(open(p,encoding='utf-8'))['輪次']; D=dt.date.fromisoformat; day=now.date(); last=R_[-1]; out=[]
    if (day-D(last['日期'])).days>last.get('隔幾天',8): out.append(('🔴',f"全面檢查上一輪是 {last['日期']}，超過 {last.get('隔幾天',8)} 天沒做"))
    seen={a for r in R_[-8:-1] for a in r['角度']}; new=[a for a in last['角度'] if a not in seen]
    if len(new)<3: out.append(('🔴',f"第 {last['輪']} 輪只有 {len(new)} 個新角度，至少要 3 個，是在重複檢查"))
    for r in R_:
        for x in r['改善']:
            if not x.get('結果') and D(x['追蹤日'])<day: out.append(('🔴',f"第 {r['輪']} 輪改善沒回頭驗：{x['事項']}（該在 {x['追蹤日']} 驗）"))
    return out+[('✅',f"全面檢查第 {last['輪']} 輪 {last['日期']}，新角度 {len(new)} 個")]
def jobs(now):
    """12 個崗位今天有沒有交東西、有沒有交到下一手（崗位檢查.py）；11:53 前看昨天"""
    from 崗位檢查 import check
    D=(now-dt.timedelta(hours=11,minutes=53)).date()
    if D<dt.date(2026,12,25): return []
    return [(c,f'{D:%m-%d} {a}：{t}') for a,c,t in check(str(D))]
def patrol(snap):
    """海巡設定有沒有被改掉（12-26 凌晨 KP、YI 被脆引擎的 C 引擎蓋回舊關鍵字，只數則數看不出原因）"""
    ok=json.load(open(os.path.join(H,'海巡核准值.json'),encoding='utf-8')); now_=snap.get('海巡') or {}; out=[]
    for a,w in ok['帳號'].items():
        g=now_.get(a)
        if not g: out.append(('🟡',f'{a} 海巡設定查不到（快照沒放）')); continue
        bad=[n for n,x in (('關鍵字',(g.get('keywords') or [])==w['關鍵字']),('先審',g.get('review_before_reply')==w['先審']),('每日上限',g.get('daily_cap')==w['每日上限']),('開關',g.get('enabled')==w['開著']),('指示少了 Josh 同意的那幾句',ok['指示結尾'] in (g.get('persona') or ''))) if not x]
        out.append(('🔴',f"{a} 海巡設定和 Josh 核准的不同：{'、'.join(bad)}") if bad else ('✅',f'{a} 海巡設定和核准的一樣'))
    return out
def main():
    snap=json.load(open(sys.argv[1],encoding='utf-8')); now=T(sys.argv[2]) if len(sys.argv)>2 else dt.datetime.now(TPE).replace(second=0,microsecond=0); out=[]
    if len(sys.argv)<3:  # 存下當時的資料，別人才能重跑同一次：python3 -I 看門狗.py <存檔> <檔名上的時間>
        os.makedirs(f'{S}/快照存檔',exist_ok=True); json.dump(snap,open(f'{S}/快照存檔/{now:%Y-%m-%dT%H%M}.json','w',encoding='utf-8'),ensure_ascii=False)
        # 連同當時的佇列、日誌和整個資料庫（不含圖、影片、壓縮檔）一起存，約 4 MB，別人之後才能重跑對答案（重驗 12-26 第 17 站）
        skip=lambda i:None if re.search(r'\.(png|jpe?g|gif|mp4|wav|xz|zip|gz)$|__pycache__|/(快照存檔|備份)$',i.name) else i
        with tarfile.open(f'{S}/快照存檔/{now:%Y-%m-%dT%H%M}_當時資料.tar.gz','w:gz') as z:
            # 例行清單裡當證據的檔都要存，新增證據不用再改這裡（重驗 12-30 第 17 站：漏了酷澎成效，重跑多 1 紅）
            both=['business/AI寫文資料庫','governance/營運制度']; ev={e['檔案'] for r in json.load(open(os.path.join(H,'例行清單.json'),encoding='utf-8'))['例行'] for e in r['證據'] if '檔案' in e}
            ev|={'business/'+x for x in os.listdir(os.path.join(R,'business')) if x.startswith('B導購') and x.endswith('.md')}
            for f in both+sorted(x for x in ev if not x.startswith(tuple(both)) and os.path.exists(os.path.join(R,x))): z.add(os.path.join(R,f),f,filter=skip)
    if now-T(snap['抓取時間'])>dt.timedelta(hours=2): out.append(('🔴','快照超過 2 小時，請重抓'))
    for title,rows in (('例行',routines(snap,now)),('發文',posts(snap,now)),('海巡',patrol(snap)),('崗位',jobs(now)),('佇列',queue(now)),('二次審查',second(snap,now)),('全面檢查',rounds(now)),('對外風險',exposed())):
        out.append((None,title)); out+=rows
    n=lambda c:sum(a==c for a,_ in out)
    print(f'看門狗 {now:%Y-%m-%d %H:%M}（台北）：🔴 {n("🔴")}、🟡 {n("🟡")}、✅ {n("✅")}')
    for a,b in out: print(f'\n【{b}】' if a is None else f'{a} {b}')
    sys.exit(n('🔴')>0)
if __name__=='__main__': main()
