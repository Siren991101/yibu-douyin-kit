#!/usr/bin/env python3
"""对标账号：只用 CLI 拿一个账号的资料和高赞作品样本。

    python3 account.py 昵称 [--pages 4] > ACCOUNT.json

CLI 没有「列别人作品」的命令，所以：
1. search users 拿粉丝数、简介；
2. 用昵称 search video 按点赞翻页，只留作者昵称一致的；
3. 每条再 video get 取作者 OpenUserId，只保留占多数的那个 ID（排除同名账号）。
得到的是「他被搜得到的高赞作品」样本，不是全部作品；样本数写在 sample_note 里。
"""
import json, subprocess, sys, statistics as st, collections, time


def run(*a):
    r = subprocess.run(["douyin-open-cli", *a], capture_output=True, text=True, timeout=120)
    d = json.loads(r.stdout or "{}")
    if not d.get("ok"):
        raise SystemExit(f"命令失败：{' '.join(a[:3])} {(d.get('error') or {}).get('message', '')[:120]}")
    return d["data"].get("data", d["data"])


def main():
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    name = a[0]
    pages = int(a[a.index("--pages") + 1]) if "--pages" in a else 4
    users = run("search", "users", "--keyword", name, "--count", "5").get("result", [])
    same = [u for u in users if u.get("nickname") == name]
    pick = lambda u: {k: u.get(k) for k in ("nickname", "follower_count", "following_count", "signature", "uid")}
    got, sid, cur = {}, None, 0
    for _ in range(pages):
        args = ["search", "video", "--keyword", name, "--count", "10", "--sort-type", "1"]
        if sid:
            args += ["--search-id", sid, "--cursor", str(cur)]
        d = run(*args)
        sid, cur = d.get("search_id"), d.get("cursor")
        for v in d.get("video_list", []):
            if v.get("nickname") == name:
                got[v["item_id"]] = v
        if not d.get("has_more"):
            break
        time.sleep(0.6)
    owner = {}
    for vid in got:
        info = run("video", "get", "--video-id", vid)
        s = json.dumps(info)
        i = s.find('"OpenUserId": "')
        owner[vid] = s[i + 15:s.find('"', i + 15)] if i >= 0 else ""
        time.sleep(0.3)
    main_id = collections.Counter(o for o in owner.values() if o).most_common(1)
    main_id = main_id[0][0] if main_id else ""
    works = []
    for vid, v in got.items():
        if main_id and owner.get(vid) != main_id:
            continue
        works.append({"id": vid, "title": (v.get("title") or "").split("\n")[0][:80], "digg": v["statistics"]["digg_count"],
                      "duration_s": round((v.get("duration") or 0) / 1000), "create_time": v.get("create_time"),
                      "has_text": bool(v.get("high_quality_text")), "text_head": (v.get("high_quality_text") or "")[:600]})
    works.sort(key=lambda x: -x["digg"])
    dropped = len(got) - len(works)
    out = {"profile": pick(same[0]) if len(same) == 1 else None,
           "profile_candidates": [pick(u) for u in same] if len(same) > 1 else [],
           "warning": (f"有{len(same)}个账号叫「{name}」，搜用户的 uid 和作品的 OpenUserId 对不上，资料要用户用主页确认是哪一个"
                       if len(same) > 1 else ("没搜到同名用户" if not same else "")),
           "works": works,
           "digg_median": st.median([w["digg"] for w in works]) if works else 0,
           "sample_note": f"按昵称搜索按点赞翻{pages}页，得到{len(works)}条本人作品"
                          + (f"，排除了{dropped}条同名账号的作品" if dropped else "")
                          + "；这是高赞样本，不是全部作品，也没有收藏/分享数（要的话对单条跑 breakdown.py）"}
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
