import json,sys
for f,a in (("/tmp/s41/out10.json",251),("/tmp/s41/out11.json",276)):
    try: d=json.load(open(f))
    except FileNotFoundError: print("missing",f); continue
    assert [x["p"] for x in d]==[f"{i:03d}" for i in range(a,a+25)],f
    for x in d:
        s=set(x["stop"]); assert len(s)==len(x["stop"])<=8,x["p"]
        assert set(x["like"])|set(x["comment"])|set(x["share"])<=s,x["p"]
        assert len(x["comment"])<=2 and len(x["share"])<=2 and len(x["bad"])<=2,x["p"]
        for v in x["bad"].values(): assert len(v[0])<=15 and len(v[1])<=10,(x["p"],v)
    print("ok",f,len(d),"stops",sum(len(x["stop"]) for x in d),"likes",sum(len(x["like"]) for x in d))
