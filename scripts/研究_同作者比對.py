import json,re,statistics as st,collections,sys,datetime
D="/mnt/project-files/business/AI寫文資料庫/研究資料/"
B=[json.loads(l) for l in open(D+'爆文.jsonl')]
A=[json.loads(l) for l in open(D+'作者.jsonl')]+[json.loads(l) for l in open(D+'穩定帳號.jsonl')]
bycode={b['code']:b for b in B}
FAM=r'我媽|我爸|老媽|老爸|阿嬤|阿公|奶奶|爺爺|外婆|外公|我姊|我姐|我妹|我哥|我弟|老公|老婆|男友|女友|男朋友|女朋友|兒子|女兒|小孩|姪|阿姨|舅'
F={
 'media':lambda p:bool(p.get('has_media')),
 'short<=40':lambda p:len(p['caption'])<=40,
 '41-120':lambda p:40<len(p['caption'])<=120,
 'long>200':lambda p:len(p['caption'])>200,
 'dialogue':lambda p:bool(re.search(r'[：:]\s*\S|「',p['caption'])),
 'family/partner':lambda p:bool(re.search(FAM,p['caption'])),
 'pet':lambda p:bool(re.search(r'貓|狗|咪|汪|喵|毛孩|柴|哈士奇|鸚鵡|兔',p['caption'])),
 'food':lambda p:bool(re.search(r'吃|雞排|鹹酥雞|便當|飲料|奶茶|餐廳|麵|超商|7-11|全家|好市多|Costco',p['caption'])),
 'work/school':lambda p:bool(re.search(r'同事|老闆|主管|上班|公司|客人|老師|學生|學校|班上',p['caption'])),
 'first_person':lambda p:'我' in p['caption'],
 'question':lambda p:bool(re.search(r'[?？]',p['caption'])),
 'ask_audience':lambda p:bool(re.search(r'有人|大家|你們|是不是只有我|有沒有人',p['caption'])),
 'laugh_emoji':lambda p:bool(re.search(r'哈哈|😂|🤣|😭|笑死|救命',p['caption'])),
 'number':lambda p:bool(re.search(r'\d',p['caption'])),
 'hashtag':lambda p:'#' in p['caption'],
 'link':lambda p:'http' in p['caption'],
 'cta_like_share':lambda p:bool(re.search(r'按讚|分享|追蹤|收藏|留言',p['caption'])),
 'taiwan_local':lambda p:bool(re.search(r'台灣|台北|高雄|台中|台南|夜市|阿伯|機車',p['caption'])),
 'lines>=4':lambda p:p['caption'].count('\n')>=3,
}
hits=[];miss=[];auth=0;ratios=[]
for a in A:
    rec=[r for r in a['recent'] if r.get('caption')]
    likes=[r['likes'] for r in rec]
    if len(likes)<5: continue
    med=st.median(likes) or 1
    h=[r for r in rec if r['likes']>=max(1000,10*med)]
    m=[r for r in rec if r['likes']<=med]
    if not h or not m: continue
    auth+=1; hits.append(h); miss.append(m)
    ratios+= [r['likes']/med for r in h]
print('authors with paired hit/miss:',auth,'hit posts',sum(map(len,hits)),'miss posts',sum(map(len,miss)))
print('hit ratio median',st.median(ratios))
def rate(groups,f): return sum(sum(f(p) for p in g)/len(g) for g in groups)/len(groups)
rows=[]
for k,f in F.items():
    h=rate(hits,f); m=rate(miss,f); rows.append((k,h,m,(h+.01)/(m+.01)))
for k,h,m,l in sorted(rows,key=lambda r:-r[3]): print(f'{k:16s} 爆{h:5.0%} 平{m:5.0%} 倍{l:4.1f}')
# length
L=lambda gs:st.median(len(p['caption']) for g in gs for p in g)
print('median len hit',L(hits),'miss',L(miss))
# viral pool overall
print('viral pool',len(B),'median len',st.median(len(b['caption']) for b in B),'media',sum(bool(b['has_media']) for b in B)/len(B))
for k,f in F.items(): print(' pool',k,f'{sum(f(b) for b in B)/len(B):.0%}')
# hour of day Taipei
hr=collections.Counter(datetime.datetime.utcfromtimestamp(b['posted_ts']+8*3600).hour for b in B)
print('viral hours',sorted(hr.items()))
wd=collections.Counter(datetime.datetime.utcfromtimestamp(b['posted_ts']+8*3600).weekday() for b in B)
print('weekday',sorted(wd.items()))
fl=[b['followers'] for b in B if b.get('followers')]
print('followers n',len(fl),'median',st.median(fl), 'share<10k',sum(f<10000 for f in fl)/len(fl),'<1k',sum(f<1000 for f in fl)/len(fl))
if len(sys.argv)>1:
    import random
    random.seed(7)
    out=[]
    for i,(h,m) in enumerate(zip(hits,miss)):
        if i%2==0:
            for p in h: out.append(('爆',round(p['likes']/max(1,st.median([x['likes'] for x in h+m]))),p['caption'].replace('\n',' / ')[:160],bool(p.get('has_media'))))
    for o in out: print(o[0],o[3] and '圖' or '文', o[2])
