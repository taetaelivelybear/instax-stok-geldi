import json, os, re, sys, urllib.request

URL = os.environ["PRODUCT_URL"].strip()
TOPIC = os.environ["NTFY_TOPIC"].strip()
OPTION = os.environ.get("OPTION", "").strip().lower()   # ör. "M"; boşsa herhangi biri
TEST = os.environ.get("TEST") == "workflow_dispatch"    # elle çalıştırma

def walk(x):
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from walk(v)

def notify(text):
    req = urllib.request.Request(
        "https://ntfy.sh/" + TOPIC, data=text.encode(),
        headers={"Click": URL, "Priority": "urgent", "Title": "Weverse stok"})
    urllib.request.urlopen(req, timeout=30)

req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=30).read().decode()
m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
if not m:
    sys.exit("Sayfa verisi bulunamadı (site değişmiş veya engellemiş olabilir)")

sale_id = re.search(r"/sales/(\d+)", URL).group(1)
sale = next((d for d in walk(json.loads(m.group(1)))
             if str(d.get("saleId")) == sale_id and "status" in d), None)
if sale is None:
    sys.exit("Ürün durumu okunamadı")

in_stock = sale["status"] == "SALE"
if OPTION:
    opts = [d for d in walk(sale)
            if str(d.get("saleOptionName", "")).strip().lower() == OPTION]
    if not opts:
        sys.exit("Seçenek bulunamadı: " + OPTION)
    in_stock = in_stock and any(d.get("isSoldOut") is False for d in opts)

print("durum:", sale["status"], "| stokta:", in_stock)
if in_stock:
    notify("STOKTA! Dokun ve al.")
elif TEST:
    notify("Test başarılı. Şu an stok yok (%s)." % sale["status"])
