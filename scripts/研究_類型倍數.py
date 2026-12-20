import json,re,statistics as st
exec(open("scripts/研究_同作者比對.py").read().split("hits=[];")[0])
POL=r'選舉|投票|當選|落選|開票|民進黨|國民黨|民眾黨|藍營|綠營|立委|立法院|總統|市長|縣長|議員|罷免|政治|候選|沈伯洋|徐巧芯|謝龍介|佀廣洋|王妃|川普|中共|統一|共匪|普發|預算|黨'
G={
 '家人伴侶長輩':lambda c:bool(re.search(FAM,c)),
 '寵物擬人或寵物台詞':lambda c:bool(re.search(r'(貓|狗|咪|柴|鵝|鳥|兔)',c)) and bool(re.search(r'：|好像|想跟|在等|以為|說',c)),
 '對話體':lambda c:bool(re.search(r'[：:]\S|「',c)),
 '邀請回覆(求解/取名/有人跟我一樣)':lambda c:bool(re.search(r'有人跟我|有沒有人|求解|求推薦|取名|是不是只有我|大家都|你們|各位|還有人記得',c)),
 '懷舊':lambda c:bool(re.search(r'還有人記得|小時候|童年|以前|當年|年級生',c)),
 '收藏/實用':lambda c:bool(re.search(r'可以存|收藏|桌布|懶人包|整理|教學|原來|才知道|冷知識',c)),
 '祝福接力':lambda c:bool(re.search(r'願\s*/?\s*點|點開的',c)),
 '反轉結尾(結果/原來/沒想到)':lambda c:bool(re.search(r'結果|原來|沒想到|竟然|居然',c)),
 '公眾人物/偶像':lambda c:bool(re.search(r'演唱會|偶像|粉絲|簽名|藝人|明星|IU|BTS|防彈|NMIXX|崔始源|金泰亨|田柾國',c)),
 '政治(排除)':lambda c:bool(re.search(POL,c)),
}
hits=[];miss=[]
for a in A:
    rec=[r for r in a['recent'] if r.get('caption')]
    if len(rec)<5: continue
    med=st.median(r['likes'] for r in rec) or 1
    h=[r for r in rec if r['likes']>=max(1000,10*med)]; m=[r for r in rec if r['likes']<=med]
    if h and m: hits.append(h); miss.append(m)
rate=lambda gs,f:sum(sum(f(p['caption']) for p in g)/len(g) for g in gs)/len(gs)
for k,f in G.items():
    h=rate(hits,f);m=rate(miss,f);pool=sum(f(b['caption']) for b in B)/len(B)
    print(f'{k:24s} 爆{h:5.1%} 平{m:5.1%} 倍{(h+.005)/(m+.005):4.1f}  爆文池{pool:5.1%}')
