"""구글 검색 유입(클릭·노출·검색어)을 매일 기록한다. 결과: data/state/search_stats.json. 실패해도 그냥 넘어간다."""
from __future__ import annotations

import logging
from datetime import date, timedelta
from urllib.parse import quote

from . import config, gsc
from .util import http, write_json

log = logging.getLogger(__name__)
OUT = config.STATE / "search_stats.json"


def run() -> None:
    sa = gsc._sa()
    if not sa:
        log.info("GSC_SA_JSON 없음, 검색 통계 건너뜀")
        return
    out: dict = {"errors": []}
    try:
        h = {"Authorization": f"Bearer {gsc._token(sa)}"}
        props = gsc._properties(h)
        if not props:
            raise RuntimeError("볼 수 있는 속성 없음")
        url = f"https://www.googleapis.com/webmasters/v3/sites/{quote(props[0], safe='')}/searchAnalytics/query"
        end = date.fromisoformat(config.today_kst())
        rng = {"startDate": (end - timedelta(days=30)).isoformat(), "endDate": end.isoformat()}

        def q(dim, n=31):
            return http("POST", url, headers=h, json={**rng, "dimensions": dim, "rowLimit": n}, retries=2).json().get("rows", [])
        out["days"] = {r["keys"][0]: {"clicks": r["clicks"], "impr": r["impressions"], "pos": round(r["position"], 1)} for r in q(["date"])}
        out["queries"] = [[r["keys"][0], r["clicks"], r["impressions"], round(r["position"], 1)] for r in q(["query"], 40)]
        out["pages"] = [[r["keys"][0].replace(config.SITE_URL, ""), r["clicks"], r["impressions"]] for r in q(["page"], 30)]
        out["property"] = props[0]
    except Exception as e:  # noqa: BLE001
        out["errors"].append(f"{type(e).__name__}: {str(e)[:150]}")
    out["updated"] = config.now_kst().strftime("%Y-%m-%d %H:%M")
    write_json(OUT, out)
    log.info("검색 통계: %d일, 오류 %s", len(out.get("days", {})), out["errors"] or "없음")
