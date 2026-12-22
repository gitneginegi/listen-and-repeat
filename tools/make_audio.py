"""Generate the sentence audio used by index.html.

Usage: pip install edge-tts && python tools/make_audio.py index.html audio
Reads the ALL sentence list from index.html and writes audio/f/NNN.mp3 (female)
and audio/m/NNN.mp3 (male), where NNN is the 1-based position in ALL.
Sentences with lv 6 (Versant-style test) get one file each in audio/v, with the speaker changing
from sentence to sentence at normal speed.
Existing files are skipped, so after adding sentences at the end of ALL just run it again.
Set CA_BUNDLE to a certificate file if your network needs one.
"""
import asyncio,ssl,os,sys,json,re
import edge_tts, edge_tts.network as n, edge_tts.communicate as c
if os.environ.get("CA_BUNDLE"):
    ctx=ssl.create_default_context(cafile=os.environ["CA_BUNDLE"])
    n.SSL_CTX=ctx; c.SSL_CTX=ctx
html=open(sys.argv[1],encoding="utf-8").read()
ALL=json.loads(re.search(r"const ALL=(\[.*?\]);\n",html).group(1))
out=sys.argv[2]
V={"f":"en-US-JennyNeural","m":"en-US-AndrewNeural"}
VT=["en-US-JennyNeural","en-US-AndrewNeural","en-US-AriaNeural","en-US-BrianNeural","en-US-AvaNeural","en-US-GuyNeural"]
sem=asyncio.Semaphore(8)
async def one(g,k,t,name,rate):
    p=f"{out}/{g}/{k+1:03d}.mp3"
    if os.path.exists(p) and os.path.getsize(p)>0: return
    async with sem:
        for a in range(4):
            try:
                await edge_tts.Communicate(t,name,rate=rate,proxy=os.environ.get("HTTPS_PROXY")).save(p+".tmp")
                os.replace(p+".tmp",p); return
            except Exception as e:
                await asyncio.sleep(2*(a+1))
        print("FAIL",g,k,file=sys.stderr)
async def main():
    for g in ("f","m","v"): os.makedirs(f"{out}/{g}",exist_ok=True)
    jobs=[]
    for k,x in enumerate(ALL):
        if x["lv"]==6: jobs.append(one("v",k,x["en"],VT[k%len(VT)],"+0%"))
        else: jobs+=[one(g,k,x["en"],V[g],"-5%") for g in V]
    await asyncio.gather(*jobs)
asyncio.run(main())
print(len(ALL))
