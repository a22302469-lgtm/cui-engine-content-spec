# 爆文知識庫的欄位檢查與查詢。
#   python3 -I scripts/爆文庫.py 檢查                 檢查欄位，印出篇數
#   python3 -I scripts/爆文庫.py 找 <題材、寫法或讀者反應> [篇數]   給寫手和評審找同題材的真爆文
# 檔案 素材庫/爆文知識庫.jsonl，一行一篇。必填欄位見 MUST；最高讚留言和同作者沒爆的文拿得到就填，拿不到留空，不准編；貼文網址＝https://www.threads.com/t/代碼。
import json,os,sys,collections
P=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'素材庫','爆文知識庫.jsonl')
MUST=('貼文代碼','讚數','原文','題材','寫法','共鳴點','轉給誰','骨架','讀者反應','時效','蒐集日')
def main():
    L=[json.loads(l) for l in open(P,encoding='utf-8') if l.strip()]
    if sys.argv[1]=='檢查':
        bad=[(e.get('貼文代碼'),[k for k in MUST if not e.get(k)]) for e in L if any(not e.get(k) for k in MUST)]
        dup=[c for c,n in collections.Counter(e['貼文代碼'] for e in L).items() if n>1]
        print(f'共 {len(L)} 篇；有真實最高讚留言 {sum(bool(e.get("最高讚留言")) for e in L)}；有同作者沒爆對照 {sum(bool(e.get("同作者沒爆的文")) for e in L)}')
        print('讀者反應',collections.Counter(e['讀者反應'] for e in L).most_common()); print('題材',collections.Counter(e['題材'] for e in L).most_common()); print('寫法',collections.Counter(e['寫法'] for e in L).most_common())
        print('缺欄位',bad or '無','重複',dup or '無'); sys.exit(bool(bad or dup))
    k=sys.argv[2]; n=int(sys.argv[3]) if len(sys.argv)>3 else 8
    for e in sorted((e for e in L if k in (e['題材'],e['寫法'],e['讀者反應'])),key=lambda e:-e['讚數'])[:n]:
        print(json.dumps(e,ensure_ascii=False))
main()
