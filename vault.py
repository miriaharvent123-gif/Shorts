import json, math, random, subprocess, time, wave
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw
import engine as E

DUR, START, ROUND, THINK = 23.0, 1.2, 6.0, 4.2
END = START+3*ROUND
SECRET = "FRIEND"   # one golden letter per episode; viewers collect them
STATE = E.ROOT/"vault.json"

@lru_cache(64)
def hero(mood, blink, color):
    """Kubi, the channel mascot."""
    im = Image.new("RGBA",(340,370)); im.alpha_composite(E.block(280,280,"",color),(30,40))
    d = ImageDraw.Draw(im); ink = E.INK
    for x in (115,225):
        if blink or mood == "happy": d.arc((x-30,135,x+30,185),200,340,fill=ink,width=13)
        else:
            d.ellipse((x-33,122,x+33,198),fill="white",outline=ink,width=6)
            d.ellipse((x-15,148,x+17,186),fill=ink); d.ellipse((x-6,153,x+5,164),fill="white")
    if mood == "happy": d.chord((120,200,220,278),0,180,fill=ink); d.ellipse((145,250,195,274),fill=(255,110,130))
    elif mood == "worried":
        d.ellipse((150,222,190,262),fill=ink)
        d.polygon([(285,75),(265,120),(305,120)],fill=(120,210,255)); d.ellipse((265,100,305,140),fill=(120,210,255))
    else: d.arc((125,190,215,255),20,160,fill=ink,width=12)
    return im

def lock(c, x, y, is_open, age, accent):
    k = E.spring(age*1.5) if is_open else 0
    im = Image.new("RGBA",(180,240)); d = ImageDraw.Draw(im); lift = int(34*min(k,1.2))
    d.arc((40,40-lift,140,150-lift),180,360,fill=(225,230,245),width=22)
    d.line((51,95-lift,51,125),fill=(225,230,245),width=22); d.line((129,95-lift,129,125-lift),fill=(225,230,245),width=22)
    im.alpha_composite(E.block(150,115,"✓" if is_open else "?",E.GREEN if is_open else accent,size=70),(15,103))
    E.put(c, im, x, y, 1+.25*math.sin(E.clamp(age*3)*math.pi) if is_open else 1, ry=math.sin(age*9)*math.exp(-age*4) if is_open else 0)

def frame(t, rounds, ep, bg, layers, th, seed):
    c = bg.copy(); acc = th[2]
    for im,x,y,z,a,ph in layers:
        E.put(c, im, x+math.sin(t*.7+ph)*30*z, (y-t*55*z)%(E.H+400)-200, alpha=a, rz=ph+t*.2)
    E.put(c, E.text_img(("OPEN THE VAULT!","HELP KUBI GET IN!","BEAT THE 3 LOCKS!")[ep%3],100), E.W/2, 260, 1+.2*math.exp(-t*7))
    E.put(c, E.text_img(f"Episode {ep}  •  3 words, 3 locks",48,acc), E.W/2, 360)
    r = min(2,max(0,int((t-START)//ROUND))); local = t-START-r*ROUND; solved = local >= THINK
    for i in range(3):
        age = t-(START+i*ROUND+THINK)
        lock(c, E.W/2+(i-1)*230, 530, age >= 0, max(0,age), acc)
    mood = "happy" if (solved or t >= END) else "worried" if local > 2.4 else "idle"
    if t < END:
        word, clue, level, order = rounds[r]; n = len(word); size = min(170,(940-(n-1)*14)//n)
        E.put(c, E.block(360 if r == 2 else 250,76,"BOSS LOCK!" if r == 2 else "LEVEL "+level,th[3] if r == 2 else acc,size=40), E.W/2, 710)
        for slot,i in enumerate(order):
            m = E.ease((local-THINK-slot*.04)*2.6)
            x0, x1 = (E.W/2+(k-(n-1)/2)*(size+14) for k in (slot,i))
            tile = E.block(size,int(size*1.15),"?" if r == 2 and slot == 0 and not solved else word[i],E.GREEN if m > .5 else (255,255,255),size=int(size*.68))
            y = 870+math.sin(t*3+slot*.7)*8-math.sin(m*math.pi)*(130 if i%2 else -130)
            k = E.spring(((t if r == 0 else local)+.3-slot*.06)*1.6)
            E.put(c, E.shadow(tile.width,tile.height), x0+(x1-x0)*m+16, y+38, k, .8)
            E.put(c, tile, x0+(x1-x0)*m, y, k, ry=math.sin(m*math.pi)*1.1+math.sin(t*1.3)*.12)
        E.put(c, E.text_img(clue,56), E.W/2, 1050, alpha=E.clamp((local-1.2)*4))
        if not solved:
            left = THINK-local
            E.put(c, E.text_img(str(math.ceil(min(left,THINK))),110,th[3] if left < 2 else acc), E.W/2, 1180, 1+.3*math.exp(-(1-left%1)*8))
    else:
        a = t-END; k = E.ease(a*1.4)
        E.put(c, E.block(520,520,"",(70,66,96)), E.W/2, 990)
        E.put(c, E.block(430,430,SECRET[(ep-1)%len(SECRET)],acc,size=300), E.W/2, 990, E.spring((a-.5)*1.3))
        if k < 1: E.put(c, E.block(460,460,"VAULT",(160,166,190),size=110), E.W/2-k*560, 990, ry=k*1.45)
        E.put(c, E.text_img(f"Secret letter {(ep-1)%len(SECRET)+1} of {len(SECRET)}!",66), E.W/2, 680, E.spring((a-.8)*1.4))
        E.put(c, E.text_img("Collect them all. Follow for more!",52,acc), E.W/2, 1300, E.spring((a-1.6)*1.4))
    jump = abs(math.sin(local*7))*110*math.exp(-max(0,local-THINK)*1.5) if solved and t < END else 0
    jump = abs(math.sin((t-END)*6))*70 if t >= END else jump
    shake = math.sin(t*45)*5 if mood == "worried" else 0
    E.put(c, hero(mood, (t%2.7) > 2.58, th[3]), E.W/2+shake, 1470-jump+math.sin(t*3)*7, E.spring(t+.3), rz=math.sin(t*2)*.05)
    ImageDraw.Draw(c).rounded_rectangle((60,60,60+max(12,960*t/DUR),72),6,fill=acc)
    return c.convert("RGB")

def soundtrack(path, seed):
    SR = E.SR; rng = np.random.default_rng(seed); mix = np.zeros(int(DUR*SR))
    def add(at, f0, f1, d, decay, vol, noise=0.0):
        x = np.arange(int(d*SR))/SR; f = f1+(f0-f1)*np.exp(-x*25)
        s = np.sin(2*np.pi*np.cumsum(f)/SR)*(1-noise)+rng.standard_normal(len(x))*noise
        s *= np.exp(-x*decay)*np.minimum(1,x*400)
        i = int(at*SR); n = min(len(s),len(mix)-i); mix[i:i+n] += s[:n]*vol
    add(0,300,55,.6,8,.8); add(0,900,900,.25,14,.2,.9)
    for r in range(3):
        s = START+r*ROUND
        for k in range(6): add(s+.06*k, 800+k*110, 400+k*60, .12, 35, .2)
        for k in range(int(THINK)): add(s+THINK-1-k, 2300, 1700, .08, 70, .3)
        for k,v in enumerate((2.6,3.4)): add(s+v, 520-k*90, 260, .25, 12, .2)   # Kubi's nervous squeak
        add(s+THINK, 1800, 900, .1, 40, .5, .6); add(s+THINK+.1, 160, 70, .4, 10, .8, .1)   # lock clunk
        for k,f in enumerate((523.25,659.25,783.99)): add(s+THINK+.2+k*.09, f*(1+r*.122), f*(1+r*.122), 1.2, 4, .2)
    add(END, 90, 45, 1.3, 2, .6, .25)
    for k,f in enumerate((523.25,659.25,783.99,1046.5,1318.5)): add(END+.6+k*.12, f, f, 2.5, 2, .18)
    for k in range(int(DUR/.3)):
        f = 220*2**([0,3,7,10,12,10,7,3][k%8]/12); add(k*.3, f, f, .35, 11, .07)
    mix = np.tanh(mix); mix[-SR//3:] *= np.linspace(1,0,SR//3)
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*30000).astype(np.int16).tobytes())

def generate(count):
    for _ in range(count):
        used = json.loads(E.HIST.read_text()) if E.HIST.exists() else []
        left = [l.split("|") for l in E.bank.WORDS.splitlines() if "w-"+l.split("|")[0] not in used]
        if len(left) < 3: print("Need 3 unused words. Add lines to bank.py."); return
        seed = random.randrange(10**8); rng = random.Random(seed)
        ep = json.loads(STATE.read_text()) if STATE.exists() else 1
        picks = sorted(rng.sample(left,3), key=lambda p: p[1])   # easy to hard
        rounds = []
        for w,level,clue,_ in picks:
            order = list(range(len(w)))
            while "".join(w[i] for i in order) == w: rng.shuffle(order)
            rounds.append((w.upper(),clue,level,order))
        th = E.THEMES[ep % len(E.THEMES)]; E.OUT.mkdir(exist_ok=True)
        name = f"{time.strftime('%Y%m%d-%H%M%S')}-vault-ep{ep}"
        wav, tmp = E.OUT/(name+".wav"), E.OUT/(name+".part.mp4"); soundtrack(wav,seed)
        bg, layers = E.background(th), E.depth_layers(th,rng)
        ff = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920","-r","30","-i","-",
            "-i",str(wav),"-c:v","libx264","-preset","slow","-crf","17","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5",
            "-ar","48000","-c:a","aac","-shortest",str(tmp)], stdin=subprocess.PIPE)
        for i in range(int(DUR*30)):
            ff.stdin.write(frame(i/30,rounds,ep,bg,layers,th,seed).tobytes())
        ff.stdin.close()
        if ff.wait(): raise RuntimeError("ffmpeg failed")
        final = E.OUT/(name+".mp4"); tmp.rename(final); wav.unlink()
        final.with_suffix(".txt").write_text(f"Open the Vault, Episode {ep}: can you solve all 3? #Shorts\n\n#LearnEnglish #WordPuzzle\n")
        E.HIST.write_text(json.dumps(used+["w-"+p[0] for p in picks])); STATE.write_text(json.dumps(ep+1))
        print(final, flush=True)
