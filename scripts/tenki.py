#!/usr/bin/env python3
"""Fetch tenki.jp 2-week forecasts for the trip areas and write weather.json."""
import json, re, sys, datetime, urllib.request, html as H

AREAS = [
    ("osaka", "Osaka", "大阪市", "6/30/6200/27100"),
    ("kyoto", "Kyoto", "京都市", "6/29/6110/26100"),
    ("kawaguchiko", "Kawaguchiko", "富士河口湖町", "3/22/4920/19430"),
    ("tokyo", "Tokyo", "東京 千代田区", "3/16/4410/13101"),
]
# Extra areas for the weather charts only; a failure here does not stop the run.
EXTRA = [
    ("nara", "Nara", "奈良市", "6/32/6410/29201"),
    ("kamakura", "Kamakura", "鎌倉市", "3/17/4610/14204"),
    ("narita", "Narita", "成田市", "3/15/4510/12211"),
]
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
JST = datetime.timezone(datetime.timedelta(hours=9))

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ja"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def parse(src, now):
    days = []
    for blk in src.split('<dd class="forecast10days-actab">')[1:]:
        m = re.search(r'class="days">(\d+)月(\d+)日\(<span[^>]*>(.)</span>\)', blk)
        if not m:
            continue
        mo, d, wd = int(m.group(1)), int(m.group(2)), m.group(3)
        y = now.year + (1 if mo < now.month - 6 else 0) - (1 if mo > now.month + 6 else 0)
        tel = re.search(r'class="forecast-telop">([^<]*)<', blk)
        hi = re.search(r'class="high-temp">(-?\d+)', blk)
        lo = re.search(r'class="low-temp">(-?\d+)', blk)
        pp = re.search(r'class="prob-precip">(\d+)%', blk)
        mm = re.search(r'class="precip">(\d+)mm', blk)
        sn = re.search(r'class="snow_fall-item">(.*?)</dd>', blk, re.S)
        snv = [int(x) for x in re.findall(r'<span>(\d+)cm</span>', sn.group(1))] if sn else []
        wi = re.search(r'class="wind-item">(.*?)</dd>', blk, re.S)
        wl = re.findall(r'alt="([^"]+)"[^>]*><br><span>(\d+)m/s</span>', wi.group(1)) if wi else []
        hu = re.search(r'class="humidity-item">(.*?)</dd>', blk, re.S)
        hl = [int(x) for x in re.findall(r'(\d+)%', hu.group(1))] if hu else []
        wmax = max(wl, key=lambda x: int(x[1])) if wl else None
        days.append({
            "d": "%04d-%02d-%02d" % (y, mo, d), "w": wd,
            "t": H.unescape(tel.group(1)).strip() if tel else "",
            "hi": int(hi.group(1)) if hi else None,
            "lo": int(lo.group(1)) if lo else None,
            "pp": int(pp.group(1)) if pp else None,
            "mm": int(mm.group(1)) if mm else None,
            "sn": sum(snv) if snv else None,
            "ws": int(wmax[1]) if wmax else None,
            "wd": wmax[0] if wmax else None,
            "hu": round(sum(hl) / len(hl)) if hl else None,
        })
    iss = re.search(r'(\d+)日(\d+:\d+)発表', src)
    return days, (iss.group(1) + "日 " + iss.group(2)) if iss else ""

def main(out, local=None):
    now = datetime.datetime.now(JST)
    res = {"source": "tenki.jp (日本気象協会)", "fetched": now.strftime("%Y-%m-%dT%H:%M+09:00"), "areas": []}
    for extra, lst in ((False, AREAS), (True, EXTRA)):
        for k, name, jp, code in lst:
            url = "https://tenki.jp/forecast/%s/10days.html" % code
            try:
                if local and k not in local:
                    continue
                src = open(local[k], encoding="utf-8").read() if local else get(url)
                days, iss = parse(src, now)
                if len(days) < 5:
                    raise ValueError("%d days" % len(days))
            except Exception as e:
                if extra:
                    print("skip", k, e); continue
                sys.exit("parse failed for %s: %s" % (k, e))
            t = re.search(r"<title>([^<]*?)の", src)
            res["areas"].append({"k": k, "name": name, "jp": jp, "url": url, "page": t.group(1) if t else "", "issued": iss, "days": days})
    try:
        old = json.load(open(out, encoding="utf-8"))
        if old.get("areas") == res["areas"]:
            print("unchanged"); return
    except (OSError, ValueError):
        pass
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
        f.write("\n")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "weather.json")
