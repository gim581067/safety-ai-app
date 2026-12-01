"""함께 쓰는 저장소 (새 앱, 12/2)

Vercel 같은 서버리스 환경은 서버 메모리와 파일이 요청마다 사라질 수 있다.
그래서 여러 사람이 함께 보는 기록(현장 기록, 근로자 제보, TBM 참석, AI 사용 횟수)은
무료 Upstash Redis(Vercel Marketplace에서 연결)에 둔다.

- 환경변수 KV_REST_API_URL / KV_REST_API_TOKEN (또는 UPSTASH_REDIS_REST_URL / UPSTASH_REDIS_REST_TOKEN)이
  있으면 Redis를 쓰고, 없으면 이 프로세스 메모리에 둔다(내 컴퓨터에서 개발할 때).
- 메모리 모드는 서버가 다시 시작되면 사라진다. 화면에서 "공유 저장소 연결 안 됨"으로 알린다.
"""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.request


def _env(*names: str) -> str:
    for name in names:
        value = os.getenv(name, "").strip()
        if value:
            return value
    return ""


REDIS_URL = _env("KV_REST_API_URL", "UPSTASH_REDIS_REST_URL").rstrip("/")
REDIS_TOKEN = _env("KV_REST_API_TOKEN", "UPSTASH_REDIS_REST_TOKEN")


def shared() -> bool:
    """여러 서버·여러 사람이 같은 기록을 보는지 (Redis 연결됨)"""
    return bool(REDIS_URL and REDIS_TOKEN)


class StoreError(Exception):
    """저장소에 연결하지 못함. 화면에는 쉬운 안내를 보여준다."""


# ---------------- 메모리 모드 ----------------

_lock = threading.Lock()
_mem: dict[str, tuple[object, float | None]] = {}


def _mem_get(key: str):
    item = _mem.get(key)
    if not item:
        return None
    value, until = item
    if until and until < time.time():
        _mem.pop(key, None)
        return None
    return value


def _mem_cmd(cmd: list):
    op = cmd[0].upper()
    key = cmd[1] if len(cmd) > 1 else ""
    with _lock:
        if op == "GET":
            return _mem_get(key)
        if op == "SET":
            ttl = None
            if len(cmd) >= 5 and str(cmd[3]).upper() == "EX":
                ttl = time.time() + int(cmd[4])
            _mem[key] = (cmd[2], ttl)
            return "OK"
        if op == "DEL":
            return 1 if _mem.pop(key, None) else 0
        if op == "INCR":
            value = int(_mem_get(key) or 0) + 1
            _, until = _mem.get(key, (None, None))
            _mem[key] = (str(value), until)
            return value
        if op == "EXPIRE":
            if key in _mem:
                _mem[key] = (_mem[key][0], time.time() + int(cmd[2]))
                return 1
            return 0
        if op == "RPUSH":
            items = list(_mem_get(key) or [])
            items.extend(cmd[2:])
            _mem[key] = (items, None)
            return len(items)
        if op == "LRANGE":
            items = list(_mem_get(key) or [])
            start, end = int(cmd[2]), int(cmd[3])
            return items[start:] if end == -1 else items[start:end + 1]
        if op == "LSET":
            items = list(_mem_get(key) or [])
            items[int(cmd[2])] = cmd[3]
            _mem[key] = (items, None)
            return "OK"
    raise StoreError(f"모르는 명령 {op}")


# ---------------- Redis(REST) 모드 ----------------

def _redis_pipeline(commands: list[list]) -> list:
    body = json.dumps([[str(c) for c in cmd] for cmd in commands]).encode("utf-8")
    request = urllib.request.Request(
        f"{REDIS_URL}/pipeline",
        data=body,
        headers={"Authorization": f"Bearer {REDIS_TOKEN}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception as e:  # 연결 실패, 시간 초과
        raise StoreError("기록 저장소에 연결하지 못했어요. 잠시 뒤 다시 해 주세요.") from e
    results = []
    for item in data:
        if isinstance(item, dict) and item.get("error"):
            raise StoreError("기록 저장소가 요청을 거절했어요.")
        results.append(item.get("result") if isinstance(item, dict) else item)
    return results


def run(*commands: list) -> list:
    """명령 여러 개를 차례로 실행하고 결과 목록을 돌려준다."""
    if shared():
        return _redis_pipeline(list(commands))
    return [_mem_cmd(list(cmd)) for cmd in commands]


# ---------------- 편한 함수 ----------------

def get_json(key: str, default=None):
    value = run(["GET", key])[0]
    if value is None:
        return default
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


def set_json(key: str, value, ttl_seconds: int | None = None) -> None:
    text = json.dumps(value, ensure_ascii=False)
    if ttl_seconds:
        run(["SET", key, text, "EX", ttl_seconds])
    else:
        run(["SET", key, text])


def push_json(key: str, value) -> int:
    return int(run(["RPUSH", key, json.dumps(value, ensure_ascii=False)])[0] or 0)


def list_json(key: str) -> list:
    items = run(["LRANGE", key, 0, -1])[0] or []
    out = []
    for item in items:
        try:
            out.append(json.loads(item))
        except (TypeError, ValueError):
            continue
    return out


def set_list_item(key: str, index: int, value) -> None:
    run(["LSET", key, index, json.dumps(value, ensure_ascii=False)])
