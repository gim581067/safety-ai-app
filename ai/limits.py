"""AI 사용 횟수 보호 (② AI·배포, 새 앱 12/2: Streamlit 없이)

무료 AI 한도는 모든 사용자가 함께 쓴다: 하루 약 500번, 1분에 15번 (모델 gemini-3.5-flash-lite 기준).
진짜 한도에 닿기 전에 앱이 먼저 멈추고 쉬운 안내를 보여준다.

- 한 사람(같은 브라우저)당 하루 PER_PERSON번
- 앱 전체 1분에 PER_MINUTE번
- 앱 전체 하루 PER_DAY번
하루는 AI 한도가 다시 채워지는 시각(미국 태평양 시간 자정 = 한국 오후 5시, 4~10월은 오후 4시)에 바뀐다.

새 앱에서 바뀐 점:
- 한 사람은 브라우저가 처음 열릴 때 만든 번호(요청 머리글 X-Client-Id)로 구분한다. 새로고침해도 같다.
- 횟수는 server/store.py(Upstash Redis)에 센다. 서버가 여러 개로 나뉘거나 다시 시작돼도 이어서 센다.
  저장소를 연결하지 않은 개발 환경에서는 서버 메모리에 센다.
"""

import contextvars
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from server import store

PER_PERSON = 10  # 한 사람 하루 (체험 한 번에 보통 2~4번)
PER_MINUTE = 12  # 앱 전체 1분 (진짜 한도 15번보다 조금 적게)
PER_DAY = 450    # 앱 전체 하루 (진짜 한도 500번보다 조금 적게, 발표·테스트 여유)

QUOTA_TZ = ZoneInfo("America/Los_Angeles")  # AI 한도가 바뀌는 기준 시간대
DAY_SECONDS = 60 * 60 * 26  # 하루 기록은 26시간 뒤 저절로 지운다

# 지금 요청을 보낸 사람 번호 (API가 요청마다 넣는다)
current_person: contextvars.ContextVar[str] = contextvars.ContextVar("current_person", default="anonymous")


class LimitReached(Exception):
    """횟수 제한에 걸림. 화면에 그대로 보여줘도 되는 안내 문구를 담는다."""


def quota_day() -> str:
    """AI 한도 기준 '오늘' (한국 시간 오후 5시/4시에 바뀜)"""
    return datetime.now(QUOTA_TZ).date().isoformat()


def _keys() -> tuple[str, str, str]:
    day = quota_day()
    minute = int(time.time() // 60)
    return f"lim:day:{day}", f"lim:p:{day}:{current_person.get()}", f"lim:m:{minute}"


def _read() -> tuple[int, int, int]:
    total_key, me_key, minute_key = _keys()
    total, me, minute = store.run(["GET", total_key], ["GET", me_key], ["GET", minute_key])
    return int(total or 0), int(me or 0), int(minute or 0)


def check_and_count() -> dict:
    """AI를 부르기 직전에 부른다. 제한에 걸리면 LimitReached, 아니면 1번 세고 현재 횟수를 돌려준다."""
    total, me, minute = _read()
    if total >= PER_DAY:
        raise LimitReached(
            "오늘 앱 전체의 AI 사용량을 다 썼어요. 한국 시간 오후 5시(4~10월은 오후 4시) 이후에 다시 채워져요. "
            "그동안은 '예시로 체험하기'로 결과 화면을 볼 수 있어요."
        )
    if me >= PER_PERSON:
        raise LimitReached(
            f"한 사람이 하루에 AI를 쓸 수 있는 횟수({PER_PERSON}번)를 다 썼어요. "
            "여러 사람이 함께 쓰는 무료 AI라 나눠 쓰고 있어요. 오후 5시 이후에 다시 해 주시거나, "
            "'예시로 체험하기'로 결과 화면을 볼 수 있어요."
        )
    if minute >= PER_MINUTE:
        raise LimitReached("지금 사용하는 사람이 많아요. 1분쯤 뒤에 다시 눌러 주세요.")
    total_key, me_key, minute_key = _keys()
    total, _, me, _, minute, _ = store.run(
        ["INCR", total_key], ["EXPIRE", total_key, DAY_SECONDS],
        ["INCR", me_key], ["EXPIRE", me_key, DAY_SECONDS],
        ["INCR", minute_key], ["EXPIRE", minute_key, 120],
    )
    return {"me": int(me), "total": int(total), "minute": int(minute)}


def remaining_for_me() -> int:
    """이 사람이 오늘 더 쓸 수 있는 횟수 (화면 안내용)"""
    try:
        total, me, _ = _read()
    except store.StoreError:
        return PER_PERSON
    return max(0, min(PER_PERSON - me, PER_DAY - total))
