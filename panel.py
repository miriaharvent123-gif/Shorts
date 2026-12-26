import subprocess, sys
from pathlib import Path
from flask import Flask, send_from_directory, redirect, request, render_template_string
ROOT = Path(__file__).parent; OUT = ROOT/"videos"; OUT.mkdir(exist_ok=True)
app = Flask(__name__); job = None
PAGE = """<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Shorts stüdyosu</title>{% if busy %}<meta http-equiv="refresh" content="10">{% endif %}
<style>body{margin:0;padding:24px;background:#191043;color:#fff;font:16px Inter,system-ui,sans-serif}
h1{font-size:2rem}form{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:28px}
input,select,button,a.d{font:inherit;padding:10px 16px;border-radius:10px;border:0}
button,a.d{background:#ffd130;color:#1e1638;font-weight:700;text-decoration:none;cursor:pointer}button:disabled{opacity:.5}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:24px}
video{width:100%;aspect-ratio:9/16;border-radius:16px;background:#000}p{overflow-wrap:anywhere}</style>
<h1>Shorts stüdyosu</h1><form method="post" action="/make">
<input type="number" name="n" value="1" min="1" max="50" aria-label="Adet">
<select name="type" aria-label="Tür"><option value="">Karışık</option><option value="vault">Kasayı aç (3 kelime)</option><option value="scramble">Harf sıralama</option>
<option value="missing">Eksik harf</option><option value="choice">Doğru seçenek</option><option value="odd">Farklı olanı bul</option></select>
<button {% if busy %}disabled{% endif %}>{{ 'Üretiliyor…' if busy else 'Video üret' }}</button></form>
{% if failed %}<p>Son üretim başarısız oldu. Ayrıntı için render.log dosyasına bakın.</p>{% endif %}
<main>{% for v in videos %}<div><video controls preload="metadata" src="/v/{{v}}"></video><p>{{v}}</p>
<a class="d" href="/v/{{v}}?dl=1">İndir</a></div>{% else %}<p>Henüz video yok. “Video üret” düğmesine basın.</p>{% endfor %}</main>"""

@app.get("/")
def home():
    vids = sorted((p.name for p in OUT.glob("*.mp4") if ".part." not in p.name), reverse=True)
    busy = job is not None and job.poll() is None
    return render_template_string(PAGE, videos=vids, busy=busy, failed=job is not None and job.poll() not in (None,0))

@app.post("/make")
def make():
    global job
    if job is None or job.poll() is not None:
        cmd = [sys.executable, str(ROOT/"engine.py"), "-n", str(min(50,max(1,int(request.form["n"]))))]
        if request.form["type"]: cmd += ["--type", request.form["type"]]
        job = subprocess.Popen(cmd, cwd=ROOT, stdout=open(ROOT/"render.log","w"), stderr=subprocess.STDOUT)
    return redirect("/")

@app.get("/v/<name>")
def video(name):
    return send_from_directory(OUT, name, as_attachment="dl" in request.args)

if __name__ == "__main__": app.run(port=5000)
