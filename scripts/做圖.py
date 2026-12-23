# 自己做哏圖（Josh 12-24：爆文多是影片拿不到照片時，不要退回純文字）。
# 用法：python3 -I 做圖.py chat 輸出.png 對話.json   # [["左","媽：吃飽沒"],["右","吃了"],...] 左＝對方、右＝自己，灰綠泡泡，像聊天截圖風但不仿任何 App 商標
#       python3 -I 做圖.py card 輸出.png 文字檔         # 白底大字圖卡，第一行當標題
# 規則：一眼看得出是哏圖；不放真人名、頭貼、App 商標，不假冒真實機構或真人截圖。
import sys,json
from PIL import Image,ImageDraw,ImageFont
F="/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
def font(n): return ImageFont.truetype(F,n)
def wrap(d,t,f,w):
    out=[]
    for para in t.split("\n"):
        line=""
        for ch in para:
            if d.textlength(line+ch,font=f)>w: out.append(line); line=ch
            else: line+=ch
        out.append(line)
    return out
def chat(out,msgs,W=1080):
    f=font(46); tmp=ImageDraw.Draw(Image.new("RGB",(1,1))); blocks=[]
    for side,t in msgs:
        ls=wrap(tmp,t,f,W*0.62); bw=max(tmp.textlength(l,font=f) for l in ls)+60; bh=len(ls)*62+40
        blocks.append((side,ls,bw,bh))
    H=80+sum(b[3]+30 for b in blocks)+40
    im=Image.new("RGB",(W,H),(232,236,240)); d=ImageDraw.Draw(im); y=80
    for side,ls,bw,bh in blocks:
        x=50 if side=="左" else W-50-bw; col=(255,255,255) if side=="左" else (162,228,120)
        d.rounded_rectangle([x,y,x+bw,y+bh],radius=34,fill=col)
        for i,l in enumerate(ls): d.text((x+30,y+20+i*62),l,font=f,fill=(20,20,20))
        y+=bh+30
    im.save(out)
def card(out,text,W=1080):
    lines=text.strip().split("\n"); tf=font(70); bf=font(52); tmp=ImageDraw.Draw(Image.new("RGB",(1,1)))
    tl=wrap(tmp,lines[0],tf,W-140); bl=wrap(tmp,"\n".join(lines[1:]),bf,W-140) if len(lines)>1 else []
    H=max(W,140+len(tl)*90+40+len(bl)*72+140)
    im=Image.new("RGB",(W,H),(255,250,235)); d=ImageDraw.Draw(im); y=140
    for l in tl: d.text((70,y),l,font=tf,fill=(30,30,30)); y+=90
    y+=40
    for l in bl: d.text((70,y),l,font=bf,fill=(70,70,70)); y+=72
    im.save(out)
if __name__=="__main__":
    m,o,src=sys.argv[1:4]
    if m=="chat": chat(o,json.load(open(src,encoding="utf-8")))
    else: card(o,open(src,encoding="utf-8").read())
