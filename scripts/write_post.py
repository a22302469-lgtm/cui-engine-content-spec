# 用法：python3 -I write_post.py <帳號代號> <模型> <素材檔路徑>
# 透過 OpenRouter 寫一篇改寫稿；金鑰由環境的 Network secret 自動帶入（這裡用假值）。
import json,sys,os,urllib.request
D=os.path.dirname(os.path.abspath(__file__))
P=json.load(open(os.path.join(D,'personas.json')));R=open(os.path.join(D,'rules.txt')).read()
acct,model,srcf=sys.argv[1:4]; src=open(srcf,encoding='utf-8').read().strip()
msgs=[{"role":"system","content":f"你是台灣 Threads 帳號的寫手。\n{P[acct]}\n\n{R}"},
{"role":"user","content":f"以下是一篇 Threads 上真實爆紅的貼文。請用這個帳號的口吻寫一篇新的 Threads 貼文：只沿用它「為什麼讓人停下來、留言、轉給朋友」的結構，題材、角色、台詞、結尾全部換新，不能和原文連續 8 個字以上相同，長度最多比原文多三成。原文提到照片或影片的，改成不靠圖也看得懂。只輸出貼文本身，不要任何說明。\n\n原文：\n{src}"}]
body=json.dumps({"model":model,"messages":msgs,"temperature":0.8,"max_tokens":4000}).encode()
r=urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",data=body,headers={"Authorization":"Bearer sk-or-v1-dummy","Content-Type":"application/json"})
j=json.load(urllib.request.urlopen(r,timeout=180))
print((j["choices"][0]["message"]["content"] or "").strip())
