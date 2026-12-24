#!/usr/bin/env python3
"""退稿理由變成寫手教材（規則 J-25）。
記：python3 -I scripts/退稿.py 記 批次.json
    批次.json＝{"日期":"2026-12-26","批次":"1226文","類型":"互批|評審","稿":[{"稿":"A-1","帳號":"CE","寫手":"段子手","第一行":"…","結果":"過|退","評審人數":12,"意見":[{"誰":"酸民","毛病":"編","理由":"…"}]}]}
    「毛病」由評審從下表挑代號；都不符合填 []；沒有這一欄才用關鍵字補，補的會標「自動」（關鍵字常漏，盡量由評審填）。只收打低分或否決的意見；評審人數填實際評了幾位。
教材：python3 -I scripts/退稿.py 教材     重做 紀錄/寫手教材.md（寫手開工必讀）
再犯：python3 -I scripts/退稿.py 再犯     每批每種毛病佔幾成，跟前三批比
"""
import collections, datetime, json, os, re, statistics, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG, OUT = os.path.join(R, '紀錄/退稿紀錄.jsonl'), os.path.join(R, '紀錄/寫手教材.md')
RES = {'過': '最後有過', '退': '沒過', '不明': '結果沒留下'}
MAIN = {'@hange440', '@kp888168', '@threadsengine01', '@yingwei.security'}
VERIFY = os.path.join(R, '紀錄/退稿理由_對實際瀏覽.json')
# 代號: (白話, 下次怎麼寫, 舊資料補分類用的關鍵字)
T = {
 '老梗': ('看過很多次的梗', '先問「這個笑點臉書時代有沒有」；有就換一個只有你家會發生的細節當主角，不是換皮。', r'老梗|老哏|老生常談|常見|爛大街|人盡皆知|舊論點|舊觀點|偏老|偏舊|懷舊|舊梗|舊的哏|題材熟|老套|看過|講爛|講到爛|用爛|用到爛|早用|罐頭|化石|老題|老笑話|老抱怨|老糗|舊笑話|流傳|很久|最舊|老到|老掉牙|太舊|太老|年前|講過|每個月|每年|老虎|常客|神主牌|爛了|換皮|老戰題|老話|長輩圖'),
 '編': ('太工整，一看就是編的', '拿掉最後那句補刀；每個人只准講一句有哏的話；留一件跟笑點無關的小事。', r'編|段子|劇本|工整|設計|太整齊|小編|太巧|巧合|假到|太假|就假|假掰|太會收|收太|收得太|太漂亮|太圓|太完整|像 ?AI|文案|情境喜劇|不像真|設定勉強|太剛好|刻意|又假|假又|撞太假|像做的|是做的|不可信|太扯|牽強|假得|做作|簡報|偏編|略編|一看就'),
 '看不懂': ('要推理、要看說明才懂', '找一個不認識你的人唸一次，三秒內講不出「發生什麼事」就重寫；線索只留一個。', r'看不懂|難懂|推理|解謎|要算|自己算|要猜|費解|要想|倒推|回推|回頭|解讀|繞|關係圖|邏輯題|猜情境|前提要解釋|不太懂|沒聽懂|才懂|要懂|關卡|對不上|略費|破案|沒頭沒尾'),
 '開頭平': ('第一行沒人停', '第一行就放出事的那一刻，不交代背景。', r'第一行|首行|首句|開頭|鋪陳|前兩行|慢|前面.{0,4}行|才到|才有事|撐不到|撐到|沒有任何鉤子|鉤子'),
 '沒話接': ('看完只能笑笑，沒話可以回', '故事停在「大家會替你講完」的地方，不要自己收掉；讓人能補自家版本或選邊。', r'沒話|留言|接話|無話|插不上|入口|只能哈哈|只剩哈哈|滑過|滑走就|看完笑|笑完|按個讚|按讚|沒人吵|沒得吵|吵不|沒有對立|無爭|難接|不會吵|零衝突|無所謂|沒有要吵|兩派|一面倒|讀者沒有立場'),
 '沒人傳': ('想不到要傳給誰', '寫之前先填「傳給＿＿，附一句＿＿」，填不出名字就換題。', r'傳不出去|想不到.{0,8}(人|傳|誰)|標不到|標誰|標任何|標另一半|沒有想傳|轉傳(低|動力)|對象.{0,4}(窄|只剩)|不會轉|跟我生活無關|圈外|族群太窄|偏媽媽圈|圈內|只有.{0,6}懂|狗主人才|偏人夫|偏人妻'),
 '猜到': ('笑點先講完，或結局猜得到', '笑點放最後一行且只出現一次；圖和主文不要講同一件事。', r'猜得到|可猜|就猜|猜到|猜完|破梗|爆雷|先把|先講|講完了|結局|預期|背得出|自己能續寫|重播|重講|會背|同一(招|格|刀|件事|個笑點)|解釋|幫讀者|替讀者|下結論|畫重點'),
 '太平': ('沒有出事，溫馨或記帳式', '要有一個人做了不該做的事，而且當場被看到。', r'沒事|什麼都沒發生|情緒弱|偏溫|溫和|能量不高|溫馨|暖|沒爆點|沒有爆點|太輕|太淡|溫吞|太弱|更弱|弱哏|不夠痛|沒有笑點|不是笑點|不好笑|空槍|所以呢|沒有翻|沒有任何翻|沒有新|沒有意外|流水帳|抱怨文|無聊|普通|張力'),
 '空泛': ('沒有內容：賣關子、觀察含糊、少了情境', '寫出是誰、在哪、講了什麼話；吊胃口的答案一定要在文裡。', r'沒內容|沒有內容|卻沒|含糊|籠統|模糊|空泛|空洞|沒說|沒講|沒寫|沒描述|缺情境|缺畫面|畫面不足|農場|釣魚|賣關子|吊胃口|不清楚|只有設定|湊數|說明書|冷知識|資訊'),
 '太長擠': ('太長，或圖裡塞太多', '主文 90 字上下；圖只留一個重點，縮圖看得懂。', r'太長|偏長|好長|又長|段落|字牆|塞|擠|行都|八行|七行|九行|三欄|兩欄|五欄|欄|格|列|泡泡|螞蟻|字多|版型|表格'),
 '撞題': ('跟同批或最近的稿撞題', '交稿前搜最近 7 天的稿；同一種笑點一批只留一篇。', r'撞題|撞車|同一個(餵|狗)|三胞胎|第三胎|同題|無梗版|無聊版|同梗|幾乎一樣|跟 ?\d\d'),
 '反感': ('讓人不舒服、像廣告或時間不對', '拿掉賣東西、笑身材、偷看別人；節日文只在當天發。', r'廣告|置入|賣監視器|偷窺|冒犯|被罵|罵你|不舒服|噁|偷拍|騷擾|穿幫|隱私|歧視|笑老婆胖|說教|衛教|老闆已經說|發不了|時間也不對|不是過年|嗆'),
}

def rows():
    if not os.path.exists(LOG): return []
    return [json.loads(l) for l in open(LOG, encoding='utf-8').read().split('\n') if l.strip()]

def tag(s):
    return [k for k, v in T.items() if re.search(v[2], s)]

def add(p):
    b = json.load(open(p, encoding='utf-8')); have = {(r['批次'], r['稿']) for r in rows()}; n = 0
    with open(LOG, 'a', encoding='utf-8') as f:
        for d in b['稿']:
            if (b['批次'], d['稿']) in have: continue
            if d['結果'] not in ('過', '退', '不明'): sys.exit(f"{d['稿']} 的結果要填 過、退 或 不明")
            for o in d['意見']:
                m = o.get('毛病')
                if m is not None: m = [m] if isinstance(m, str) else m; bad = set(m) - set(T)
                else: m, bad = tag(o['理由']), set(); o['自動'] = True
                if bad: sys.exit(f"{d['稿']} 沒有這種毛病代號：{bad}；可用 {list(T)}")
                o['毛病'] = m
            f.write(json.dumps({'日期': b['日期'], '批次': b['批次'], '類型': b['類型'], '來源': b.get('來源', ''), **d}, ensure_ascii=False) + '\n'); n += 1
    print(f'新增 {n} 篇，已有的跳過')

def hit(r):
    """一篇稿「犯了」某毛病＝至少 2 位、而且占提意見的人兩成以上。"""
    who = collections.defaultdict(set)
    for o in r['意見']:
        for m in o['毛病']: who[m].add(o['誰'])
    n = len({o['誰'] for o in r['意見']})
    return {m: len(w) for m, w in who.items() if len(w) >= 2 and len(w) >= .2 * n}

def table():
    rs = rows(); bs = []
    for r in rs:
        if r['批次'] not in bs: bs.append(r['批次'])
    rate = {b: collections.Counter() for b in bs}; n = collections.Counter(r['批次'] for r in rs)
    for r in rs:
        for m in hit(r): rate[r['批次']][m] += 1
    return bs, n, {b: {m: rate[b][m] / n[b] for m in T} for b in bs}

def again():
    bs, n, p = table(); kind = {r['批次']: r['類型'] for r in rows()}
    print('互批是寫手自由挑、評審只收低分意見，兩種不能互比，只跟同類型的前三批比')
    print('毛病\t' + '\t'.join(f'{b}（{n[b]}篇）' for b in bs) + '\t最近一批對同類型前三批')
    for m in T:
        old = [b for b in bs[:-1] if kind[b] == kind[bs[-1]]][-3:]; o = sum(p[b][m] * n[b] for b in old) / max(sum(n[b] for b in old), 1); x = p[bs[-1]][m]
        s = '還沒有前一批' if not old else '再犯，沒改善' if x >= .3 and x >= o else '還在犯，有減少' if x >= .3 else '低於三成'
        print(f'{m}\t' + '\t'.join(f'{p[b][m]:.0%}' for b in bs) + '\t' + s)

def real():
    """主力帳號 14 天內滿 24 小時的貼文，跟自己帳號的中位比，最好和最差各 5 篇。冷知識開頭已停用，不列。"""
    h = [x for x in json.load(open(os.path.join(R, '紀錄/發文履歷.json'), encoding='utf-8')).values() if x['account'] in MAIN and x.get('24h')]
    new = max(x['published_at'] for x in h)[:10]; cut = str(datetime.date.fromisoformat(new) - datetime.timedelta(14))
    h = [x for x in h if x['published_at'] >= cut]
    med = {a: statistics.median(x['24h']['views'] for x in h if x['account'] == a) for a in {x['account'] for x in h}}
    a = sorted((x['24h']['views'] / max(med[x['account']], 10), x['24h']['views'], x['account'], ' '.join(x['text'].split())[:60])
               for x in h if not re.search('酷澎|http', x['text']) and '冷知識' not in x['text'][:12])
    f = lambda t: f'- {t[1]} 次（{t[2]} 平常的 {t[0]:.1f} 倍）：{t[3]}'
    return ['## 真實成績（比評審的話重要）', '跟自己帳號平常比，最好的：'] + [f(t) for t in a[:-6:-1]] + ['', '最差的：'] + [f(t) for t in a[:5]] + ['']

def lesson():
    rs = rows(); bs, n, p = table(); last = bs[-1]
    ver = json.load(open(VERIFY, encoding='utf-8')) if os.path.exists(VERIFY) else {}
    top = sorted(T, key=lambda m: (-ver.get(m, {}).get('要緊', 0), -p[last][m]))  # 對過真實瀏覽、確定有害的排前面
    o = [f'# 寫手教材（開工必讀，程式自動產生，不要手改）', '',
         f'共 {len(rs)} 篇稿的評審意見，最近一批是「{last}」（{n[last]} 篇）。這是評審的看法，不是流量證明；有對過實際瀏覽的會另外寫。',
         '寫之前全部看完，交稿時每篇填「避開」：這篇怎麼避開前三種毛病。**不能只換字，要換寫法；也不要為了避開一種又犯另一種**（12-24 就是這樣：第一輪被嫌老梗，第三輪老梗少了，換成每篇都被嫌像編的）。', ''] + real() + ['## 常被退的毛病']
    for i, m in enumerate(top, 1):
        if p[last][m] < .1 and i > 5: continue
        ex = [(len([1 for q in r['意見'] if m in q['毛病']]), r) for r in rs if r['批次'] == last and m in hit(r)]
        ex.sort(key=lambda t: -t[0])
        o.append(f'### {i}. {m}：{T[m][0]}')
        o.append('- 最近各批有幾成的稿被點名：' + '、'.join(f'{b} {p[b][m]:.0%}' for b in bs[-4:]))
        if m in ver: o.append('- 對過實際瀏覽：' + ver[m]['說明'])
        o.append('- 下次這樣寫：' + T[m][1])
        for c, r in ex[:2]:
            w = [q for q in r['意見'] if m in q['毛病']][:2]
            o.append(f"- 例：「{r['第一行'][:24]}」（{r['稿']}，{c} 位點名，{RES[r['結果']]}）" + '；'.join(f"{q['誰']}說「{q['理由']}」" for q in w))
        o.append('')
    open(OUT, 'w', encoding='utf-8').write('\n'.join(o)); print('寫好', OUT)

if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else ''
    if c == '記': add(sys.argv[2]); lesson()
    elif c == '教材': lesson()
    elif c == '再犯': again()
    else: sys.exit(__doc__)
