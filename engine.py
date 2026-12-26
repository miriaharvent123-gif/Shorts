import json, math, random, subprocess, time, wave, argparse
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import bank

W, H, FPS, SR = 1080, 1920, 30, 44100
ROOT = Path(__file__).parent; OUT = ROOT / "videos"; HIST = ROOT / "history.json"
DUR, REVEAL = 13.0, 7.6
# top, bottom, accent, second
THEMES = [((66,32,170),(18,9,66),(255,209,48),(255,92,138)),
          ((0,122,140),(3,32,58),(255,190,60),(108,240,194)),
          ((214,52,104),(58,10,60),(255,226,89),(110,214,255)),
          ((30,92,224),(10,18,70),(160,255,96),(255,146,76)),
          ((232,98,36),(80,18,40),(255,240,140),(80,226,214))]
INK, GREEN = (30,22,56), (52,214,122)

@lru_cache(None)
def font(size, weight="Black"):
    path = subprocess.check_output(["fc-match","-f","%{file}|%{index}",f"Inter Display:style={weight}"],text=True).split("|")
    f = ImageFont.truetype(path[0], size, index=int(path[1]) & 0xffff)
    try: f.set_variation_by_name(weight)
    except Exception: pass
    return f

def fit(text, size, maxw):
    while font(size).getlength(text) > maxw: size -= 4
    return size

@lru_cache(3000)
def text_img(text, size, color=(255,255,255), maxw=920, stroke=True):
    size = fit(text, size, maxw); f = font(size); s = size//14 if stroke else 0
    im = Image.new("RGBA", (int(f.getlength(text))+size, int(size*1.6)))
    d = ImageDraw.Draw(im); c = (im.width/2, im.height/2)
    if stroke: d.text((c[0],c[1]+size*.09), text, font=f, fill=(10,4,30,150), anchor="mm", stroke_width=s, stroke_fill=(10,4,30,150))
    d.text(c, text, font=f, fill=color, anchor="mm", stroke_width=s, stroke_fill=INK)
    return im

@lru_cache(600)
def block(w, h, label, face, ink=INK, size=100):
    """Extruded, glossy tile, supersampled for clean edges."""
    S, depth = 2, 22
    im = Image.new("RGBA", (w*S, (h+depth)*S)); d = ImageDraw.Draw(im); r = min(w,h)//4*S
    side = tuple(int(c*.58) for c in face)
    for i in range(depth*S, 0, -2):
        d.rounded_rectangle((0,i,w*S-1,h*S-1+i), r, fill=side)
    d.rounded_rectangle((0,0,w*S-1,h*S-1), r, fill=face)
    gloss = Image.new("RGBA", im.size)
    ImageDraw.Draw(gloss).rounded_rectangle((12,10,w*S-13,h*S*.46), r-8, fill=(255,255,255,55))
    im.alpha_composite(gloss)
    d = ImageDraw.Draw(im); d.rounded_rectangle((5,5,w*S-6,h*S-6), r-4, outline=(255,255,255,150), width=5)
    fs = fit(label, size*S, int(w*S*.84))
    d.text((w*S/2, h*S/2), label, font=font(fs), fill=ink, anchor="mm")
    return im.resize((w, h+depth), Image.LANCZOS)

@lru_cache(600)
def shadow(w, h):
    im = Image.new("RGBA", (w+120, h+120))
    ImageDraw.Draw(im).rounded_rectangle((60,60,w+60,h+60), min(w,h)//4, fill=(5,0,25,130))
    return im.filter(ImageFilter.GaussianBlur(24))

def put(canvas, im, x, y, scale=1.0, alpha=1.0, rx=0.0, ry=0.0, rz=0.0):
    """Place a layer in 3D: rotate on x/y/z, then project with perspective."""
    if scale <= .02 or alpha <= .01: return
    w, h = im.width*scale, im.height*scale; F = 1600; pts = []
    for px, py in ((-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)):
        X, Y, Z = px*math.cos(rz)-py*math.sin(rz), px*math.sin(rz)+py*math.cos(rz), 0
        Y, Z = Y*math.cos(rx)-Z*math.sin(rx), Y*math.sin(rx)+Z*math.cos(rx)
        X, Z = X*math.cos(ry)+Z*math.sin(ry), -X*math.sin(ry)+Z*math.cos(ry)
        k = F/(F+Z); pts.append((x+X*k, y+Y*k))
    xs, ys = zip(*pts); x0, y0 = math.floor(min(xs)), math.floor(min(ys))
    bw, bh = math.ceil(max(xs))-x0, math.ceil(max(ys))-y0
    if bw < 2 or bh < 2: return
    A, b = [], []
    for (dx,dy),(sx,sy) in zip(pts, ((0,0),(im.width,0),(im.width,im.height),(0,im.height))):
        dx, dy = dx-x0, dy-y0
        A += [[dx,dy,1,0,0,0,-sx*dx,-sx*dy],[0,0,0,dx,dy,1,-sy*dx,-sy*dy]]; b += [sx,sy]
    try: co = np.linalg.solve(np.array(A,float), np.array(b,float))
    except np.linalg.LinAlgError: return
    out = im.transform((bw,bh), Image.PERSPECTIVE, tuple(co), Image.BICUBIC)
    if alpha < 1: out.putalpha(out.getchannel("A").point(lambda v: int(v*alpha)))
    # crop to the canvas
    cx, cy = max(0,-x0), max(0,-y0)
    if cx < bw and cy < bh and x0 < canvas.width and y0 < canvas.height:
        canvas.alpha_composite(out, (max(0,x0),max(0,y0)), (cx,cy))

clamp = lambda v: max(0.0, min(1.0, v))
ease = lambda v: 1-(1-clamp(v))**3
def spring(v): return 0 if v <= 0 else 1-math.exp(-6*v)*math.cos(11*v) if v < 1.6 else 1

def background(theme):
    top, bot = np.array(theme[0],float), np.array(theme[1],float)
    y, x = np.mgrid[0:H,0:W].astype(np.float32)
    img = top + (bot-top)*(y/H)[...,None]
    glow = np.exp(-(((x-W/2)/620)**2+((y-760)/620)**2))[...,None]
    img = img + glow*55
    img *= (1-.42*np.clip((((x-W/2)/W)**2+((y-H/2)/H)**2)*2,0,1))[...,None]
    img += np.random.default_rng(1).normal(0,1.4,(H,W,1))
    return Image.fromarray(np.clip(img,0,255).astype(np.uint8)).convert("RGBA")

def depth_layers(theme, rng):
    items = []
    for z, n, size, blur, a in ((.3,11,110,9,.30),(.6,7,150,3,.34),(1.5,4,290,20,.28)):
        for i in range(n):
            col = theme[2] if rng.random() < .5 else theme[3]
            tile = block(size,size,rng.choice("ABCDEFGHKMNRSTW?"),col,size=int(size*.6))
            pad = Image.new("RGBA",(tile.width+80,tile.height+80)); pad.alpha_composite(tile,(40,40))
            px = rng.choice([rng.uniform(-30,200), rng.uniform(880,1110)]) if z > 1 else rng.uniform(0,W)
            items.append((pad.filter(ImageFilter.GaussianBlur(blur)), px, rng.uniform(0,H), z, a, rng.uniform(0,6.28)))
    return items

# ---------- puzzles ----------
def pool():
    out = []
    for i,l in enumerate(bank.WORDS.splitlines()):
        w,lv,clue,ex = l.split("|")
        out.append(dict(id="w-"+w, type=("scramble","missing")[i%2], word=w.upper(), level=lv, clue=clue, after=ex))
    for l in bank.CHOICES.splitlines():
        s,lv,a,b,c,rule = l.split("|")
        out.append(dict(id="c-"+s, type="choice", sentence=s, options=[a,b,c], answer=a, level=lv, after=rule))
    for l in bank.ODD.splitlines():
        *ws,odd,lv,why = l.split("|")
        out.append(dict(id="o-"+odd+ws[0], type="odd", options=ws+[odd], answer=odd, level=lv, after=why))
    return out

HOOKS = {"scramble":("UNSCRAMBLE IT!","Can you find the word?"), "missing":("MISSING LETTERS!","Complete the word"),
         "choice":("DON'T GET IT WRONG!","Pick the right answer"), "odd":("ODD ONE OUT!","Which one doesn't belong?")}

def scene(c, p, t, th, seed):
    rng = random.Random(seed); acc = th[2]; rev = t-REVEAL; kind = p["type"]
    sway = math.sin(t*1.3)
    def tile(im, x, y, delay, **kw):
        t0 = t+.3
        k = spring((t0-delay)*1.6)
        if t0 < delay: return
        put(c, shadow(im.width, im.height), x+18, y+42, kw.get("scale",1)*k, .9*clamp((t0-delay)*5))
        kw["scale"] = kw.get("scale",1)*(.4+.6*k)
        put(c, im, x, y+(1-ease((t0-delay)*3))*500, **kw)
    if kind in ("scramble","missing"):
        word = p["word"]; n = len(word); size = min(190, (940-(n-1)*14)//n)
        xs = [W/2+(i-(n-1)/2)*(size+14) for i in range(n)]
        order = list(range(n))
        while kind == "scramble" and "".join(word[i] for i in order) == word: rng.shuffle(order)
        hidden = set(rng.sample(range(1,n), 2 if n > 5 else 1)) if kind == "missing" else set()
        for slot, i in enumerate(order):
            bob = math.sin(t*3+slot*.7)*9
            if kind == "scramble":
                m = ease((rev-slot*.04)*2.4)
                x = xs[slot]+(xs[i]-xs[slot])*m; y = 880+bob-math.sin(m*math.pi)*(170 if i%2 else -170)
                face = GREEN if rev > .6 else (255,255,255)
                tile(block(size,int(size*1.15),word[i],face,size=int(size*.68)), x, y, .05+slot*.06,
                     ry=math.sin(m*math.pi)*1.1+sway*.12, rz=(1-m)*math.sin(t*2+slot)*.06)
            else:
                flip = clamp((rev-slot*.05)*2.5) if i in hidden else 0
                if i in hidden:
                    lab, face = ((word[i], GREEN) if flip > .5 else ("?", acc))
                else: lab, face = word[i], (255,255,255)
                tile(block(size,int(size*1.15),lab,face,size=int(size*.68)), xs[i], 880+bob, .05+i*.06,
                     ry=(flip if flip <= .5 else flip-1)*math.pi+sway*.12,
                     scale=1+(.05*math.sin(t*8) if i in hidden and rev < 0 else 0))
        put(c, text_img("HINT", 42, acc), W/2, 1100, alpha=clamp((t-3.2)*3))
        put(c, text_img(p["clue"], 58), W/2, 1180, spring((t-3.2)*1.5), alpha=clamp((t-3.2)*4))
    else:
        opts = p["options"][:]; rng.shuffle(opts)
        if kind == "choice":
            words, lines = p["sentence"].split(), [""]
            for w in words:
                if len(lines[-1]+w) > 18: lines.append("")
                lines[-1] += w+" "
            for i,l in enumerate(lines):
                put(c, text_img(l.strip(), 78), W/2, 640+i*105, spring((t+.3-i*.08)*1.5))
        for i, o in enumerate(opts):
            right = o == p["answer"]
            if kind == "choice": x, y, bw, bh = W/2, 900+i*165, 760, 130
            else: x, y, bw, bh = W/2+(-225 if i%2 == 0 else 225), 730+(i//2)*310, 400, 250
            face = GREEN if right and rev > 0 else (255,255,255)
            pop = 1+.12*math.sin(clamp(rev*2.5)*math.pi)+.03*math.sin(max(0,rev)*7) if right and rev > 0 else 1
            gone = 0 if right else ease(rev*3)
            tile(block(bw,bh,o,face,size=76), x, y+math.sin(t*2.6+i)*8, .25+i*.12,
                 scale=pop*(1-.15*gone), alpha=1-.7*gone, ry=sway*.14, rx=math.sin(t*1.7+i)*.07)

def frame(i, p, bg, layers, th, seed):
    t = i/FPS; c = bg.copy(); rev = t-REVEAL
    for im,x,y,z,a,ph in layers:
        yy = (y - t*55*z) % (H+400) - 200
        put(c, im, x+math.sin(t*.7+ph)*30*z, yy, alpha=a, rz=ph+t*.25*(1 if ph > 3 else -1), ry=math.sin(t+ph)*.6)
    title, sub = HOOKS[p["type"]]
    punch = 1+.22*math.exp(-t*7)
    put(c, block(250,82,"LEVEL "+p["level"],th[2],size=42), W/2, 215, spring(t*2+.4), rz=-.02)
    put(c, text_img(title, 100), W/2, 370, punch, rz=math.sin(t*14)*.025*math.exp(-t*2))
    put(c, text_img(sub, 52, th[2]), W/2, 475, alpha=clamp(t*4+.3))
    scene(c, p, t, th, seed)
    if 1.6 <= t < REVEAL:
        left = REVEAL-t; num = min(6, math.ceil(left)); beat = 1-(left % 1)
        ring = Image.new("RGBA",(440,440)); d = ImageDraw.Draw(ring)
        d.ellipse((40,40,400,400), fill=(15,6,40,190), outline=(255,255,255,45), width=30)
        d.arc((40,40,400,400), -90, -90+360*left/(REVEAL-1.6), fill=th[3] if left < 2 else th[2], width=30)
        put(c, ring.resize((220,220), Image.LANCZOS), W/2, 1440)
        put(c, text_img(str(num), 104), W/2, 1440, 1+.3*math.exp(-beat*8))
    if rev >= 0:
        r = random.Random(seed+9)
        for k in range(150):
            ang, sp = r.uniform(0,6.28), r.uniform(300,1300)
            x = W/2+math.cos(ang)*sp*(1-math.exp(-rev*2.2))*.8
            y = 880+math.sin(ang)*sp*(1-math.exp(-rev*2.2))*.7+330*rev*rev
            chip = Image.new("RGBA",(r.randint(16,30),r.randint(24,44)), r.choice([th[2],th[3],GREEN,(255,255,255)])+(255,))
            put(c, chip, x, y, alpha=clamp(3.2-rev), rx=rev*r.uniform(3,12), rz=r.random()*6+rev*4)
        k = spring((rev-.7)*1.4)
        if rev > .7:
            put(c, block(900,230,"",(255,255,255)), W/2, 1440, k)
            answer = p.get("word") or p["answer"].upper()
            put(c, text_img(answer, 80, (20,150,85), 820, False), W/2, 1392, k)
            put(c, text_img(p["after"], 46, INK, 840, False), W/2, 1495, k)
        put(c, text_img("Got it? Comment YES or NO!", 56, th[2]), W/2, 1615, spring((t-10.4)*1.4)*(1+.025*math.sin(t*7)))
        if rev < .35:
            c.alpha_composite(Image.new("RGBA",(W,H),(255,255,255,int(170*(1-rev/.35)))))
    ImageDraw.Draw(c).rounded_rectangle((60,60,60+max(12,960*t/DUR),72), 6, fill=th[2])
    if 0 <= rev < .5:  # camera punch
        z = 1+.06*math.exp(-rev*9); cw, ch = W/z, H/z; dx = math.sin(rev*70)*14*math.exp(-rev*8)
        x0 = min(max((W-cw)/2+dx,0),W-cw)
        c = c.resize((W,H), Image.BICUBIC, box=(x0,(H-ch)/2,x0+cw,(H-ch)/2+ch))
    return c.convert("RGB")

# ---------- original synthesized audio ----------
def soundtrack(path, seed):
    rng = np.random.default_rng(seed); mix = np.zeros(int(DUR*SR))
    def add(sig, at, vol):
        s = int(at*SR); n = min(len(sig), len(mix)-s)
        if n > 0: mix[s:s+n] += sig[:n]*vol
    tt = lambda d: np.arange(int(d*SR))/SR
    def tone(f0, f1, d, decay):
        x = tt(d); f = f1+(f0-f1)*np.exp(-x*30)
        return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-x*decay)*np.minimum(1,x*500)
    def bell(f, d=1.4):
        x = tt(d)
        return sum(a*np.sin(2*np.pi*f*m*x)*np.exp(-x*k) for m,a,k in ((1,1,3),(2.76,.45,6),(5.4,.2,10)))*np.minimum(1,x*400)
    def whoosh(d):
        x = tt(d); noise = rng.standard_normal(len(x)); out = np.zeros(len(x)); lo = band = 0.0
        for i,v in enumerate(noise):
            f = 2*math.sin(math.pi*(300+3600*(i/len(x))**2)/SR)
            lo += f*band; band += f*(v-lo-.5*band); out[i] = band
        return out/np.abs(out).max()*np.sin(np.pi*x/d)**2
    add(whoosh(.55), 0, .5); add(tone(320,55,.5,9), .02, .8)
    for k in range(7): add(tone(900+k*90,450+k*60,.12,35), .12+k*.075, .25)
    for k in range(6):
        add(tone(2400,1700 if k < 4 else 2300,.08,70), 1.6+k, .34)
        if k >= 4: add(tone(1500,1200,.08,70), 2.1+k, .25)
    add(bell(1318), 3.2, .16)
    add(whoosh(1.3), REVEAL-1.3, .45); add(tone(200,42,.8,6), REVEAL, .9)
    for k,f in enumerate((523.25,659.25,783.99,1046.5)): add(bell(f,2), REVEAL+k*.085, .22)
    for k in range(18): add(bell(rng.uniform(2000,4200),.35), REVEAL+.3+k*.07, .035)
    add(tone(700,380,.2,18), REVEAL+.7, .4); add(bell(880), 10.4, .18); add(bell(1174.66), 10.55, .18)
    root = rng.choice([196.0,220.0,246.94]); scale = [0,3,5,7,10,12]; motif = rng.choice(scale,8)
    for k in range(int(DUR/.25)):
        add(tone(root*2**(motif[k%8]/12+1), root*2**(motif[k%8]/12+1), .3, 13), k*.25, .075)
        if k % 4 == 0: add(tone(root/2, root/2, .8, 5), k*.25, .2)
    mix = np.tanh(mix*1.1); mix[-SR//4:] *= np.linspace(1,0,SR//4)
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*30000).astype(np.int16).tobytes())

def render(p, seed):
    OUT.mkdir(exist_ok=True); rng = random.Random(seed); th = THEMES[seed % len(THEMES)]
    name = f"{time.strftime('%Y%m%d-%H%M%S')}-{p['type']}-{seed%10000}"
    wav = OUT/(name+".wav"); soundtrack(wav, seed)
    bg, layers = background(th), depth_layers(th, rng); tmp = OUT/(name+".part.mp4")
    ff = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-i",str(wav),"-c:v","libx264","-preset","slow","-crf","17","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5",
        "-ar","48000","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",str(tmp)], stdin=subprocess.PIPE)
    for i in range(int(DUR*FPS)):
        ff.stdin.write(frame(i,p,bg,layers,th,seed).tobytes())
    ff.stdin.close()
    if ff.wait(): raise RuntimeError("ffmpeg failed")
    final = OUT/(name+".mp4"); tmp.rename(final); wav.unlink()
    title = f"{HOOKS[p['type']][0].title()} English Puzzle ({p['level']}) #Shorts"
    final.with_suffix(".txt").write_text(title+"\n\nSolve it before the timer ends!\n#LearnEnglish #EnglishQuiz\n")
    return final

def generate(count, kind=None):
    for _ in range(count):
        used = json.loads(HIST.read_text()) if HIST.exists() else []
        left = [p for p in pool() if p["id"] not in used and kind in (None,p["type"])]
        if not left: print("No unused puzzles left. Add lines to bank.py."); return
        p = random.choice(left); print(render(p, random.randrange(10**8)), flush=True)
        HIST.write_text(json.dumps(used+[p["id"]]))

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("-n",type=int,default=1); a.add_argument("--type",choices=list(HOOKS)+["vault"])
    x = a.parse_args()
    if x.type == "vault":
        import vault; vault.generate(x.n)
    else: generate(x.n, x.type)
