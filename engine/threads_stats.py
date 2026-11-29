"""쓰레드 글별 조회·반응과 계정 하루 조회수를 매일 기록한다(무엇이 잘 되는지 숫자로 보고 고치기 위해).
권한이 없거나 실패해도 아무 것도 망가뜨리지 않고 넘어간다. 결과: data/state/threads_stats.json"""
from __future__ import annotations

import logging
import os
import time
from datetime import datetime, timedelta, timezone

from .util import http, read_json, write_json
from . import config

log = logging.getLogger(__name__)
API = "https://graph.threads.net/v1.0"
OUT = config.DATA / "state" / "threads_stats.json"
KST = timezone(timedelta(hours=9))
M_POST = "views,likes,replies,reposts,quotes,shares"


def _get(path: str, token: str, **params) -> dict:
    return http("GET", f"{API}/{path}", params={**params, "access_token": token}, retries=2).json()


def run() -> None:
    from . import threads_token
    token = threads_token.current()
    if not token:
        log.info("쓰레드 토큰 없음, 통계 건너뜀")
        return
    uid = os.getenv("THREADS_USER_ID", "").strip() or "me"
    st = read_json(OUT, {}) or {}
    posts, days, errs = st.get("posts", {}), st.get("days", {}), []
    try:
        lst = _get(f"{uid}/threads", token, fields="id,timestamp,text,media_type,is_reply", limit=60).get("data", [])
    except Exception as e:  # noqa: BLE001
        lst, _ = [], errs.append(f"list {type(e).__name__} {getattr(getattr(e, 'response', None), 'text', '')[:150]}")
    for p in lst:
        if p.get("is_reply"):
            continue
        try:
            ins = {d["name"]: (d.get("values") or [{}])[0].get("value", d.get("total_value", {}).get("value"))
                   for d in _get(f"{p['id']}/insights", token, metric=M_POST).get("data", [])}
        except Exception as e:  # noqa: BLE001
            errs.append(f"post {type(e).__name__} {getattr(getattr(e, 'response', None), 'text', '')[:150]}")
            break
        ts = datetime.strptime(p["timestamp"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).astimezone(KST)
        posts[p["id"]] = {"at": ts.strftime("%Y-%m-%d %H:%M"), "type": p.get("media_type"),
                          "first": (p.get("text") or "").split("\n")[0][:40], **ins}
    try:
        since = int((datetime.now(KST) - timedelta(days=14)).timestamp())
        for d in _get(f"{uid}/threads_insights", token, metric="views", since=since, until=int(time.time())).get("data", []):
            for v in d.get("values") or []:
                days[v["end_time"][:10]] = {**days.get(v["end_time"][:10], {}), d["name"]: v.get("value")}
        for d in _get(f"{uid}/threads_insights", token, metric="followers_count").get("data", []):
            st["followers"] = (d.get("total_value") or {}).get("value")
    except Exception as e:  # noqa: BLE001
        errs.append(f"user {type(e).__name__} {getattr(getattr(e, 'response', None), 'text', '')[:150]}")
    keep = sorted(posts, key=lambda k: posts[k]["at"])[-200:]
    st.update(posts={k: posts[k] for k in keep}, days=dict(sorted(days.items())[-60:]),
              updated=datetime.now(KST).strftime("%Y-%m-%d %H:%M"), errors=errs)
    write_json(OUT, st)
    log.info("쓰레드 통계: 글 %d개, 일별 %d일, 오류 %s", len(keep), len(days), errs or "없음")
