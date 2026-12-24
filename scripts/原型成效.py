# 我們自己的貼文：哪種原型有用、哪種該停。用法：python3 -I scripts/原型成效.py
# 讀 紀錄/發文履歷.json 和 紀錄/原型標籤.json，寫 紀錄/原型成效.md。
# 標籤格式 {"貼文編號":{"theme":"題材","shape":"寫法"}}，選項見 scripts/prompts/爆文標註任務.md；沒標的會列在最後。
# 倍數＝那篇瀏覽 ÷ 同帳號其他貼文的瀏覽中位數，才不會被帳號大小影響。只看四個主力帳號、滿 24 小時的貼文。
import json,os,statistics as st
L=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'紀錄')
MAIN={'@hange440','@kp888168','@threadsengine01','@yingwei.security'}
load=lambda n:json.load(open(os.path.join(L,n),encoding='utf-8'))
views=lambda e:(e.get('24h') or e['最新'])['views']
def main():
    led=load('發文履歷.json'); tag=load('原型標籤.json')
    own={k:e for k,e in led.items() if e['account'] in MAIN and e.get('產線')!='手動發'}  # 手動發（Josh 或同事自己發）分開看
    old={k:e for k,e in own.items() if e['最新']['小時']>=24}
    rows=[]
    for k,e in old.items():
        other=[views(x) for j,x in old.items() if j!=k and x['account']==e['account']]
        if k in tag and len(other)>=3:
            rows.append((e['published_at'],tag[k]['theme'],tag[k]['shape'],views(e),views(e)/max(st.median(other),1)))
    rows.sort()
    out=['# 自家貼文：原型成效（程式產生，不要手改）','',f'主力四帳號滿 24 小時且有標籤 {len(rows)} 篇。倍數 1.0＝跟同帳號平常一樣。少於 5 篇的只是參考。','']
    for name,i in (('題材',1),('寫法',2)):
        g={}
        for r in rows: g.setdefault(r[i],[]).append(r)
        out+=[f'## 依{name}','','| 原型 | 篇數 | 倍數中位 | 瀏覽中位 | 最高瀏覽 | 判定 |','|---|---|---|---|---|---|']
        for n,v in sorted(g.items(),key=lambda x:-st.median(r[4] for r in x[1])):
            last=v[-3:]
            j='加碼' if i==2 and v and v[-1][3]>500 else '停用 7 天' if i==2 and len(last)==3 and all(r[4]<1 for r in last) else ''
            out.append(f'| {n} | {len(v)} | {st.median(r[4] for r in v):.2f} | {st.median(r[3] for r in v):.0f} | {max(r[3] for r in v)} | {j} |')
        out.append('')
    miss=[k for k in own if k not in tag]
    out+=['## 還沒標原型',''] + ([f'- {k}：{own[k]["text"][:30]!r}' for k in miss] or ['無'])
    open(os.path.join(L,'原型成效.md'),'w',encoding='utf-8').write('\n'.join(out)+'\n')
    print('\n'.join(out))
main()
