#!/usr/bin/env python3
"""按关键词拉近期高赞视频（带全文稿），给 agent 总结热点用。只读。

    python3 hot.py 关键词1 关键词2 ... [--days 7] [--pages 2]
days 只能是 1/7/180（服务端窗口）。输出 JSON 到 stdout。
"""
import json, sys
from collect import call


def main():
    args = sys.argv[1:]
    days = int(args[args.index("--days") + 1]) if "--days" in args else 7
    pages = int(args[args.index("--pages") + 1]) if "--pages" in args else 2
    kws = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or not args[i - 1].startswith("--"))]
    out, seen = [], set()
    for kw in kws:
        cursor, sid = 0, ""
        for _ in range(pages):
            a = ["search", "video", "--keyword", kw, "--count", "10", "--sort-type", "1", "--publish-time", str(days)]
            if cursor:
                a += ["--cursor", str(cursor), "--search-id", sid]
            d = None
            for attempt in range(2):  # 搜索是只读，超时重试一次是安全的
                try:
                    d = call(*a)
                    break
                except RuntimeError as e:
                    err = str(e)
            if d is None:
                print(f"[跳过] {kw}：{err[:120]}", file=sys.stderr)
                break
            for v in d.get("video_list") or []:
                if v["item_id"] in seen:
                    continue
                seen.add(v["item_id"])
                out.append({"kw": kw, "id": v["item_id"], "title": v.get("title"), "author": v.get("nickname"),
                            "digg": (v.get("statistics") or {}).get("digg_count"),
                            "duration_s": round((v.get("duration") or 0) / 1000), "create_time": v.get("create_time"),
                            "link": v.get("link"), "transcript": (v.get("high_quality_text") or "")[:1500]})
            cursor, sid = d.get("cursor"), d.get("search_id") or sid
            if not d.get("has_more"):
                break
    out.sort(key=lambda x: -(x["digg"] or 0))
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
