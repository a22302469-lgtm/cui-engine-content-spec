# 倉庫 ↔ 共用資料夾同步（取代開工卡原本的 tar 指令，免得漏排除檔案把別人的紀錄蓋掉）。
#   python3 -I scripts/同步.py        只看會做什麼，不動檔案
#   python3 -I scripts/同步.py 做     照做
# 規則：
#   1. 下面「共用為準」的檔案由每日例行直接寫在共用資料夾 → 一律從共用複製回倉庫。
#   2. 其他檔案以倉庫為準 → 複製到共用。但共用那份如果不在目前這條歷史裡（＝有人直接改過，或是別人還沒合併的新版），就不蓋，列出來請人看。
#   3. 紀錄/產線紀錄.jsonl、素材庫/爆文知識庫.jsonl、對照案例庫.jsonl、真實留言.jsonl、爆文原文庫.jsonl、紀錄/退稿紀錄.jsonl、評審偏心.jsonl、素材庫/讀意思紀錄.jsonl 兩邊都會有人寫 → 合在一起，都不丟（知識庫同一篇以倉庫那份為準）。例外：讀意思紀錄裡決定剔除的貼文，不會再合回來。
#   4. 只在共用有的檔案不刪，列出來。
#   5. 倉庫是公開的（Josh 12-25 決定維持公開）→ 任何檔案裡有金鑰就停下來，不複製。
import sys,os,re,json,subprocess,fnmatch,shutil
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S='/mnt/project-files/business/AI寫文資料庫'
SHARED=['模型實發試驗紀錄_KP阿哲.md','照發試驗紀錄_CE柚子.md','每日檢討紀錄.md','紀錄/主力帳號成效.md','紀錄/爆點筆記.md','紀錄/寫手教材.md','紀錄/自家互動.jsonl',
        '紀錄/網頁排程.json','紀錄/備稿庫.json','紀錄/M排程快照.json','紀錄/GPT排程_撤下備份_*.md','紀錄/送終審/*.md','紀錄/崗位日報/*.md','紀錄/評分原始/*','素材庫/每日爆文池.jsonl','素材庫/導購範例庫.jsonl']
UNION=['紀錄/產線紀錄.jsonl','素材庫/爆文知識庫.jsonl','素材庫/對照案例庫.jsonl','素材庫/真實留言.jsonl','素材庫/爆文原文庫.jsonl','紀錄/退稿紀錄.jsonl','紀錄/評審偏心.jsonl','素材庫/讀意思紀錄.jsonl']
LIBS=[UNION[1],UNION[2],UNION[4],UNION[3]]  # 讀過意思決定不收的，從這四個檔拿掉後不准因為合併又跑回來
def merge(f,a,b):
    if f==UNION[0]: return sorted(dict.fromkeys(b+a),key=lambda l:json.loads(l)['time'])
    if f==UNION[7]: return list(dict.fromkeys(a+b))
    k=(lambda l:(json.loads(l)['批次'],json.loads(l).get('稿'))) if f in UNION[5:7] else lambda l:(json.loads(l)['貼文代碼'],json.loads(l).get('留言') if f==UNION[3] else None); have={k(l) for l in a}; return a+[l for l in b if k(l) not in have]
sys.path.insert(0,os.path.join(R,'營運制度')); from 看門狗 import KEYS
is_shared=lambda f:any(fnmatch.fnmatch(f,p) for p in SHARED)
git=lambda *a:subprocess.run(['git','-C',R,'-c','core.quotepath=off',*a],capture_output=True,text=True)
def files(root):
    for d,ds,fs in os.walk(root):
        ds[:]=[x for x in ds if x not in ('.git','__pycache__')]
        for f in fs: yield os.path.relpath(os.path.join(d,f),root)
def same(a,b): return open(a,'rb').read()==open(b,'rb').read()
def main():
    go=sys.argv[1:]==['做']; back=[];out=[];hold=[];only=[];both=[]
    if git('status','--porcelain').stdout.strip() and go: sys.exit('倉庫有還沒 commit 的修改，先 commit 再同步')
    git('fetch','-q','origin','main')
    if git('merge-base','--is-ancestor','origin/main','HEAD').returncode: sys.exit('倉庫不是最新：先 git fetch origin main 並合併，否則會用舊版蓋掉共用')
    repo=set(git('ls-files').stdout.splitlines())|set(git('ls-files','-o','--exclude-standard').stdout.splitlines()); repo.discard('.gitignore')
    shared=set(files(S))
    bad=[os.path.join(r,f) for r,L in ((R,repo),(S,shared)) for f in L if os.path.isfile(os.path.join(r,f)) and KEYS.search(open(os.path.join(r,f),encoding='utf-8',errors='ignore').read())]
    if bad: sys.exit('🔴 這些檔案有金鑰，倉庫是公開的，不能放：'+'、'.join(bad)+'\n先拿掉；如果已經推上 GitHub，那把金鑰要當成外洩，請 Josh 換掉')
    bad=[f for f in repo if os.path.isfile(os.path.join(R,f)) and re.search(r'^(<{7}|>{7}) ',open(os.path.join(R,f),encoding='utf-8',errors='ignore').read(),re.M)]
    if bad: sys.exit('🔴 這些檔案合併沒做完，還留著衝突標記，先修好再同步：'+'、'.join(bad))
    for f in sorted(repo|shared):
        a,b=os.path.join(R,f),os.path.join(S,f)
        if f in repo and f in shared and same(a,b): continue
        if f in UNION and f in repo and f in shared: both.append(f)
        elif is_shared(f): (back if f in shared else out).append(f)
        elif f not in repo: only.append(f)
        elif f in shared and not git('log','--format=%h','-m','--find-object='+git('hash-object',b).stdout.strip(),'HEAD','--',f).stdout.strip(): hold.append(f)
        else: out.append(f)
    for name,L in (('共用 → 倉庫',back),('倉庫 → 共用',out),('⚠ 共用被直接改過，沒有動，請人工合併',hold),('只在共用（不動）',only)):
        print(f'{name}：{len(L)}'); [print('  ',f) for f in L[:30]]
    if both: print('兩邊合併：'+'、'.join(both))
    if go:
        lines=lambda x,f:[l for l in open(os.path.join(x,f),encoding='utf-8').read().split('\n') if l.strip()] if os.path.exists(os.path.join(x,f)) else []
        gone={c for c,v in {e['貼文代碼']:e['結果'] for e in map(json.loads,merge(UNION[7],lines(R,UNION[7]),lines(S,UNION[7])))}.items() if v!='留'}  # 重讀過改判「留」的，以最後一筆為準
        kb={json.loads(l)['貼文代碼'] for x in (R,S) for l in lines(x,UNION[1])}
        for f in both:
            L=merge(f,lines(R,f),lines(S,f))
            if f in LIBS: L=[l for l in L if json.loads(l)['貼文代碼'] not in gone and not (f==UNION[4] and json.loads(l)['貼文代碼'] in kb)]  # 標註後搬進知識庫的，原文庫不再留一份
            t='\n'.join(L)+'\n'
            for x in (R,S): open(os.path.join(x,f),'w',encoding='utf-8').write(t)
        for L,x,y in ((back,S,R),(out,R,S)):
            for f in L: os.makedirs(os.path.dirname(os.path.join(y,f)),exist_ok=True); shutil.copyfile(os.path.join(x,f),os.path.join(y,f))
        print('完成'+('；倉庫有帶回的紀錄，記得 commit' if back or both else ''))
    sys.exit(1 if hold else 0)
main()
