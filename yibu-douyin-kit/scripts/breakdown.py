#!/usr/bin/env python3
"""丢一个抖音链接/分享口令/作品ID，拉齐拆解原料：元数据+互动+全文稿+高赞评论。

    python3 breakdown.py '<链接或分享文案或ID>' [--comments 60]
输出 JSON 到 stdout，给 agent 写拆解用。只读。
"""
import json, re, sys, subprocess, urllib.request
from collect import call


def resolve(s):
    s = s.strip()
    if re.fullmatch(r"\d{15,20}", s):
        return s
    m = re.search(r"https?://[^\s，。]+", s)
    url = m.group(0) if m else s
    for pat in (r"/(?:video|note|share/video|share/note)/(\d{15,20})", r"modal_id=(\d{15,20})", r"item_ids?=(\d{15,20})"):
        if (mm := re.search(pat, url)):
            return mm.group(1)
    # v.douyin.com 短链：只取跳转地址，不下载页面
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    opener = urllib.request.build_opener(NoRedirect)
    try:
        opener.open(req, timeout=15)
    except urllib.error.HTTPError as e:
        loc = e.headers.get("Location", "")
        for pat in (r"/(?:video|note)/(\d{15,20})", r"modal_id=(\d{15,20})"):
            if (mm := re.search(pat, loc)):
                return mm.group(1)
    raise SystemExit(f"认不出作品ID：{s[:80]}")


def read_error(command, exc):
    """Keep collection failures distinct from a claim that the video is gone."""
    message = str(exc)
    unsupported = re.search(
        r"(?:unknown|unsupported|unrecognized|invalid)\s+(?:(?:sub)?command|flag)"
        r"|(?:command|subcommand).{0,80}(?:not supported|not found|removed)"
        r"|(?:UNKNOWN_COMMAND|UNSUPPORTED_COMMAND|COMMAND_NOT_FOUND)"
        r"|未知命令|不支持.{0,20}命令|命令.{0,20}不支持",
        message, re.IGNORECASE)
    reason = "当前 CLI 不支持此命令或参数" if unsupported else "读取失败，未据此判断作品不存在"
    return f"{command}：{reason}；{message}"


def main():
    vid = resolve(sys.argv[1])
    n = int(sys.argv[sys.argv.index("--comments") + 1]) if "--comments" in sys.argv else 60
    info, metadata_error = {}, None
    try:
        g = call("video", "get", "--video-id", vid)
        info = (g.get("VideoInfo") or {}).get(vid, {}).get("ItemInfo", {}) or {}
        if not info:
            metadata_error = ("video get：未返回该作品的详情，访问状态未确定；"
                              f"NotExistVideos={g.get('NotExistVideos')}")
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        metadata_error = read_error("video get", exc)
    b, st = info.get("BaseInfo", {}), info.get("StatisticsInfo", {})
    text, text_error = "", None
    try:
        text = call("video", "text", "--video-id", vid).get("high_quality_text", "")
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        # Each source is independent: missing legacy commands must not block text.
        text_error = read_error("video text", exc)
    comments, token, comments_error = [], "0", None
    while len(comments) < n:
        try:
            r = subprocess.run(["douyin-open-cli", "comment", "list", "--video-id", vid, "--page-size", "50",
                                "--page-token", token], capture_output=True, text=True, timeout=120)
            try:
                response = json.loads(r.stdout)
            except ValueError:
                raise RuntimeError(f"输出不是JSON：{r.stdout[:200]} {r.stderr[-200:]}")
            if not isinstance(response, dict):
                raise RuntimeError("返回的JSON不是对象")
            if r.returncode != 0 or response.get("ok") is False:
                error = response.get("error") or {}
                raise RuntimeError(f"{error} {r.stderr[-200:]}")
            d = response.get("data") or {}
            if not isinstance(d, dict):
                raise RuntimeError("返回的data不是对象")
            body = (d.get("result") or {})
            body = body.get("data", body) if isinstance(body, dict) else {}
            if not isinstance(body, dict):
                raise RuntimeError("返回的评论数据不是对象")
            for payload in (d, body):
                for code in ("err_no", "error_code"):
                    if payload.get(code) not in (None, 0, "0"):
                        raise RuntimeError(f"{code}={payload[code]}；"
                                           f"{payload.get('err_msg') or payload.get('message') or ''}")
            if not body.get("comments"):
                # 有的版本业务体在 http_responses 里
                for h in d.get("http_responses") or []:
                    bb = h.get("body") or {}
                    if isinstance(bb, dict) and bb.get("data", {}).get("comments"):
                        body = bb["data"]
        except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
            comments_error = read_error("comment list", exc)
            break
        cs = body.get("comments") or []
        comments += [{"text": c.get("text"), "digg": c.get("digg_count"), "replies": c.get("reply_comment_total"),
                      "time": c.get("create_time")} for c in cs]
        if not body.get("has_more") or not cs:
            break
        token = str(body.get("cursor"))
    comments.sort(key=lambda c: -(c["digg"] or 0))
    print(json.dumps({
        "id": vid, "title": b.get("ItemTitle"), "desc": b.get("Desc"), "create_time": b.get("CreateTime"),
        "stats": {"digg": st.get("DiggCountI64"), "comment": st.get("CommentCountI64"),
                  "share": st.get("ShareCountI64"), "collect": st.get("CollectCount")},
        "url": (info.get("ShareInfo") or {}).get("Url"),
        "transcript": text, "transcript_error": text_error, "comments_sampled": len(comments), "top_comments": comments[:30],
        "metadata_error": metadata_error, "comments_error": comments_error,
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
