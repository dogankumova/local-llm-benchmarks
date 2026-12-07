"""Image read timing for an OpenAI-style server.  Usage: py vision_bench.py URL [WxH ...]
Builds a test picture (invoice lines + 3 coloured shapes) per size, asks what is in it at temperature 0,
prints wall time, tokens and whether the answer has the invoice total and the three shapes."""
import base64, io, json, sys, time, urllib.request
from PIL import Image, ImageDraw, ImageFont
from bench_http import headers, MODEL

URL = sys.argv[1]
SIZES = [tuple(int(v) for v in s.split("x")) for s in sys.argv[2:]] or [(640, 400), (1280, 800)]


def picture(w, h):
    im = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype("arial.ttf", max(14, h // 20))
    except OSError:
        f = ImageFont.load_default()
    s = h / 400
    d.text((20 * s, 20 * s), "INVOICE #4471", fill="black", font=f)
    d.text((20 * s, 60 * s), "Widgets x3   $27.00", fill="black", font=f)
    d.text((20 * s, 95 * s), "Gadget  x1   $15.50", fill="black", font=f)
    d.text((20 * s, 130 * s), "TOTAL        $42.50", fill="black", font=f)
    d.ellipse((380 * s, 40 * s, 470 * s, 130 * s), fill="red")
    d.rectangle((490 * s, 40 * s, 600 * s, 130 * s), fill="blue")
    d.polygon([(430 * s, 330 * s), (520 * s, 180 * s), (610 * s, 330 * s)], fill="green")
    b = io.BytesIO(); im.save(b, "PNG")
    return base64.b64encode(b.getvalue()).decode()


for w, h in SIZES:
    msg = [{"role": "user", "content": [
        {"type": "text", "text": "What is the invoice total, and what three coloured shapes are in this picture? Answer in one short sentence."},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + picture(w, h)}}]}]
    body = json.dumps({"model": MODEL, "messages": msg, "temperature": 0, "max_tokens": 400}).encode()
    t = time.time()
    r = json.loads(urllib.request.urlopen(urllib.request.Request(URL, body, headers()), timeout=1800).read())
    dt = time.time() - t
    a = (r["choices"][0]["message"].get("content") or "").strip().replace("\n", " ")
    u = r.get("usage", {})
    low = a.lower()
    ok = "42.5" in a and all(k in low for k in ("red", "blue", "green")) and "circle" in low and ("square" in low or "rectangle" in low) and "triangle" in low
    print("%dx%d (%.2f MP): %.1f s, prompt %s, completion %s, %s | %s" % (
        w, h, w * h / 1e6, dt, u.get("prompt_tokens"), u.get("completion_tokens"), "CORRECT" if ok else "CHECK", a[:200]))
