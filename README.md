# Shorts stüdyosu
1. Python 3.10+, ffmpeg ve Inter fontunu (rsms.me/inter) kurun. Font bulma için fontconfig (`fc-match`) gerekir.
   Mac: `brew install ffmpeg fontconfig && brew install --cask font-inter`. Windows'ta en kolay yol WSL (Ubuntu):
   `sudo apt install ffmpeg fontconfig fonts-inter python3-pip`
2. `pip install -r requirements.txt`
3. `python panel.py` → tarayıcıda http://localhost:5000
Panelsiz toplu üretim: `python engine.py -n 10`
Her gün 09:00'da 3 video (Linux/Mac, `crontab -e`): `0 9 * * * cd /klasor/shorts && python3 engine.py -n 3`
Yeni bulmaca: `bank.py` içine satır ekleyin.
