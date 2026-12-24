# 檢查 策略資料收件紀錄.json 並產生人看的 策略庫_白話版.md（S-16）。
#   python3 -I scripts/策略庫.py
# 每條都要有「適用」和「限制」；最後驗證超過 30 天會列出來。「自家成績」由程式讀 紀錄/全程紀錄.json（稿子的「策略：S-xxx」）算，不手填。
import json,os,sys,datetime,statistics as st
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D=json.load(open(f'{R}/策略資料收件紀錄.json',encoding='utf-8'))['records']
CAT=['平台公開規範','怎麼寫','怎麼發','不能做','評審與模擬']; KIND=['官方','大樣本','個案','廠商觀點','自己的資料','推測']
bad=[s.get('id') for s in D if any(not s.get(k) for k in('id','date','source_url','type','sample_size','key_points','decision','分類','我們怎麼用','適用','限制','最後驗證')) or s['分類'] not in CAT or s['type'] not in KIND]
ids=[s['id'] for s in D]
# 等級（L-16）：S 要自家實測 3 次以上破千才手動填「實測」；其餘看資料類型
grade=lambda s:'D' if s['decision'].startswith('不採用') else 'S' if s.get('實測')=='S' else 'A' if s['type'] in('官方','大樣本') else 'C' if s['type']=='推測' else 'B'
use={}
for d in json.load(open(f'{R}/紀錄/全程紀錄.json',encoding='utf-8')):
    for i in (d.get('策略') or '').replace('，','、').split('、'):
        if i.startswith('S-') and d['成效24h']: use.setdefault(i,[]).append(d['成效24h']['views'])
own=lambda s:f"{len(use[s['id']])} 篇，瀏覽中位 {st.median(use[s['id']]):.0f}，最高 {max(use[s['id']])}" if s['id'] in use else '還沒有'
old=[s['id'] for s in D if not bad and (datetime.date.today()-datetime.date.fromisoformat(s['最後驗證'])).days>30]
if bad or len(set(ids))<len(ids): sys.exit(f'欄位有問題 {bad}，或編號重複')
o=f'# 策略庫（程式產生，不要手改）\n共 {len(D)} 條。括號是資料可信度：官方 > 大樣本 > 自己的資料 > 個案、廠商觀點 > 推測。\n等級：S 自家多次破千、A 官方或大樣本、B 證據不完整、C 推測、D 不用。目前 '+'、'.join(f'{g} {sum(grade(s)==g for s in D)}' for g in 'SABCD')+'。\n'
for c in CAT:
    L=sorted((s for s in D if s['分類']==c),key=lambda s:KIND.index(s['type']))
    if L: o+=f'\n## {c}\n'+''.join(f"- **【{grade(s)}】（{s['type']}）{s['key_points']}**\n  - 我們怎麼用：{s['我們怎麼用']}\n  - 處理：{s['decision']}；樣本：{s['sample_size']}；來源：{s['source_url']}（{s['id']}）\n  - 適用：{s['適用']}；限制：{s['限制']}\n  - 自家成績：{own(s)}；最後驗證 {s['最後驗證']}\n" for s in L)
open(f'{R}/策略庫_白話版.md','w',encoding='utf-8').write(o); print(len(D),'條，欄位齊全；超過 30 天沒重新確認：','、'.join(old) or '無')
