import random,json,sys,os
# 用法：mk.py 輪次目錄 items.json ；items: id->{"k":"H|L|N","t":文字}
out,items=sys.argv[1],json.load(open(sys.argv[2])); os.makedirs(out,exist_ok=True)
R=random.Random(131)
jobs=['工廠作業員','護理師','超商店員','國小老師','工程師','業務','會計','家庭主婦','大學生','高職生','美髮師','外送員','公務員','設計師','餐飲內場','保險業務','退休人士','自營小店老闆','行政助理','物流司機','研究生','牙助','房仲','倉管','待業中']
like=['追劇','貓狗','棒球','動漫','美妝','育兒','股票','旅遊','咖啡','健身','手遊','韓團','做菜','汽機車','星座','迷因','烘焙','植物','登山','什麼都看一點']
fam=['單身獨居','跟爸媽住','有伴侶沒結婚','已婚無小孩','已婚有幼兒','已婚小孩國中以上','單親','跟室友住']
mood=['極度不耐煩，一秒就滑','上班偷滑，怕被看到','睡前放空','通勤人擠人','心情不好','無聊想找人聊','只想看好笑的','愛吐槽別人','只潛水從不留言','愛標朋友','懷疑是小編或 AI 就滑走','愛講自己的事']
P=[]
for i in range(100):
    a=R.choices([R.randint(16,19),R.randint(20,24),R.randint(25,34),R.randint(35,44),R.randint(45,54),R.randint(55,68)],[8,24,32,20,11,5])[0]
    P.append(f"{i+1:03}｜{a}歲{R.choice('男女')}｜{R.choice([j for j in jobs if not(a<22 and j in('退休人士','公務員','房仲')) and not(a>30 and '生' in j[-1:])] )}｜{R.choice(fam if a>24 else ['單身獨居','跟爸媽住','跟室友住'])}｜喜歡{R.choice(like)}、{R.choice(like)}｜{R.choice(mood)}")
key={}
for b in range(10):
    k=list(items);R.shuffle(k);key[b]={f'{i+1:02}':x for i,x in enumerate(k)}
    s='# 這 10 個人各自在滑 Threads\n'+'\n'.join(P[b*10:b*10+10])+f'\n\n# 他們會依序滑到這 {len(k)} 則（作者都是沒聽過的小帳號）\n'
    for i,x in enumerate(k): s+=f'\n## {i+1:02}\n{items[x]["t"]}\n'
    open(f'{out}/feed{b}.md','w').write(s)
json.dump(key,open(out+'_key.json','w'))
