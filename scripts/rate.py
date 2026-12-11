#!/usr/bin/env python3
"""Fetch today's JPY -> VND (and USD -> VND) rate and write rate.json."""
import json, sys, urllib.request

SRC = [
    "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/jpy.json",
    "https://latest.currency-api.pages.dev/v1/currencies/jpy.json",
]

def main(out):
    last = None
    for u in SRC:
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "japantour2026-rate"}), timeout=30) as r:
                d = json.load(r)
            vnd, usd = float(d["jpy"]["vnd"]), float(d["jpy"]["usd"])
            if not 50 < vnd < 400:
                raise ValueError("odd rate %s" % vnd)
            res = {"date": d["date"], "jpy_vnd": round(vnd, 2), "usd_vnd": round(vnd / usd), "source": "fawazahmed0/currency-api"}
            break
        except Exception as e:  # try next source
            last = e
    else:
        sys.exit("rate fetch failed: %s" % last)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(res)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "rate.json")
