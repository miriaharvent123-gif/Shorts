import json, math, random, subprocess, time
from PIL import ImageDraw
import engine as E
import vault as V

# level|start|word|clue|word|clue|word|clue   (each step changes ONE letter)
LADDERS = """A1|CAT|COT|A small bed|DOT|A tiny round mark|DOG|It says woof
A1|PIG|BIG|Not small|BAG|You carry things in it|BAT|It flies at night
A1|HAT|HOT|Not cold|DOT|A tiny round mark|DOG|A pet that barks
A1|SUN|FUN|A good time|FAN|It moves the air|MAN|An adult male
A2|LOVE|LIVE|To have your home|LIKE|To enjoy|BIKE|It has two wheels
A2|HOME|COME|Opposite of go|CAME|Past of come|CAKE|A sweet birthday food
A2|MILK|MILE|About 1.6 km|MINE|It belongs to me|NINE|Eight plus one
A2|BOOK|COOK|To make food|COOL|A little cold|POOL|You swim in it
A2|FIVE|FIRE|It is very hot|HIRE|To give someone a job|HERE|In this place
A2|WALK|TALK|To speak|TALL|Not short|BALL|You kick it
A2|RAIN|MAIN|Most important|MAIL|Letters and parcels|NAIL|At the end of a finger
A2|SEAT|MEAT|Chicken or beef|MEET|To see a person|FEET|You stand on them
A2|LAMP|CAMP|Sleep in a tent|CAME|Past of come|GAME|You play it
B1|SHIP|SHOP|You buy things there|STOP|Do not go|STEP|One movement of your foot"""

def frame(t, row, bg, layers, th):
    level, words, clues = row
    c = bg.copy(); acc = th[2]
    for im,x,y,z,a,ph in layers:
        E.put(c, im, x, (y-t*55*z)%(E.H+400)-200, alpha=a, rz=ph+t*.2)
    r = min(2,max(0,int((t-V.START)//V.ROUND))); local = t-V.START-r*V.ROUND
    E.put(c, E.text_img("WORD LADDER!",108), E.W/2, 260, 1+.2*math.exp(-t*7))
    E.put(c, E.text_img("Change ONE letter each step",48,acc), E.W/2, 360)
    done = 0
    for n,word in enumerate(words):   # bottom rung is the start word
        age = t-(V.START+(n-1)*V.ROUND+V.THINK) if n else 99
        done = n if age >= 0 else done
        for i,ch in enumerate(word):
            hint = n == r+1 and local > 2.2 and ch == words[n-1][i]
            show = age >= i*.07
            face = E.GREEN if show and n else (255,255,255) if show or hint else acc if n == r+1 else (120,112,160)
            E.put(c, E.block(140,135,ch if show or hint else "?",face,size=92), E.W/2+(i-(len(word)-1)/2)*156,
                  1240-n*180, E.spring((t+.3-n*.1)*1.6), rx=math.sin(E.clamp(age*3)*math.pi)*.5 if n else 0)
    if t < V.END:
        E.put(c, E.text_img(clues[r],60), E.W/2, 520, alpha=E.clamp((local+.3)*4) if r else 1)
        if 0 <= local < V.THINK:
            E.put(c, E.text_img(str(math.ceil(V.THINK-local)),90,acc), 970, 1240-(r+1)*180)
    else:
        E.put(c, E.text_img("You reached the top!",72,acc), E.W/2, 520, E.spring((t-V.END)*1.4))
    E.put(c, E.block(280,72,"LEVEL "+level,acc,size=38), E.W/2, 1375)
    hop = abs(math.sin((t-V.END)*6))*50 if t >= V.END else 80*math.sin(E.clamp((local-V.THINK)*2)*math.pi)
    mood = "happy" if t >= V.END or local >= V.THINK else "worried" if local > 2.4 else "idle"
    E.put(c, V.hero(mood, (t%2.7) > 2.58, th[3]), 115, 1240-done*180-max(0,hop), .52)
    E.put(c, E.text_img("Follow for the next ladder!",52,acc), E.W/2, 1500, E.spring((t-V.END-1)*1.4))
    ImageDraw.Draw(c).rounded_rectangle((60,60,60+max(12,960*t/V.DUR),72),6,fill=acc)
    return c.convert("RGB")

def rows():
    for line in LADDERS.splitlines():
        p = line.split("|")
        yield p[0], [p[1],p[2],p[4],p[6]], [p[3],p[5],p[7]]

def generate(count=1):
    for _ in range(count):
        used = json.loads(E.HIST.read_text()) if E.HIST.exists() else []
        left = [x for x in rows() if "l-"+"-".join(x[1]) not in used]
        if not left: print("No unused ladders left."); return
        row = random.choice(left); seed = random.randrange(10**8); th = E.THEMES[seed%len(E.THEMES)]
        E.OUT.mkdir(exist_ok=True); name = f"{time.strftime('%Y%m%d-%H%M%S')}-ladder-{row[1][0].lower()}"
        wav, tmp = E.OUT/(name+".wav"), E.OUT/(name+".part.mp4"); V.soundtrack(wav,seed)
        bg, layers = E.background(th), E.depth_layers(th, random.Random(seed))
        ff = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920","-r","30","-i","-",
            "-i",str(wav),"-c:v","libx264","-preset","slow","-crf","17","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5",
            "-ar","48000","-c:a","aac","-shortest",str(tmp)], stdin=subprocess.PIPE)
        for i in range(int(V.DUR*30)):
            ff.stdin.write(frame(i/30,row,bg,layers,th).tobytes())
        ff.stdin.close()
        if ff.wait(): raise RuntimeError("ffmpeg failed")
        final = E.OUT/(name+".mp4"); tmp.rename(final); wav.unlink()
        final.with_suffix(".txt").write_text(f"Word Ladder: {row[1][0]} to {row[1][-1]} #Shorts\n\n#LearnEnglish #WordPuzzle\n")
        E.HIST.write_text(json.dumps(used+["l-"+"-".join(row[1])])); print(final, flush=True)
