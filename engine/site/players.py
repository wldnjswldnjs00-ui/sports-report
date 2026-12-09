"""해외파 한국 선수 경기 일정(/선수/<이름>/): '이강인 경기 일정' 같은 검색용.

소속팀 경기는 베트맨 발매 경기와 지난 회차 기록에서 자동으로 채운다(사람 손 없음).
소속팀은 확인된 선수만 넣는다. 확인 날짜(checked)와 근거는 HANDOFF.md 에 남기고,
이적 시장(1월·7~8월) 뒤에는 다시 확인한다. 소속팀이 데이터에서 안 보이면 페이지를 만들지 않는다.
"""
from __future__ import annotations

from datetime import date

CHECKED = "2026-12-09"

PLAYERS = [
    {"slug": "이강인", "name": "이강인", "club": "아틀레티코 마드리드", "league": "스페인 라리가", "pos": "미드필더", "en": "Lee Kang-in"},
    {"slug": "김민재", "name": "김민재", "club": "바이에른 뮌헨", "league": "독일 분데스리가", "pos": "수비수", "en": "Kim Min-jae"},
    {"slug": "손흥민", "name": "손흥민", "club": "LAFC", "league": "미국 메이저리그사커", "pos": "공격수", "en": "Son Heung-min"},
    {"slug": "황희찬", "name": "황희찬", "club": "샬케04", "league": "독일 분데스리가", "pos": "공격수", "en": "Hwang Hee-chan"},
    {"slug": "이재성", "name": "이재성", "club": "FSV마인츠05", "league": "독일 분데스리가", "pos": "미드필더", "en": "Lee Jae-sung"},
    {"slug": "설영우", "name": "설영우", "club": "아우크스부르크", "league": "독일 분데스리가", "pos": "수비수", "en": "Seol Young-woo"},
    {"slug": "황인범", "name": "황인범", "club": "포르투", "league": "포르투갈 프리메이라리가", "pos": "미드필더", "en": "Hwang In-beom"},
    {"slug": "오현규", "name": "오현규", "club": "베식타시", "league": "튀르키예 쉬페르리그", "pos": "공격수", "en": "Oh Hyeon-gyu"},
    {"slug": "조규성", "name": "조규성", "club": "미트윌란", "league": "덴마크 수페르리가", "pos": "공격수", "en": "Cho Gue-sung"},
]


def _k(s: str) -> str:
    return "".join(str(s or "").lower().split())


def find_team(tms: dict, club: str) -> dict | None:
    want = _k(club)
    for (sport, name), t in tms.items():
        if sport != "soccer":
            continue
        if _k(name) == want or any(_k(a) == want for a in t.get("aliases") or []):
            return t
    return None


def build(tms: dict, match_url) -> list[dict]:
    """선수별 페이지 데이터. 소속팀이 데이터에 없으면 뺀다."""
    out = []
    for p in PLAYERS:
        t = find_team(tms, p["club"])
        if not t:
            continue
        nxt = []
        for u in (t.get("upcoming") or [])[:3]:
            m = u["m"]
            nxt.append({"m": m, "date": u.get("date"), "kickoff": m["kickoff"], "home": u["home"], "opp": u["opp"], "league": m.get("league"), "url": match_url(m),
                        "pick": (m.get("analysis") or {}).get("pick"), "p": (m.get("analysis") or {}).get("pick_prob"),
                        "odds": m.get("odds") or {}, "market": m.get("market")})
        recent = t["games"][:8]
        w = sum(1 for g in recent if g["res"] == "W")
        d = sum(1 for g in recent if g["res"] == "D")
        l_ = sum(1 for g in recent if g["res"] == "L")
        out.append({**p, "team": t, "next": nxt, "recent": recent, "rec": (w, d, l_), "url": f"/선수/{p['slug']}/",
                    "checked": date.fromisoformat(CHECKED)})
    return out
