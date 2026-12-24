# 用存檔的原始打分重算回測數字。用法：python3 -I scripts/回測重算.py 紀錄/回測原始資料/2026-12-25
# 每次回測都要照同樣的檔名存一份（J-23）：百分制/a*.json、百分制/題號對照.json、sim*/out*.json、sim*_答案勿給助手.json、瀏覽.json（題號→貼文編號、帳號、當時瀏覽）。
import json,sys,os,glob,random,statistics as st,importlib.util
D=sys.argv[1]; load=lambda f:json.load(open(os.path.join(D,f),encoding='utf-8'))
sp=importlib.util.spec_from_file_location('m',os.path.join(os.path.dirname(os.path.abspath(__file__)),'模擬觀眾.py')); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
def rk(z): s=sorted(z); return [s.index(x)+s.count(x)/2 for x in z]
co=lambda a,b:st.correlation(rk(a),rk(b))
V=load('瀏覽.json'); N=list(V); Y=[V[n]['瀏覽'] for n in N]
def show(name,x):
    r=random.Random(1); b=[]
    for _ in range(1000): I=[r.randrange(len(x)) for _ in x]; b.append(co([x[i] for i in I],[Y[i] for i in I]))
    b.sort(); print(f'{name}\t{co(x,Y):.2f}（{b[25]:.2f}～{b[975]:.2f}）')
key=load('百分制/題號對照.json'); IT='hook value real emo reply share tw flow fresh fit'.split(); G={}
for f in sorted(glob.glob(os.path.join(D,'百分制/a*.json'))):
    a=json.load(open(f,encoding='utf-8'))
    for q,(kind,i) in key[os.path.basename(f)[1:-5]].items():
        if kind=='own': G.setdefault(i,[]).append(a[q])
own=[G[V[n]['貼文編號']] for n in N]
for t in IT: show('百分制 '+t,[st.mean(x[t] for x in g) for g in own])
show('百分制 總分',[st.mean(sum(x[t] for t in IT) for x in g) for g in own])
show('百分制 開頭＋價值＋轉傳',[st.mean(x['hook']+x['value']+x['share'] for x in g) for g in own])
for s in sorted(d for d in os.listdir(D) if d.startswith('sim') and os.path.isdir(os.path.join(D,d))):
    S=m.score(os.path.join(D,s))[1]; show(f'模擬 {s}（讚＋3×轉）',[S['N_'+n]['總'] for n in N])
