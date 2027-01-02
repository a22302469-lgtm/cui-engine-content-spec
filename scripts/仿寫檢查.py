# 複製線（W-33）：仿寫稿有沒有真的照原文的形。 python3 -I scripts/仿寫檢查.py <稿.json>   稿＝[{"id","原型","text"}…]；有一篇不合就結束碼 1
import json,os,re,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
n=lambda s:re.sub(r'[^\w]','',s)
ask=lambda s:bool(re.search(r'[？?]|嗎|(?<!能)怎麼辦|有沒有|還是|什麼|求推薦|來講一個|交一句',re.sub(r'「[^」]*」','',s)))  # 引號裡的問句不算
def check(t,o):
    a,b=n(t),n(o); r=len(a)/max(1,len(b)); bad=[]
    if not .6<=r<=1.5: bad.append(f'長短差太多（原文的 {r:.1f} 倍，要 0.6～1.5）')
    if ('「' in t)!=('「' in o): bad.append('原文'+('有' if '「' in o else '沒有')+'對話，你的相反')
    if ask(t)!=ask(o): bad.append('原文'+('在問' if ask(o) else '不是在問')+'，你的相反')
    if any(a[i:i+8] in b for i in range(len(a)-7)): bad.append('連續 8 個字和原文相同')
    return bad
if __name__=='__main__':
    K={x['貼文代碼']:x['原文'] for x in map(json.loads,filter(str.strip,open(f'{R}/素材庫/爆文知識庫.jsonl',encoding='utf-8')))}
    red=0
    for d in json.load(open(sys.argv[1],encoding='utf-8')):
        b=check(d['text'],K[d['原型']]) if d['原型'] in K else ['原型查不到']; red|=bool(b); print('🔴' if b else '✅',d['id'],'；'.join(b))
    sys.exit(red)
