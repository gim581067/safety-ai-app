"""5단계 현장 위험 평가 로직 (원래 pages/5_현장위험평가.py 안에 있던 것을 그대로 옮김, 새 앱 12/2)

화면과 상관없는 부분만 모았다. 바뀐 곳:
- analyze: Streamlit 저장(st.cache_data)을 빼고 매번 AI를 부른다 ("다시 만들기"가 정말 새로 만들도록)
- apply_edits: 표 편집기(pandas) 대신 {번호: 고친 값} 사전을 받는다
- evaluate_batch / current_rows: 화면이 부르던 순서를 함수로 묶음
"""

import copy
import io
import json
import os
import re
from pathlib import Path

from google.genai import types
from PIL import Image, ImageOps

from ai.common import PROJECT_ROOT, MODEL_NAME, FriendlyError, call_ai_json
from ai import tasks as TK
from ai import judgment as J
from ai.laws import basis_candidates, candidates_text, pick_basis
from ai import field_check as FC
from ai import interview as IV
from ai import zones as ZN

# AI 지시문 파일 (이슈 #15: ai/프롬프트/에 저장)
RISK_PROMPT_PATH = PROJECT_ROOT / "ai" / "프롬프트" / "위험평가_v3.md"  # v1·v2는 비교용으로 남김 (v3: #58)
if os.getenv("RISK_PROMPT_FILE"):
    RISK_PROMPT_PATH = PROJECT_ROOT / "ai" / "프롬프트" / os.environ["RISK_PROMPT_FILE"]

# 결과 약속: 위험요인 하나마다 이 순서로 칸을 둔다 (11/18 결정 메모 4절, 11/20 보고서 양식 v3)
# 판정·AI 원안 위험성·개선 후 위험성은 상/중/하 중 하나
RESULT_FIELDS = [
    "번호", "작업", "찾은 경로", "재해유형", "내용", "근거",
    "현재 안전조치", "안전조치 상태", "다치면", "판정", "판단 이유", "허용 여부", "AI 원안 위험성",
    "관련체크리스트", "개선가이드", "대책 유형", "잠정 조치", "개선 후 안전조치 상태", "개선 후 위험성",
    # #58: 4단계 체크리스트 연결(화면에 안 보이는 고유번호)과 현장 확인
    "관련체크리스트_id", "확인 필요", "확인 질문", "확인 위치", "현장 확인 답",
    "청취 기록번호",  # #53: 1단계 근로자 청취와 연결 (엑셀 '평가표 반영 번호')
    "구역", "사진번호",  # 12/1: 구역별 이어서 평가하기, 위험이 보이는 사진(1부터, 0은 사진 없음) → 보고서 개선 전 사진
]
# 화면 표에 보여줄 칸과 화면 이름
DISPLAY_FIELDS = [("번호", "번호"), ("재해유형", "재해유형"), ("내용", "유해·위험요인"),
                  ("판정", "위험성"), ("판단 이유", "판단 이유"), ("개선가이드", "감소대책")]

# ---------------- 재해유형 (PM 설정 파일에서 읽기만 한다) ----------------

ACCIDENT_TYPES_PATH = PROJECT_ROOT / "설정" / "재해유형.json"
OTHER_TYPE = "기타"  # 목록에 맞는 것이 없을 때 쓰는 이름


def load_accident_types(path: Path = ACCIDENT_TYPES_PATH) -> dict:
    """설정/재해유형.json에서 재해유형 이름·뜻·헷갈리는유형과 구분원칙을 읽는다. 파일은 고치지 않는다."""
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    type_list = [t for t in data["재해유형"] if str(t.get("이름", "")).strip()]
    names = [str(t["이름"]).strip() for t in type_list]
    if OTHER_TYPE not in names:  # 파일에 '기타'가 빠져 있어도 항상 고를 수 있게 한다
        names.append(OTHER_TYPE)
        type_list.append({"이름": OTHER_TYPE, "뜻": "위 목록에 맞는 것이 없을 때만 사용"})
    principles = [str(p) for p in data.get("구분원칙", [])]
    return {"names": names, "types": type_list, "principles": principles}


def build_system_instruction(config: dict) -> str:
    """AI 기본 지시문. 재해유형 목록과 구분원칙은 설정 파일 내용을 그대로 넣는다.
    AI는 상·중·하를 직접 고르지 않고, 안전조치 상태와 다치면을 고른다 (판정은 프로그램이 표로 정함)."""
    principle_lines = "\n".join(f"- {p}" for p in config["principles"])
    type_lines = []
    for t in config["types"]:
        line = f"- {str(t['이름']).strip()}: {t.get('뜻', '')}"
        confusing = str(t.get("헷갈리는유형", "")).strip()
        if confusing and confusing != "없음":
            line += f" (헷갈리는 유형: {confusing})"
        type_lines.append(line)
    type_lines = "\n".join(type_lines)
    states = " / ".join(J.SAFETY_STATES)
    severities = " / ".join(J.SEVERITIES)
    measure_types = " → ".join(J.MEASURE_TYPES)

    template = RISK_PROMPT_PATH.read_text(encoding="utf-8")
    template = re.sub(r"<!--.*?-->\s*", "", template, flags=re.S)  # 맨 위 설명 주석은 빼고 보낸다
    return template.format(
        OTHER_TYPE=OTHER_TYPE,
        states=states,
        severities=severities,
        measure_types=measure_types,
        principle_lines=principle_lines,
        type_lines=type_lines,
    ).strip()


MAX_PHOTOS = ZN.PER_CALL  # AI 한 번에 보내는 사진 수. 더 올리면 4장씩 나눠 여러 번 부른다 (12/1)
MAX_UPLOAD = ZN.MAX_UPLOAD  # 한 번에 올릴 수 있는 사진 수
MAX_PHOTO_SIDE = 1280  # 사진 긴 변을 이 크기로 줄여서 보냄 (빠르고, AI 사용량도 줄어듦)


def shrink_photo(data: bytes) -> tuple[bytes, str]:
    """휴대폰 사진을 바로 세우고(회전 정보 반영), 크기를 줄여 JPG로 바꾼다.
    사진 속 촬영 위치(GPS) 같은 정보도 이때 빠진다. 읽을 수 없는 사진이면 원본을 그대로 돌려준다."""
    try:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        img = img.convert("RGB")
        img.thumbnail((MAX_PHOTO_SIDE, MAX_PHOTO_SIDE))
        out = io.BytesIO()
        img.save(out, format="JPEG", quality=85)
        return out.getvalue(), "image/jpeg"
    except Exception:
        return data, "image/jpeg"


def build_request_text(
    work_text: str, site: dict | None, candidates: list[dict], photo_count: int, checklist: list | None = None,
    interviews: list | None = None,
) -> str:
    """AI에게 보낼 글: 작업 상황, (있으면) 1단계 사업장 정보·근로자 청취, (있으면) 4단계 점검 결과, 근거 후보"""
    parts = []
    if photo_count:
        note = "" if photo_count == 1 else f" {photo_count}장 (같은 현장을 여러 방향에서 찍은 사진, 겹치는 위험요인은 한 번만 적기)"
        parts.append(f"[주요 근거: 위 사진{note}]\n[보조 설명: 작업 상황]\n{work_text}")
    else:
        parts.append(f"[작업 상황]\n{work_text}")
    if site:
        tasks = "\n".join(f"- {t}" for t in TK.task_lines(site))  # 1단계에서 자세히 적은 내용까지 (12/1)
        parts.append(f"[사업장 정보]\n- 업종: {site.get('업종', '')}\n[주요 작업]\n{tasks}")
    if interviews:
        parts.append("[근로자 청취] (기록번호 (직군) [아차사고] 내용)\n" + IV.for_ai(interviews))
    if checklist:
        parts.append("[4단계 점검 결과] (번호. [결과] 체크리스트 항목)\n" + FC.checklist_for_ai(checklist))
    parts.append("[근거 후보] (번호. [업종/공통] 조항 - 확인할 것)\n" + candidates_text(candidates))
    return "\n\n".join(parts)


def build_response_schema(type_names: list[str]) -> dict:
    """AI가 돌려줄 모양. 정해진 값만 쓰는 칸은 목록에서만 고르게 막아 둔다.
    번호·판정·허용 여부·근거 문구·찾은 경로는 프로그램이 채운다."""
    text = {"type": "string"}
    return {
        "type": "object",
        "properties": {
            "risks": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "task": {**text, "description": "작업"},
                        "accident_type": {"type": "string", "enum": type_names, "description": "재해유형"},
                        "content": {**text, "description": "내용(유해·위험요인)"},
                        "current_measures": {**text, "description": "현재 안전조치"},
                        "safety_state": {"type": "string", "enum": J.SAFETY_STATES, "description": "안전조치 상태"},
                        "severity": {"type": "string", "enum": J.SEVERITIES, "description": "다치면"},
                        "reason": {**text, "description": "판단 이유"},
                        "guide": {**text, "description": "개선가이드(감소대책)"},
                        "measure_type": {"type": "string", "enum": J.MEASURE_TYPES, "description": "대책 유형"},
                        "interim": {**text, "description": "잠정 조치"},
                        "after_state": {"type": "string", "enum": J.SAFETY_STATES, "description": "개선 후 안전조치 상태"},
                        "basis_no": {"type": "integer", "description": "[근거 후보] 번호, 없으면 0"},
                        "checklist_nos": {
                            "type": "array", "items": {"type": "integer"},
                            "description": "관련 [4단계 점검 결과] 번호들, 없으면 빈 목록",
                        },
                        "need_check": {"type": "boolean", "description": "확인 필요 (사망·중상 위험인데 안전조치를 확인할 수 없음)"},
                        "check_question": {**text, "description": "현장 확인 질문, 확인 필요가 아니면 빈칸"},
                        "check_where": {**text, "description": "확인 위치, 확인 필요가 아니면 빈칸"},
                        "interview_no": {**text, "description": "이 위험을 알려 준 [근로자 청취] 기록번호, 없으면 빈칸"},
                        "photo_no": {"type": "integer", "description": "이 위험이 가장 잘 보이는 사진 번호(1부터), 사진에 안 보이면 0"},
                    },
                    "required": [
                        "task", "accident_type", "content", "current_measures", "safety_state", "severity",
                        "reason", "guide", "measure_type", "interim", "after_state", "basis_no",
                        "checklist_nos", "need_check", "check_question", "check_where", "interview_no",
                        "photo_no",
                    ],
                },
            }
        },
        "required": ["risks"],
    }


# 설정 파일을 읽는다. 읽지 못하면 화면에서 안내하고 분석을 막는다.
try:
    ACCIDENT_CONFIG = load_accident_types()
    ACCIDENT_CONFIG_ERROR = None
except (OSError, ValueError, KeyError, TypeError, AttributeError) as config_error:
    ACCIDENT_CONFIG = None
    ACCIDENT_CONFIG_ERROR = config_error


def analyze(
    request_text: str,
    images: tuple,
    model_name: str,
    system_instruction: str,
    response_schema: dict,
) -> list[dict]:
    """AI 한 번 호출로 사진(최대 4장)과 글을 함께 보내 위험요인 목록을 받는다."""
    # 사진 여러 장과 글을 AI 한 번 호출로 함께 보낸다 (사진 수만큼 호출하지 않음)
    contents = [types.Part.from_bytes(data=data, mime_type=mime) for data, mime in images]
    contents.append(request_text)

    data = call_ai_json(contents, system_instruction, response_schema, model_name, task="위험평가")
    try:
        risks = data["risks"]
    except (KeyError, TypeError):
        raise FriendlyError("AI가 결과를 표 모양으로 정리하지 못했어요. 한 번 더 눌러 주세요.")
    return risks


def _pick(value, allowed: list[str], default: str) -> str:
    """정해진 값 중 하나만. 아니면 default (조심하는 쪽 값)."""
    value = str(value or "").strip()
    return value if value in allowed else default


def apply_judgment(row: dict) -> dict:
    """안전조치 상태·다치면으로 판정, 허용 여부, 개선 후 위험성을 다시 계산한다. (사람이 고쳤을 때도 이걸 쓴다)"""
    level = J.judge(row["안전조치 상태"], row["다치면"])
    row["판정"] = level
    row["허용 여부"] = J.allowance_for(level)
    row["개선 후 위험성"] = J.judge(row["개선 후 안전조치 상태"], row["다치면"])
    return row


def build_result(
    ai_risks: list[dict], photo_name: str | None, allowed_types: list[str], candidates: list[dict],
    checklist: list | None = None, interviews: list | None = None,
    zone: str = "", photo_offset: int = 0, photo_count: int = 0,
) -> dict:
    """AI 결과를 팀이 약속한 모양으로 정리한다. (판정은 AI가 고른 값 그대로, 4단계 결과는 화면에서 적용: FC.resolve)
    zone: 구역 이름(작업 앞에 [구역]), photo_offset/photo_count: 이번에 보낸 사진이 전체에서 몇 번째부터 몇 장인지"""
    found_by = "사진" if photo_name else "순회점검"
    record_nos = {r["기록번호"] for r in interviews or []}
    items = []
    for risk in ai_risks:
        accident_type = str(risk.get("accident_type", "")).strip()
        row = {
            "작업": ZN.tag_zone(str(risk.get("task", "")), zone),
            "찾은 경로": found_by,
            # 목록에 없는 이름이 오면 '기타'로 바꾼다
            "재해유형": accident_type if accident_type in allowed_types else OTHER_TYPE,
            "내용": str(risk.get("content", "")).strip(),
            "근거": pick_basis(candidates, risk.get("basis_no")),
            "현재 안전조치": str(risk.get("current_measures", "")).strip(),
            # 모르는 값은 조심하는 쪽으로: 안전조치 없음, 다치면 사망·장애
            "안전조치 상태": _pick(risk.get("safety_state"), J.SAFETY_STATES, "없음"),
            "다치면": _pick(risk.get("severity"), J.SEVERITIES, "사망·장애"),
            "판단 이유": str(risk.get("reason", "")).strip(),
            "관련체크리스트": [],  # 나중에 체크리스트 번호와 연결한다
            "개선가이드": str(risk.get("guide", "")).strip(),
            "대책 유형": _pick(risk.get("measure_type"), J.MEASURE_TYPES, J.MEASURE_TYPES[0]),
            "잠정 조치": str(risk.get("interim", "")).strip(),
            "개선 후 안전조치 상태": _pick(risk.get("after_state"), J.SAFETY_STATES, "잘 되어 있음"),
            "관련체크리스트_id": FC.ids_for_numbers(checklist, risk.get("checklist_nos")),
            "구역": (zone or "").strip(),
            "사진번호": ZN.photo_number(risk.get("photo_no"), photo_offset, photo_count),
        }
        # 근로자 청취에서 나온 위험이면 찾은 경로를 "청취·아차사고"로 (#53)
        interview_no = str(risk.get("interview_no") or "").strip()
        row["청취 기록번호"] = interview_no if interview_no in record_nos else ""
        if row["청취 기록번호"]:
            row["찾은 경로"] = IV.FOUND_BY
        # 현장 확인 목록 대상: AI가 확인 필요라고 했고, 안전조치 없음 + 사망·중상일 때만 (#58)
        row["확인 필요"] = FC.needs_check(row["안전조치 상태"], row["다치면"], risk.get("need_check"))
        row["확인 질문"] = str(risk.get("check_question") or "").strip() if row["확인 필요"] else ""
        row["확인 위치"] = str(risk.get("check_where") or "").strip() if row["확인 필요"] else ""
        if row["확인 필요"] and not row["확인 질문"]:
            row["확인 질문"] = f"이 위험을 막는 안전조치가 현장에 있나요? ({row['현재 안전조치'] or '확인되지 않음'})"
        row["현장 확인 답"] = ""
        apply_judgment(row)
        row["AI 원안 위험성"] = row["판정"]  # 사람이 고치기 전 값 (엑셀 "수정 여부"에 씀)
        items.append(row)
    # 아차사고는 반드시 평가에 넣는다 (지침 제10조): AI가 빠뜨린 것은 프로그램이 한 줄 넣고 '확인 필요'로 (#53)
    for row in IV.near_miss_rows(items, interviews or []):
        row["관련체크리스트"] = []
        row["구역"], row["사진번호"] = "", 0
        apply_judgment(row)
        row["AI 원안 위험성"] = row["판정"]
        items.append(row)
    # 위험한 것부터 정렬한다 (상 → 중 → 하)
    items.sort(key=lambda r: J.LEVELS.index(r["판정"]))

    numbered = []
    for number, item in enumerate(items, start=1):
        item["번호"] = number
        numbered.append({field: item.get(field) for field in RESULT_FIELDS})
    return {
        "사진파일": photo_name,  # 사진이 없으면 None (JSON으로는 null)
        "위험요인": numbered,
    }


def apply_edits(original_rows: list[dict], edits: dict) -> list[dict]:
    """화면에서 고친 안전조치 상태·다치면·개선 후 상태를 원본에 덮어쓰고 판정을 다시 계산한다.
    edits: {번호: {"안전조치 상태", "다치면", "개선 후 안전조치 상태", "고친 이유"}} (원래 앱은 표 편집기 값)
    AI 원안 위험성은 그대로 둔다."""
    rows = copy.deepcopy(original_rows)
    by_number = {int(k): v for k, v in (edits or {}).items() if isinstance(v, dict)}
    for row in rows:
        change = by_number.get(int(row["번호"]))
        if change:
            row["안전조치 상태"] = _pick(change.get("안전조치 상태"), J.SAFETY_STATES, row["안전조치 상태"])
            row["다치면"] = _pick(change.get("다치면"), J.SEVERITIES, row["다치면"])
            row["개선 후 안전조치 상태"] = _pick(
                change.get("개선 후 안전조치 상태"), J.SAFETY_STATES, row["개선 후 안전조치 상태"]
            )
            # 사람이 고친 이유를 적으면 판단 이유 뒤에 붙인다 (#59, 엑셀 양식은 그대로)
            reason = str(change.get("고친 이유") or "").strip()
            if reason:
                row["판단 이유"] = f"{row['판단 이유']} (고친 이유: {reason})"
            row["판단 이유 고침"] = bool(reason)
        apply_judgment(row)
    return rows


# ---------------- 화면이 부르던 순서 (원래 5단계 evaluate / base_rows) ----------------

_CONFIG = None


def accident_config() -> dict:
    global _CONFIG
    if _CONFIG is None:
        _CONFIG = load_accident_types()
    return _CONFIG


def evaluate_batch(
    work_text: str, site: dict | None, checklist: list | None, interviews: list | None,
    images: list[bytes], zone: str = "", photo_offset: int = 0, existing_rows: list | None = None,
    first_batch: bool = True,
) -> dict:
    """사진 한 묶음(최대 4장)을 AI에 보내고, 지금 표(existing_rows)가 있으면 뒤에 더한다.
    돌려주는 값: {"위험요인", "더함", "같아서뺌"}"""
    config = accident_config()
    FC.ensure_ids(checklist)
    shrunk = [shrink_photo(data) for data in images][:MAX_PHOTOS]
    candidates = basis_candidates(site.get("업종") if site else None)
    # 근로자 청취는 처음 평가의 첫 묶음에만 보낸다 (아차사고 줄이 겹치지 않게)
    use_interviews = interviews if (not existing_rows and first_batch) else None
    ai_risks = analyze(
        build_request_text(work_text.strip(), site, candidates, len(shrunk), checklist, use_interviews),
        tuple(shrunk),
        MODEL_NAME,
        build_system_instruction(config),
        build_response_schema(config["names"]),
    )
    part = build_result(
        ai_risks, "사진" if shrunk else None, config["names"], candidates, checklist, use_interviews,
        zone=zone, photo_offset=photo_offset, photo_count=len(shrunk),
    )
    if existing_rows:
        rows, added, skipped = ZN.merge(existing_rows, part["위험요인"])
    else:
        rows, added, skipped = part["위험요인"], len(part["위험요인"]), 0
    return {"위험요인": rows, "더함": added, "같아서뺌": skipped}


def sort_and_number(rows: list[dict]) -> list[dict]:
    """처음 평가를 여러 묶음으로 했으면 위험한 순서로 다시 줄 세우고 번호를 새로 매긴다."""
    rows = [dict(r) for r in rows]
    rows.sort(key=lambda r: J.LEVELS.index(r["판정"]))
    for number, r in enumerate(rows, start=1):
        r["번호"] = number
    return rows


def current_rows(original_rows: list[dict], checklist: list | None, answers: dict | None, edits: dict | None) -> list[dict]:
    """AI 결과 → 4단계 점검 결과·현장 확인 답 적용(FC.resolve) → 판정 고치기(apply_edits). 원래 5단계 화면과 같은 순서."""
    FC.ensure_ids(checklist)
    base = FC.resolve(original_rows, checklist, answers or {})
    final = apply_edits(base, edits or {})
    for row in final:
        row.setdefault("판단 이유 고침", False)
    return final


def report_rows(rows: list[dict]) -> list[dict]:
    """6단계 보고서로 넘길 때는 약속한 칸만 (화면용 칸은 뺀다)"""
    return [{field: row.get(field) for field in RESULT_FIELDS} for row in rows]
