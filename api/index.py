"""새 앱의 서버 (Vercel Python 함수, 12/2)

화면(web/)은 브라우저에서 돌고, 계산·AI·엑셀은 여기서 한다.
판정·법령·체크리스트·엑셀 로직은 원래 Streamlit 앱의 ai/, report/, 설정/ 코드를 그대로 쓴다.

내 컴퓨터에서:  .venv/Scripts/python -m uvicorn api.index:app --reload --port 8000
"""

from __future__ import annotations

import base64
import copy
import hashlib
import json
import secrets
import sys
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, Header, HTTPException, Request  # noqa: E402
from fastapi.responses import JSONResponse, Response  # noqa: E402

from ai import field_check as FC  # noqa: E402
from ai import interview as IV  # noqa: E402
from ai import judgment as J  # noqa: E402
from ai import law_api  # noqa: E402
from ai import tasks as TK  # noqa: E402
from ai import zones as ZN  # noqa: E402
from ai.checklist import generate_checklist, list_industries  # noqa: E402
from ai.common import FriendlyError, call_ai_json, handle_ai_error, has_api_key, logger, MODEL_NAME  # noqa: E402
from ai.examples import load_example  # noqa: E402
from ai.laws import (  # noqa: E402
    _keywords, article_label, basis_candidates, duty_notice, laws_for, load_laws, needs_other_laws, unmatched_tasks,
)
from ai.limits import current_person, remaining_for_me, PER_PERSON  # noqa: E402
from report import checklist_sheet as CS  # noqa: E402
from report.excel import build_report  # noqa: E402
from server import risk as R  # noqa: E402
from server import store  # noqa: E402

KST = ZoneInfo("Asia/Seoul")
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

app = FastAPI(title="위험성평가 도우미 API", docs_url=None, redoc_url=None)


@app.middleware("http")
async def remember_person(request: Request, call_next):
    """AI 사용 횟수를 사람마다 세려고 브라우저 번호를 기억한다 (이름·주소는 쓰지 않음)"""
    client = (request.headers.get("x-client-id") or "").strip()[:64] or "anonymous"
    token = current_person.set(client)
    try:
        return await call_next(request)
    finally:
        current_person.reset(token)


@app.exception_handler(FriendlyError)
async def friendly(_, exc: FriendlyError):
    return JSONResponse({"message": str(exc)}, status_code=400)


@app.exception_handler(store.StoreError)
async def store_error(_, exc: store.StoreError):
    return JSONResponse({"message": str(exc)}, status_code=503)


def today() -> date:
    return datetime.now(KST).date()


def bad(message: str, code: int = 400):
    raise HTTPException(status_code=code, detail=message)


def decode_photo(data: str | None) -> bytes:
    """'data:image/jpeg;base64,...' 또는 base64 글자를 바이트로"""
    if not data:
        return b""
    if "," in data[:80]:
        data = data.split(",", 1)[1]
    try:
        return base64.b64decode(data)
    except Exception:
        bad("사진을 읽지 못했어요. 다른 사진으로 해 주세요.")


def ai_error(e: Exception, task: str, has_photo: bool = False):
    """AI 오류를 쉬운 안내로 바꿔 돌려준다 (원래 오류는 서버 기록에만)"""
    return JSONResponse({"message": handle_ai_error(e, task=task, has_photo=has_photo)}, status_code=400)


# ---------------- 기본 정보 ----------------

@app.get("/api/meta")
def meta():
    """화면을 그릴 때 필요한 설정: 업종, 작업 버튼, 재해유형, 판정표, 법령 확인일"""
    config = R.accident_config()
    options = TK.load_options()
    laws = load_laws()
    return {
        "industries": list_industries(),
        "taskOptions": options,
        "taskHints": TK.DEFAULT_HINTS,
        "maxTasks": TK.MAX_TASKS,
        "accidentTypes": config["names"],
        "safetyStates": J.SAFETY_STATES,
        "severities": J.SEVERITIES,
        "matrix": J.MATRIX,
        "measureTypes": J.MEASURE_TYPES,
        "lawCheckedOn": laws.get("법령확인일", ""),
        "hasAiKey": has_api_key(),
        "hasLawKey": law_api.has_key(),
        "shared": store.shared(),
        "perPerson": PER_PERSON,
        "maxUpload": ZN.MAX_UPLOAD,
        "perCall": ZN.PER_CALL,
        "model": MODEL_NAME,
    }


@app.get("/api/remaining")
def remaining():
    return {"remaining": remaining_for_me()}


@app.get("/api/example")
def example():
    data = load_example()
    FC.ensure_ids(data.get("체크리스트"))
    return data


# ---------------- 2단계 관련 법령 ----------------

@app.post("/api/laws")
async def laws(request: Request):
    body = await request.json()
    site = body.get("site") or {}
    industry = site.get("업종")
    tasks = site.get("주요작업") or []
    data = load_laws()
    rows = laws_for(industry, tasks, data) if industry else []
    missing = unmatched_tasks(industry, tasks, data) if rows else []
    return {
        "duty": duty_notice(site.get("근로자수"), industry),
        "rows": [{**r, "label": article_label(r)} for r in rows],
        "missing": missing,
        "searchHint": next(iter(sorted(_keywords(missing))), "") if missing else "",
        "otherLaws": needs_other_laws(tasks),
        "common": [{**r, "label": article_label(r)} for r in data["공통"]],
        "checkedOn": data.get("법령확인일", ""),
    }


@app.get("/api/laws/search")
def law_search(q: str = "", by_text: bool = False):
    try:
        return law_api.search_laws(q, by_text=by_text)
    except law_api.LawApiError as e:
        return JSONResponse({"message": str(e)}, status_code=400)


@app.get("/api/basis")
def basis(industry: str | None = None):
    return {"labels": [c["조항"] for c in basis_candidates(industry or None)]}


# ---------------- 3단계 체크리스트 ----------------

@app.post("/api/checklist")
async def checklist(request: Request):
    body = await request.json()
    site = body.get("site") or {}
    if not has_api_key():
        bad("AI 열쇠(API 키)가 설정되어 있지 않아요. 관리자에게 알려 주세요.")
    try:
        items = generate_checklist(site.get("업종"), site.get("근로자수"), TK.task_lines(site))
    except Exception as e:
        return ai_error(e, "체크리스트")
    FC.ensure_ids(items)
    return {"checklist": items, "remaining": remaining_for_me()}


@app.post("/api/checklist/file")
async def checklist_file(request: Request):
    body = await request.json()
    blank = bool(body.get("blank"))
    data = CS.build_checklist_file(body.get("checklist") or [], body.get("site"), None if blank else today(), blank=blank)
    name = "점검표_빈칸.xlsx" if blank else f"점검결과_{today().isoformat()}.xlsx"
    return Response(data, media_type=XLSX)


# ---------------- 5단계 현장 위험 평가 ----------------

@app.post("/api/risk/evaluate")
async def risk_evaluate(request: Request):
    """사진 한 묶음(최대 4장)으로 AI 평가. 화면이 사진을 4장씩 나눠 여러 번 부른다."""
    body = await request.json()
    work = str(body.get("work") or "").strip()
    photos = [decode_photo(p) for p in (body.get("photos") or [])][: ZN.PER_CALL]
    existing = body.get("existing") or None
    if not work and not (existing and photos):
        bad("작업 상황을 먼저 적어주세요.")
    if not has_api_key():
        bad("AI 열쇠(API 키)가 설정되어 있지 않아요. 관리자에게 알려 주세요.")
    try:
        result = R.evaluate_batch(
            work, body.get("site"), body.get("checklist"), body.get("interviews"), photos,
            zone=str(body.get("zone") or ""), photo_offset=int(body.get("photoOffset") or 0),
            existing_rows=existing, first_batch=bool(body.get("firstBatch", True)),
        )
    except Exception as e:
        return ai_error(e, "위험평가", has_photo=bool(photos))
    if body.get("sortAfter"):
        result["위험요인"] = R.sort_and_number(result["위험요인"])
    result["remaining"] = remaining_for_me()
    return result


@app.post("/api/risk/sort")
async def risk_sort(request: Request):
    body = await request.json()
    return {"위험요인": R.sort_and_number(body.get("rows") or [])}


@app.post("/api/risk/view")
async def risk_view(request: Request):
    """AI 결과 + 점검 결과 + 현장 확인 답 + 판정 고치기 → 지금 판정 (AI 안 씀)"""
    body = await request.json()
    rows = R.current_rows(body.get("original") or [], body.get("checklist"), body.get("answers"), body.get("edits"))
    return {"rows": rows, "fields": R.RESULT_FIELDS}


# ---------------- 6단계 보고서 ----------------

@app.post("/api/report")
async def report(request: Request):
    body = await request.json()
    rows = R.report_rows(body.get("rows") or [])
    if not rows:
        bad("먼저 현장 위험 평가를 해 주세요. 평가 결과로 보고서를 만들어요.")
    photos = [decode_photo(p) for p in (body.get("photos") or [])]
    day = date.fromisoformat(body["date"]) if body.get("date") else today()
    try:
        data = build_report(
            {"사진파일": body.get("photoNames"), "위험요인": rows}, body.get("site"), day,
            interviews=body.get("interviews"), checklist=body.get("checklist"), photos=photos or None,
        )
    except Exception as e:
        logger.error(f"엑셀 보고서 만들기 실패 | 오류종류={type(e).__name__} | message={e}")
        bad("보고서 파일을 만들지 못했어요. 잠시 후 다시 시도하고, 계속되면 관리자에게 알려 주세요.", 500)
    return Response(data, media_type=XLSX)


# ---------------- 새 AI 기능 ----------------

FIND_SCHEMA = {
    "type": "object",
    "properties": {
        "picked": {"type": "array", "items": {"type": "string"}, "description": "목록에서 고른 작업 이름 (목록 글자 그대로)"},
        "extra": {"type": "array", "items": {"type": "string"}, "description": "목록에 없는데 꼭 평가해야 할 작업 이름 (짧게, 없으면 빈 목록)"},
    },
    "required": ["picked", "extra"],
}


@app.post("/api/ai/find-tasks")
async def find_tasks(request: Request):
    """하는 일 한 줄 → 업종 작업 목록에서 고르기 (V2Work 'AI가 작업을 찾아 드려요')"""
    body = await request.json()
    text = str(body.get("text") or "").strip()[:300]
    names = [str(n) for n in body.get("options") or []][:40]
    if not text:
        bad("하는 일을 한 줄로 적어 주세요.")
    if not has_api_key():
        bad("AI 열쇠(API 키)가 설정되어 있지 않아요. 관리자에게 알려 주세요.")
    instruction = (
        "너는 산업안전 위험성평가를 돕는다. 사용자가 적은 '하는 일'을 읽고, [작업 목록]에서 해당하는 작업을 모두 고른다. "
        "목록 글자를 그대로 쓴다. 목록에 없지만 위험성평가에 꼭 넣어야 할 작업이 있으면 extra에 15자 이내로 적는다(최대 3개). "
        "추측으로 늘리지 말고, 적힌 내용에서 분명한 것만 고른다."
    )
    prompt = f"[업종] {body.get('industry') or ''}\n[작업 목록]\n" + "\n".join(f"- {n}" for n in names) + f"\n\n[하는 일]\n{text}"
    try:
        data = call_ai_json([prompt], instruction, FIND_SCHEMA, MODEL_NAME, task="작업찾기")
    except Exception as e:
        return ai_error(e, "작업찾기")
    picked = [n for n in data.get("picked") or [] if n in names]
    extra = [str(x).strip()[:20] for x in data.get("extra") or [] if str(x).strip() and str(x).strip() not in names][:3]
    return {"picked": picked, "extra": extra, "remaining": remaining_for_me()}


LANGS = {"en": "영어", "vi": "베트남어", "zh": "중국어", "th": "태국어", "uz": "우즈베크어", "ne": "네팔어", "km": "크메르어", "id": "인도네시아어", "ko": "한국어"}
TRANSLATE_SCHEMA = {
    "type": "object",
    "properties": {"texts": {"type": "array", "items": {"type": "string"}}},
    "required": ["texts"],
}


def translate_texts(texts: list[str], lang: str) -> list[str]:
    if lang not in LANGS:
        bad("지원하지 않는 언어예요.")
    instruction = (
        f"아래 안전 관련 문장들을 {LANGS[lang]}로 번역한다. 현장 근로자가 바로 알아듣게 짧고 쉬운 말로 쓴다. "
        "숫자·단위·고유명사는 그대로 둔다. 문장 수와 순서를 그대로 지켜 texts 배열로 돌려준다."
    )
    data = call_ai_json([json.dumps(texts, ensure_ascii=False)], instruction, TRANSLATE_SCHEMA, MODEL_NAME, task="번역")
    out = [str(t) for t in data.get("texts") or []]
    if len(out) != len(texts):
        raise FriendlyError("번역 결과가 문장 수와 맞지 않아요. 한 번 더 눌러 주세요.")
    return out


@app.post("/api/ai/translate")
async def translate(request: Request):
    body = await request.json()
    texts = [str(t)[:400] for t in body.get("texts") or []][:30]
    if not texts:
        return {"texts": []}
    if not has_api_key():
        bad("AI 열쇠(API 키)가 설정되어 있지 않아요. 관리자에게 알려 주세요.")
    try:
        return {"texts": translate_texts(texts, str(body.get("lang") or "")), "remaining": remaining_for_me()}
    except HTTPException:
        raise
    except Exception as e:
        return ai_error(e, "번역")


FIX_SCHEMA = {
    "type": "object",
    "properties": {
        "fixed": {"type": "string", "enum": ["고쳐짐", "덜 고쳐짐", "판단 못함"]},
        "sentence": {"type": "string", "description": "고친 뒤 사진에서 보이는 것 한 문장 (예: 받침이 끼워져 있어요)"},
    },
    "required": ["fixed", "sentence"],
}


@app.post("/api/ai/fix-check")
async def fix_check(request: Request):
    """완료 사진 확인 보조: 정한 대책이 고친 뒤 사진에 보이는지 (판정은 사람이 '맞아요'를 눌러야 확정)"""
    from google.genai import types

    body = await request.json()
    after = decode_photo(body.get("after"))
    before = decode_photo(body.get("before"))
    if not after:
        bad("고친 뒤 사진을 올려 주세요.")
    if not has_api_key():
        bad("AI 열쇠(API 키)가 설정되어 있지 않아요. 관리자에게 알려 주세요.")
    parts = []
    if before:
        parts += ["[고치기 전 사진]", types.Part.from_bytes(data=R.shrink_photo(before)[0], mime_type="image/jpeg")]
    parts += ["[고친 뒤 사진]", types.Part.from_bytes(data=R.shrink_photo(after)[0], mime_type="image/jpeg")]
    parts.append(f"[위험요인] {body.get('hazard') or ''}\n[정한 대책] {body.get('measure') or ''}")
    instruction = (
        "너는 산업안전 조치 확인을 돕는다. 정한 대책이 '고친 뒤 사진'에 실제로 보이는지만 본다. "
        "사진에서 분명히 보이면 '고쳐짐', 일부만 되었으면 '덜 고쳐짐', 사진으로 알 수 없으면 '판단 못함'. "
        "sentence에는 사진에서 보이는 것을 30자 안팎의 쉬운 한국어 한 문장(~어요 말투)으로 쓴다. 보이지 않는 것을 지어내지 않는다."
    )
    try:
        data = call_ai_json(parts, instruction, FIX_SCHEMA, MODEL_NAME, task="완료사진확인")
    except Exception as e:
        return ai_error(e, "완료사진확인", has_photo=True)
    fixed = data.get("fixed") if data.get("fixed") in ("고쳐짐", "덜 고쳐짐", "판단 못함") else "판단 못함"
    return {"fixed": fixed, "sentence": str(data.get("sentence") or "").strip()[:120], "remaining": remaining_for_me()}


PICK_SCHEMA = {
    "type": "object",
    "properties": {
        "picks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "no": {"type": "integer", "description": "[조항 목록]의 번호"},
                    "task": {"type": "string", "description": "이 조항과 관련된 작업 이름 (주요 작업 중 하나)"},
                    "why": {"type": "string", "description": "왜 관련 있는지 25자 안팎 한 문장"},
                },
                "required": ["no", "task", "why"],
            },
        }
    },
    "required": ["picks"],
}


@app.post("/api/ai/pick-laws")
async def pick_laws(request: Request):
    """2단계: 우리 작업(하는 일·설비·물질까지)에 맞는 조항을 앱 법령 목록 안에서만 고른다.
    낱말이 겹치는지로만 찾던 원래 방식(⭐)은 그대로 두고, AI 추천을 따로 표시한다. 조문 내용은 만들지 않는다."""
    body = await request.json()
    site = body.get("site") or {}
    industry = site.get("업종")
    if not industry:
        bad("먼저 1단계에서 사업장 정보를 입력해 주세요.")
    if not has_api_key():
        bad("AI 열쇠(API 키)가 설정되어 있지 않아요. 관리자에게 알려 주세요.")
    data = load_laws()
    rows = data["업종별"].get(industry, [])
    labels = [article_label(r) for r in rows]
    if not labels:
        return {"picks": []}
    listing = "\n".join(
        f"{i}. {article_label(r)} - {r.get('주요작업', '')}: {r.get('사진판단포인트', '')}" for i, r in enumerate(rows, start=1)
    )
    tasks = "\n".join(f"- {t}" for t in TK.task_lines(site))
    instruction = (
        "너는 산업안전보건 법령 안내를 돕는다. [주요 작업]을 하는 사업장에 해당하는 조항을 [조항 목록]에서만 고른다. "
        "목록에 없는 조항이나 조문 내용을 지어내지 않는다. 작업의 하는 일·설비·물질을 보고 실제로 해당하는 것만 고르고, "
        "애매하면 고르지 않는다. why는 그 작업의 어떤 위험 때문에 해당하는지 쉬운 말 한 문장으로 쓴다."
    )
    prompt = f"[업종] {industry}\n[주요 작업]\n{tasks}\n\n[조항 목록]\n{listing}"
    try:
        result = call_ai_json([prompt], instruction, PICK_SCHEMA, MODEL_NAME, task="법령고르기")
    except Exception as e:
        return ai_error(e, "법령고르기")
    picks, seen = [], set()
    for p in result.get("picks") or []:
        try:
            no = int(p.get("no"))
        except (TypeError, ValueError):
            continue
        if 1 <= no <= len(labels) and labels[no - 1] not in seen:
            seen.add(labels[no - 1])
            picks.append({"label": labels[no - 1], "task": str(p.get("task") or "")[:40], "why": str(p.get("why") or "")[:80]})
    return {"picks": picks, "remaining": remaining_for_me()}


CHECK_PHOTO_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string", "enum": ["있음", "없음", "모름"], "description": "점검 항목의 안전조치가 사진에 보이는지"},
        "sentence": {"type": "string", "description": "사진에서 보이는 것 한 문장 (~어요 말투, 30자 안팎)"},
    },
    "required": ["answer", "sentence"],
}


@app.post("/api/ai/check-photo")
async def check_photo(request: Request):
    """4단계: 점검 항목 사진을 보고 있어요/없어요/모르겠어요를 '제안'만 한다. 고르는 것은 사람이 한다."""
    from google.genai import types

    body = await request.json()
    photo = decode_photo(body.get("photo"))
    item = str(body.get("item") or "").strip()[:200]
    if not photo or not item:
        bad("사진과 점검 항목이 필요해요.")
    if not has_api_key():
        bad("AI 열쇠(API 키)가 설정되어 있지 않아요. 관리자에게 알려 주세요.")
    instruction = (
        "너는 산업안전 현장 점검을 돕는다. [점검 항목]이 묻는 안전조치가 사진에서 분명히 보이면 '있음', "
        "분명히 없거나 잘못되어 있으면 '없음', 사진으로 판단할 수 없으면 '모름'을 고른다. 확실하지 않으면 '모름'. "
        "sentence에는 판단 근거가 된 사진 속 모습을 쉬운 한국어 한 문장으로 쓴다. 보이지 않는 것을 지어내지 않는다."
    )
    parts = [types.Part.from_bytes(data=R.shrink_photo(photo)[0], mime_type="image/jpeg"), f"[점검 항목] {item}"]
    try:
        data = call_ai_json(parts, instruction, CHECK_PHOTO_SCHEMA, MODEL_NAME, task="점검사진")
    except Exception as e:
        return ai_error(e, "점검사진", has_photo=True)
    answer = data.get("answer") if data.get("answer") in ("있음", "없음", "모름") else "모름"
    return {"answer": answer, "sentence": str(data.get("sentence") or "").strip()[:120], "remaining": remaining_for_me()}


# ---------------- 현장 (함께 쓰는 기록) ----------------
# 관리자 화면은 현장 코드 + 관리 열쇠(브라우저에 저장)로 연다. 근로자 화면은 현장 코드만으로 열고 읽기·제보만 한다.

SITE_TTL = None  # 기록은 지우지 않는다 (법정 보관 3년은 앱 밖 파일 보관도 함께 안내)
MAX_DOC = 600_000  # 현장 기록 한 개 최대 크기 (사진은 따로)
MAX_PHOTO = 220_000  # 함께 보는 사진 한 장 최대 크기 (작게 줄여 올림)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _site_key(code: str) -> str:
    return f"site:{code.upper()}"


def _check_code(code: str) -> str:
    code = (code or "").strip().upper()
    if not (4 <= len(code) <= 12 and code.isalnum()):
        bad("현장 코드가 맞지 않아요.", 404)
    return code


def _load_site(code: str) -> dict:
    doc = store.get_json(_site_key(code))
    if not doc:
        bad("현장을 찾지 못했어요. QR이나 주소를 다시 확인해 주세요.", 404)
    return doc


def _owner(code: str, token: str | None) -> dict:
    doc = _load_site(code)
    if not token or _hash(token) != doc.get("tokenHash"):
        bad("이 현장의 관리 권한이 없어요.", 403)
    return doc


@app.post("/api/sites")
async def create_site(request: Request):
    body = await request.json()
    for _ in range(5):
        code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))
        if not store.get_json(_site_key(code)):
            break
    token = secrets.token_hex(16)
    doc = {"code": code, "tokenHash": _hash(token), "name": str(body.get("name") or "")[:40],
           "createdAt": datetime.now(KST).isoformat(timespec="seconds"), "data": {}}
    store.set_json(_site_key(code), doc)
    return {"code": code, "token": token, "shared": store.shared()}


@app.get("/api/sites/{code}")
def get_site(code: str, x_site_token: str | None = Header(default=None)):
    code = _check_code(code)
    doc = _owner(code, x_site_token)
    return {
        "code": code, "name": doc.get("name", ""), "data": doc.get("data", {}),
        "reports": store.list_json(f"reports:{code}"),
        "attendance": store.list_json(f"attend:{code}"),
    }


@app.put("/api/sites/{code}")
async def save_site(code: str, request: Request, x_site_token: str | None = Header(default=None)):
    code = _check_code(code)
    doc = _owner(code, x_site_token)
    body = await request.json()
    data = body.get("data") or {}
    text = json.dumps(data, ensure_ascii=False)
    if len(text) > MAX_DOC:
        bad("기록이 너무 커요. 오래된 기록은 파일로 받아 보관해 주세요.", 413)
    doc["data"] = data
    doc["name"] = str(body.get("name") or doc.get("name") or "")[:40]
    doc["savedAt"] = datetime.now(KST).isoformat(timespec="seconds")
    store.set_json(_site_key(code), doc)
    return {"savedAt": doc["savedAt"], "shared": store.shared()}


@app.put("/api/sites/{code}/reports/{index}")
async def update_report(code: str, index: int, request: Request, x_site_token: str | None = Header(default=None)):
    code = _check_code(code)
    _owner(code, x_site_token)
    reports = store.list_json(f"reports:{code}")
    if not 0 <= index < len(reports):
        bad("제보를 찾지 못했어요.", 404)
    body = await request.json()
    item = reports[index]
    for key in ("status", "textKo", "linked"):
        if key in body:
            item[key] = body[key]
    store.set_list_item(f"reports:{code}", index, item)
    return item


@app.post("/api/photos")
async def save_photo(request: Request, x_site_token: str | None = Header(default=None)):
    """조치 완료 사진처럼 다른 사람도 봐야 하는 작은 사진을 저장한다 (관리자만)"""
    body = await request.json()
    code = _check_code(body.get("code"))
    _owner(code, x_site_token)
    data = str(body.get("data") or "")
    if len(data) > MAX_PHOTO:
        bad("사진이 너무 커요.", 413)
    photo_id = uuid.uuid4().hex[:12]
    store.set_json(f"photo:{code}:{photo_id}", data)
    return {"id": photo_id}


@app.get("/api/photos/{code}/{photo_id}")
def get_photo(code: str, photo_id: str):
    code = _check_code(code)
    data = store.get_json(f"photo:{code}:{photo_id[:20]}")
    if not data:
        bad("사진을 찾지 못했어요.", 404)
    return {"data": data}


# ---------------- 근로자 화면 (로그인 없음) ----------------

@app.get("/api/public/{code}")
def public_site(code: str):
    """근로자가 QR로 여는 화면: 오늘 TBM의 조심할 것 (이름·연락처 없음)"""
    code = _check_code(code)
    doc = _load_site(code)
    data = doc.get("data", {})
    day = today().isoformat()
    tbm = (data.get("tbm") or {}).get(day) or {}
    attend = [a for a in store.list_json(f"attend:{code}") if a.get("date") == day]
    return {
        "name": doc.get("name", ""), "date": day, "tbm": tbm,
        "languages": tbm.get("languages") or ["ko"], "attendCount": len(attend),
    }


@app.post("/api/public/{code}/attend")
async def public_attend(code: str, request: Request):
    code = _check_code(code)
    _load_site(code)
    body = await request.json()
    day = today().isoformat()
    device = str(body.get("device") or "")[:40]
    attend = store.list_json(f"attend:{code}")
    mine = [a for a in attend if a.get("date") == day and a.get("device") == device]
    if not mine:
        store.push_json(f"attend:{code}", {"date": day, "at": datetime.now(KST).strftime("%H:%M"),
                                           "lang": str(body.get("lang") or "ko")[:5], "device": device})
        attend = store.list_json(f"attend:{code}")
    today_list = [a for a in attend if a.get("date") == day]
    order = next((i for i, a in enumerate(today_list, start=1) if a.get("device") == device), len(today_list))
    return {"count": len(today_list), "order": order}


REPORT_TYPES = ["떨어짐", "넘어짐", "끼임", "맞음", "감전", "기타"]


@app.post("/api/public/{code}/report")
async def public_report(code: str, request: Request):
    """근로자 제보 (이름 없이)"""
    code = _check_code(code)
    _load_site(code)
    body = await request.json()
    photo = str(body.get("photo") or "")
    if len(photo) > MAX_PHOTO:
        bad("사진이 너무 커요. 다시 찍어 주세요.", 413)
    photo_id = ""
    if photo:
        photo_id = uuid.uuid4().hex[:12]
        store.set_json(f"photo:{code}:{photo_id}", photo)
    kind = str(body.get("type") or "기타")
    item = {
        "id": uuid.uuid4().hex[:10],
        "at": datetime.now(KST).isoformat(timespec="minutes"),
        "type": kind if kind in REPORT_TYPES else "기타",
        "nearMiss": bool(body.get("nearMiss")),
        "text": str(body.get("text") or "")[:300],
        "lang": str(body.get("lang") or "ko")[:5],
        "photoId": photo_id,
        "status": "새것",
    }
    store.push_json(f"reports:{code}", item)
    return {"ok": True}


# ---------------- 내 컴퓨터에서 만든 화면(dist/)까지 한 번에 띄우기 (배포에서는 Vercel이 화면을 따로 준다) ----------------
import os  # noqa: E402

if os.getenv("SERVE_DIST") and (ROOT / "dist").exists():
    from fastapi.responses import FileResponse  # noqa: E402

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        target = (ROOT / "dist" / path).resolve()
        if path and target.is_file() and (ROOT / "dist") in target.parents:
            return FileResponse(target)
        return FileResponse(ROOT / "dist" / "index.html")
