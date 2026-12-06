#!/usr/bin/env python3
"""今日抖音：按你的兴趣搜最近一天的高赞视频，拿全文稿，给 agent 写成3分钟速览。

    python3 digest.py [STATS.json] [--kw 词1 词2 ...] [--per 4] [--days 1]

兴趣词默认取 mirror_stats 的「观看话题」前6个；也可以 --kw 手动给。
输出 JSON：每条视频的标题、作者、赞、时长、文稿前1200字，以及「这些视频原本要刷多少分钟」。
"""
import json, subprocess, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
GENERIC = {"ai", "抖音精选app征稿中", "玩个很新的东西", "科技改变生活", "dou上热门", "热门"}


def main():
    a = sys.argv[1:]
    per = int(a[a.index("--per") + 1]) if "--per" in a else 4
    days = a[a.index("--days") + 1] if "--days" in a else "1"
    if "--kw" in a:
        i = a.index("--kw") + 1
        kws = []
        while i < len(a) and not a[i].startswith("--"):
            kws.append(a[i]); i += 1
    else:
        s = json.load(open(a[0]))
        kws = [t for t, _ in s["tags_watched"] if t not in GENERIC][:6]
    p = subprocess.run([sys.executable, os.path.join(HERE, "hot.py"), *kws, "--days", days, "--pages", "1"],
                       capture_output=True, text=True, timeout=900)
    items = json.loads(p.stdout or "[]")
    picked, seen_kw = [], {}
    for x in items:  # 每个兴趣词最多 per 条，保证覆盖面
        if seen_kw.get(x["kw"], 0) < per:
            picked.append(x); seen_kw[x["kw"]] = seen_kw.get(x["kw"], 0) + 1
    minutes = round(sum(x["duration_s"] for x in picked) / 60, 1)
    print(json.dumps({"keywords": kws, "videos": len(picked), "raw_minutes": minutes,
                      "skipped": p.stderr.strip().splitlines()[-3:] if p.stderr.strip() else [],
                      "items": [{**x, "transcript": x["transcript"][:1200]} for x in picked]},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
