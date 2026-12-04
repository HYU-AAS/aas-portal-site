# -*- coding: utf-8 -*-
"""지침 점검: '장비 AAS 참조모델 점검 결과와 수정 지침'(2026-11-17)의 공통 규칙을 AASX에 적용한다.

장비 종류와 무관한 규칙만 쓴다(특정 장비 이름·목록 없음). 코드는 '보고'만 하고 모델을 고치지 않는다.
게이트(Critical) 판정에는 들어가지 않는다. 판정 이름은 지침 6.2를 따른다.
  미흡       : 템플릿 그대로인 추가 서브모델, 완전 사슬 0개, 판단 서브모델이 운전 항목을 가리키지 않음
  확인 필요  : 설정에 현황 짝 없음, 현황에 이력 없음, 제품·자재 항목, 판단 서브모델 없음
  정리 대상  : 쓰이지 않는 ConceptDescription
  형식 수정  : 파일명, 값에 단위 혼입, 예시 값 누락, Time Series 레코드 과다, 이름 규칙, 계획서 템플릿 버전
  참고       : 표준 사전(IDTA, ECLASS, IEC CDD) 검토 대상

판정 방법은 점검 대장과 같다(재점검 때 전후 비교가 되도록).
  자리     : 놓인 서브모델로 정함. ① 기준=TechnicalData ② 설정=ProcessParameters ③ 현황=OperationalData
             ④ 이력=TimeSeries ⑤ 판단=예지보전·KPI
  물리량   : 항목 이름에서 역할 표기(Actual, Measured, Current, Setpoint, Target, Max, Min, Rated, Nominal,
             Range, Limit, Threshold)를 뗀 나머지. 예) InjectionPressureSetpoint → injection pressure
  짝       : 같은 모델 안에서 같은 물리량이 다른 서브모델에도 있는 것. 이름 규칙으로 세므로 틀릴 수 있다.
  대상     : 자체 정의 항목(semanticId가 smart-factory.kr인 끝 요소), 서브모델마다 같은 물리량은 한 번만 셈
"""
import os, re, json, decimal

import basyx.aas.model as m

OWN_NS = "smart-factory.kr"
BASIC = ("NP", "HD", "TD", "OD")                       # 공고의 기본 서브모델 4종

# 판정 이름과 순서(지침 공통 2: 흐름이 먼저, 형식은 나중)
VERDICTS = ["미흡", "확인 필요", "정리 대상", "형식 수정", "참고"]

# 역할 표기. 앞에서 떼는 말, 뒤에서 떼는 말을 따로 둔다(뒤의 Current는 전류라서 떼지 않음).
ROLE_OF = {"actual": "현황", "measured": "현황", "current": "현황",
           "setpoint": "설정", "set": "설정", "target": "설정",
           "max": "최대", "maximum": "최대", "min": "최소", "minimum": "최소",
           "rated": "정격", "nominal": "정격", "range": "범위", "limit": "한계", "threshold": "한계"}
HEAD_ROLES = {"actual", "measured", "current", "set", "target", "max", "maximum", "min", "minimum", "rated", "nominal"}
TAIL_ROLES = {"actual", "setpoint", "set", "target", "max", "maximum", "min", "minimum", "range", "limit",
              "threshold", "rated", "nominal"}

# 지침 공통 2: 공통 항목은 공통 이름. (표준 이름, 같은 뜻으로 보이는 변형 이름 패턴)
COMMON_NAMES = [
    ("DeviceRunState", re.compile(r"^[A-Za-z]*(Operation|Operating|Run|Running)(State|Status)$")),
    ("PowerConsumptionActual", re.compile(r"^(Instant|Instantaneous|Active|Current|Actual|Measured)?PowerConsumption(Actual|Current|Value)?$")),
    ("CumulativeOperatingHours", re.compile(r"^(Total|Cumulative|Accumulated)?(Operating|Operation|Running|Run)(Hours|Time|Hour)(SinceStart)?$")),
    ("EmergencyStopStatus", re.compile(r"^E(mergency)?Stop(State|Status|Active|Signal)?$")),
]
# 지침 2.2: 표준 사전을 먼저 볼 일반 물리량
GENERAL_QTY = {"temperature", "pressure", "current", "voltage", "speed", "velocity", "power", "frequency",
               "humidity", "torque", "force", "flow", "weight", "mass", "vibration", "level"}

FILE_NAME_RE = re.compile(r"^[A-Z][A-Za-z0-9]*_v\d+\.\d+\.\d+\.aasx$")
# 값에 단위가 섞였는지: 숫자(범위·곱 포함)에 바로 단위 글자가 붙은 글자 값. 예) '4200 kg', '±0.02 mm', '2000 x 1500 mm'
UNIT_IN_VALUE_RE = re.compile(r"^[±~<>≤≥+\-]?\s*\d[\d.,/]*\s*(?:(?:x|×|\*|~|-|to)\s*\d[\d.,/]*\s*)*[A-Za-zµμ°%℃Ω㎜㎏]")   # 숫자와 기호만인 코드(예: 분류 코드 '27-38-01-01')는 제외
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}|$)")   # 날짜·시각 값은 단위 혼입이 아님
TS_MAX_LEAVES = 1000


def _is_num(vt):
    """숫자형 자료형인가(basyx는 xs:double을 float, xs:integer를 int, xs:boolean을 bool로 나타낸다)."""
    return isinstance(vt, type) and issubclass(vt, (int, float, decimal.Decimal)) and not issubclass(vt, bool)


# ---------------- 모델 읽기 ----------------
def sm_code(sm):
    """서브모델 → 약어(점검 대장 표기). 표준은 idShort로, 자체 정의는 이름의 낱말로 판정."""
    ish = sm.id_short or ""
    low = ish.lower()
    table = [("nameplate", "NP"), ("handover", "HD"), ("technicaldata", "TD"), ("operationaldata", "OD"),
             ("processparameter", "PP"), ("timeseries", "TS"), ("predictivemaintenance", "PdM"),
             ("functionalsafety", "FS"), ("reliability", "Rel"), ("aimodel", "AIN"),
             ("assetinterface", "AID")]
    for key, code in table:
        if key in low:
            return code
    if re.search(r"kpi|performance|pvm", low):
        return "KPI"
    return ish


def _semid(el):
    s = getattr(el, "semantic_id", None)
    return s.key[0].value if (s and s.key) else ""


def _kids(el):
    if isinstance(el, (m.SubmodelElementCollection, m.SubmodelElementList)):
        return list(el.value)
    if isinstance(el, m.Entity):
        return list(el.statement)
    return []


def _seg(el, parent):
    if isinstance(parent, m.SubmodelElementList):
        return "[]"
    return el.id_short or "[]"


def _value_text(el):
    if isinstance(el, m.Property):
        return "" if el.value is None else str(el.value)
    if isinstance(el, m.MultiLanguageProperty):
        return " / ".join(str(v) for v in (el.value or {}).values()) if el.value else ""
    if isinstance(el, m.Range):
        if el.min is None and el.max is None:
            return ""
        return f"{el.min}..{el.max}"
    if isinstance(el, (m.File, m.Blob)):
        return "" if not el.value else str(el.value) if isinstance(el, m.File) else "(blob)"
    if isinstance(el, m.ReferenceElement):
        return "" if not (el.value and el.value.key) else "→ " + "/".join(k.value for k in el.value.key)
    return None


def _card(el):
    for q in (getattr(el, "qualifier", None) or []):
        if "ardinal" in (q.type or ""):
            return str(q.value or "")
    return ""


def leaves(store):
    """끝 요소 목록. 각 항목: sm, code, path, idShort, kind, vt, value, sid, own, card, area(PP만)."""
    out = []
    for sm in [o for o in store if isinstance(o, m.Submodel)]:
        code = sm_code(sm)
        def rec(el, parent, path):
            p = path + [_seg(el, parent)]
            kids = _kids(el)
            if isinstance(el, (m.SubmodelElementCollection, m.SubmodelElementList, m.Entity)):
                for k in kids:
                    rec(k, el, p)
                return
            vt = getattr(el, "value_type", None)
            ish = el.id_short if (el.id_short and not el.id_short.startswith("generated_submodel_list_hack")) else None
            sid = _semid(el)
            out.append({"sm": sm.id_short, "code": code, "path": "/".join(p), "idShort": ish or p[-1],
                        "kind": type(el).__name__, "vt": vt, "num": _is_num(vt), "str": vt is str,
                        "value": _value_text(el), "sid": sid, "own": OWN_NS in sid,
                        "card": _card(el), "area": _pp_area(p) if code == "PP" else None, "el": el})
        for e in sm.submodel_element:
            rec(e, sm, [])
    return out


def _pp_area(path):
    """Process Parameters 안의 영역(점검 대장 'PP 영역'): 공정 설정, 자원, 제품, 투입물, 기타."""
    for s in path[:-1]:
        low = s.lower()
        if low.startswith("productparameter"): return "제품"
        if "bom" in low or "billofmaterial" in low or low.startswith("input"): return "투입물"
        if low.startswith("resource"): return "자원"
        if low.startswith("processparameter"): return "공정 설정"
    return "기타"


# ---------------- 이름 → 물리량 ----------------
def words(name):
    s = re.sub(r"Set[Pp]oint", "Setpoint", name or "")
    return [w.lower() for w in re.findall(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+", s)]


def split_role(name):
    """(물리량, 역할 표기 목록). 역할만으로 된 이름은 물리량 None."""
    w = words(name)
    roles = []
    while len(w) > 1 and w[0] in HEAD_ROLES:
        roles.append(ROLE_OF[w.pop(0)])
    while len(w) > 1 and w[-1] in TAIL_ROLES:
        roles.append(ROLE_OF[w.pop()])
    if not w or (len(w) == 1 and w[0] in ROLE_OF):
        return None, roles
    return " ".join(w), roles


# ---------------- 점검 ----------------
def analyze(store, aasx_path=None, mapping=None, max_list=None, keep_cds=()):
    """keep_cds: 참조가 없어도 일부러 남기는 CD id(생성기의 선제검토 #77 처리: 같은 idShort의 공식 원본 CD)."""
    L = leaves(store)
    subs = [o for o in store if isinstance(o, m.Submodel)]
    codes = {s.id_short: sm_code(s) for s in subs}
    own = [x for x in L if x["own"]]
    for x in own:
        x["qty"], x["roles"] = split_role(x["idShort"])
    items = []

    def add(key, verdict, title, todo, entries, detail=""):
        items.append({"key": key, "verdict": verdict, "title": title, "todo": todo,
                      "count": len(entries), "detail": detail, "entries": entries})

    # ---- 흐름 ----
    def Q(code, area_ok=None):
        return {x["qty"] for x in own if x["code"] == code and x["qty"]
                and (area_ok is None or x["area"] in area_ok)}
    q1, q2, q3, q4 = Q("TD"), Q("PP"), Q("OD"), Q("TS")
    q2p = Q("PP", {"공정 설정"})
    q2set = Q("PP", {"공정 설정", "자원", "기타"})
    judge_codes = [c for c in codes.values() if c in ("PdM", "KPI")]
    op_names = {x["idShort"] for x in own if x["code"] in ("OD", "TS")}
    pointed = set()
    for x in L:
        if x["code"] not in ("PdM", "KPI") or not x["value"]:
            continue
        for nm in op_names:
            if re.search(r"(?<![A-Za-z0-9])" + re.escape(nm) + r"(?![A-Za-z0-9])", x["value"]):
                pointed.add(nm)
    flow = {
        "spec": len(q1), "spec_to_run": len(q1 & (q2 | q3)),
        "set": len(q2), "set_to_cur": len(q2 & q3),
        "procset": len(q2p), "procset_to_run": len(q2p & (q3 | q4)),
        "cur": len(q3), "cur_to_hist": len(q3 & q4),
        "chain_234": len(q2 & q3 & q4), "chain_full": len(q1 & q2 & q3 & q4),
        "judge": "있음" if judge_codes else "없음", "judge_points": len(pointed) if judge_codes else None,
        "full_chains": sorted(q1 & q2 & q3 & q4),
    }

    # F1 템플릿 그대로. 지침 4.2: 템플릿 그대로 판정을 받은 서브모델은 흐름표 ⑤(어느 운전 항목을 받는가)로
    # 정당성을 입증한다. 그래서 값이 운전 항목(OD·TS 자체 항목) 이름을 가리키면 '미흡'이 아니라 '확인 필요'로 둔다.
    tmpl, tmpl_linked = [], []
    for s in subs:
        c = codes[s.id_short]
        if c in BASIC:
            continue
        n_own = sum(1 for x in own if x["sm"] == s.id_short)
        if n_own:
            continue
        refs = sorted({nm for x in L if x["sm"] == s.id_short and x["value"] for nm in op_names
                       if re.search(r"(?<![A-Za-z0-9])" + re.escape(nm) + r"(?![A-Za-z0-9])", x["value"])})
        if refs:
            tmpl_linked.append(f"{s.id_short} ({c}): 값이 운전 항목 {len(refs)}개를 가리킴 ({', '.join(refs)})")
        else:
            tmpl.append(f"{s.id_short} ({c}): 장비 고유 항목 0개, 운전 항목을 가리키는 값도 없음")
    add("F1", "미흡", "템플릿 그대로인 추가 서브모델",
        "장비 고유 항목을 넣거나, 어느 운전 항목을 받아 무엇을 판단하는지 값에 항목 이름으로 적고 흐름표 ⑤ 칸으로 입증. 안 되면 서브모델 교체",
        tmpl)
    add("F1b", "확인 필요", "템플릿 그대로이지만 운전 항목과 연결된 추가 서브모델",
        "흐름표 ⑤ 칸과 '왜 관리하는가'로 정당성을 설명 (구조가 고정된 공식 템플릿은 값으로 연결)",
        tmpl_linked)
    # F2 완전 사슬
    chains = flow["chain_full"]
    if chains == 0:
        add("F2", "미흡", "기준→설정→현황→이력이 끝까지 이어진 물리량 없음",
            "주요 물리량 3개 이상을 TD, PP, OD, TS에 같은 물리량 이름으로 잇기", ["완전 사슬 0개"])
    elif chains < 3:
        add("F2", "확인 필요", f"완전 사슬 {chains}개 (3개 이상 권장)",
            "주요 물리량 3개 이상을 끝까지 잇기", [f"이어진 물리량: {', '.join(flow['full_chains'])}"])
    else:
        add("F2", "확인 필요", "완전 사슬", "", [])
    # F3 판단 서브모델이 운전 항목을 가리키는가
    if not judge_codes:
        add("F3", "확인 필요", "판단 서브모델(예지보전·KPI) 없음",
            "이 장비에서 기록한 값으로 무엇을 판단할지 정하고, 맞는 서브모델을 검토", ["판단 서브모델 없음"])
    elif not pointed:
        add("F3", "미흡", "예지보전·KPI가 운전 항목을 하나도 가리키지 않음",
            "어느 현황·이력 항목을 입력으로 쓰는지 값(예: ConditionName)에 항목 이름으로 적기",
            [f"{', '.join(sorted(set(judge_codes)))}에서 OD·TS 항목 이름을 가리키는 값 0개"])
    else:
        add("F3", "미흡", "예지보전·KPI가 운전 항목을 하나도 가리키지 않음", "", [])
    # F4 설정에 현황 짝 없음 (제품·자재 영역은 F6에서 따로)
    def names_of(code, qty, area_ok=None):
        return sorted({x["idShort"] for x in own if x["code"] == code and x["qty"] == qty
                       and (area_ok is None or x["area"] in area_ok)})
    # 정의(설명)에 이유가 적힌 항목은 따로 보인다(지침 6.2: 짝을 만들거나 확인할 필요가 없는 이유를 적기).
    def desc(x):
        dsc = getattr(x["el"], "description", None)
        return " ".join(str(v) for v in dsc.values()) if dsc else ""
    def has_reason(code, qty, area_ok, pat):
        xs = [x for x in own if x["code"] == code and x["qty"] == qty and (area_ok is None or x["area"] in area_ok)]
        return bool(xs) and all(re.search(pat, desc(x)) for x in xs)
    NO_PAIR = r"짝 불필요|측정하지 않음|현황 항목을 두지 않음|no actual value needed"
    unpaired = sorted(q2set - q3)
    f4 = [q for q in unpaired if not has_reason("PP", q, {"공정 설정", "자원", "기타"}, NO_PAIR)]
    f4r = [q for q in unpaired if q not in f4]
    add("F4", "확인 필요", "설정 항목에 현황(OD) 짝 없음",
        "현황 항목을 만들거나, 확인할 필요가 없는 이유를 정의에 적기 (예: 작업 전 한 번 넣는 레시피 번호)",
        [", ".join(names_of("PP", q, {"공정 설정", "자원", "기타"})) for q in f4],
        f"설정 물리량 {len(q2set)}종 중 짝 없음 {len(unpaired)}종, 그중 이유 적힘 {len(f4r)}종")
    add("F4r", "참고", "설정 항목에 현황 짝 없음 (정의에 이유 적힘)", "적힌 이유가 맞는지 담당자가 확인",
        [", ".join(names_of("PP", q, {"공정 설정", "자원", "기타"})) for q in f4r])
    add("F5", "확인 필요", "현황 항목에 이력(TS) 없음",
        "Time Series 기록 대상으로 넣거나, 기록하지 않는 이유를 적기",
        [", ".join(names_of("OD", q)) for q in sorted(q3 - q4)],
        f"현황 물리량 {len(q3)}종 중 이력 없음 {len(q3 - q4)}종")
    # 정의에 영향받는 설정값(…Setpoint 등 같은 모델의 PP 항목 이름 또는 '영향')이 적혔는지
    pp_names = {x["idShort"] for x in own if x["code"] == "PP"}
    def explains(x):
        t = desc(x)
        return "영향" in t or any(re.search(r"(?<![A-Za-z0-9])" + re.escape(n) + r"(?![A-Za-z0-9])", t)
                                 for n in pp_names if n != x["idShort"])
    pmx = [x for x in own if x["code"] == "PP" and x["area"] in ("제품", "투입물")]
    pm = sorted({(x["area"], x["idShort"]) for x in pmx if not explains(x)})
    pmr = sorted({(x["area"], x["idShort"]) for x in pmx if explains(x)})
    add("F6", "확인 필요", "Process Parameters의 제품·자재 항목",
        "이 자재·제품 조건이 어느 장비 설정값을 바꾸는지 정의에 한 줄씩 설명 (공고는 제품·공정 대상 서브모델을 제외함)",
        [f"{a}: {n}" for a, n in pm])
    add("F6r", "참고", "Process Parameters의 제품·자재 항목 (영향 설정값 적힘)", "적힌 설명이 맞는지 담당자가 확인",
        [f"{a}: {n}" for a, n in pmr])

    # ---- 정리 대상 ----
    unused = [u for u in unused_cds(store) if u[0] not in set(keep_cds)]
    add("C1", "정리 대상", "쓰이지 않는 ConceptDescription",
        "원래 넣으려던 항목이면 넣고, 아니면 정의를 지우기", [f"{i} ({n})" for i, n in unused])

    # ---- 형식 ----
    if aasx_path:
        fn = os.path.basename(aasx_path)
        add("N0", "형식 수정", "AASX 파일명 규칙(영문모델명_v0.0.0.aasx)",
            "한글, _AAS_, 대문자 V, 날짜 접미 없이 영문모델명_v0.0.0.aasx 하나로",
            [] if FILE_NAME_RE.match(fn) else [fn])
    um = [f"{x['code']} {x['path']} = \"{x['value']}\"" for x in L
          if x["kind"] == "Property" and x["str"] and x["value"]
          and UNIT_IN_VALUE_RE.match(x["value"].strip()) and not ISO_DATE_RE.match(x["value"].strip())]
    add("V1", "형식 수정", "값에 단위가 섞인 항목",
        "값은 숫자만 두고 자료형을 숫자형으로, 단위는 정의(ConceptDescription)에 적기. 여러 값이면 항목을 나누기", um)
    ex = []
    for x in L:
        if x["value"] == "" and x["kind"] in ("Property", "MultiLanguageProperty", "Range", "File",
                                              "ReferenceElement", "Blob"):
            opt = " (선택 항목)" if x["card"] in ("ZeroToOne", "ZeroToMany") else ""
            ex.append(f"{x['code']} {x['path']} [{x['kind']}]{opt}")
    add("V2", "형식 수정", "예시 값이 없는 항목",
        "그 장비에서 실제로 나올 법한 값을 계획서에 적고 다시 변환. 아무 값이나 넣지 말 것. 선택 항목은 빼도 됨", ex)
    ts_over = []
    for s in subs:
        if codes[s.id_short] == "TS":
            n = sum(1 for x in L if x["sm"] == s.id_short)
            if n > TS_MAX_LEAVES:
                ts_over.append(f"{s.id_short}: 끝 요소 {n}개")
    add("V3", "형식 수정", f"Time Series 레코드 과다(끝 요소 {TS_MAX_LEAVES}개 초과)",
        "참조모델에는 대표 레코드 몇 개만 두고 나머지는 첨부 파일로 분리", ts_over)

    # 이름 규칙
    pre = []
    for x in own:
        if not x["num"] or not x["qty"]:
            continue
        w = words(x["idShort"])
        if w and w[0] in ("measured", "current", "actual") and x["code"] in ("OD", "TS"):
            pre.append(f"{x['code']} {x['idShort']} → 물리량 뒤에 Actual (예: {_camel(x['qty'])}Actual)")
        elif w and w[0] in ("set", "target"):
            pre.append(f"{x['code']} {x['idShort']} → 물리량 뒤에 Setpoint (예: {_camel(x['qty'])}Setpoint)")
        elif w and w[-1] == "target":
            pre.append(f"{x['code']} {x['idShort']} → 뒤의 Target 대신 Setpoint")
    add("N1", "형식 수정", "이름 규칙(물리량 + 뒤에 붙는 역할 표기)",
        "현황 Actual, 설정 Setpoint, 사양 Max·Min·Rated·Range를 물리량 뒤에 붙이기. 앞에 붙이는 Measured·Current 쓰지 않기", pre)
    cm = []
    for x in own:
        if x["code"] not in ("OD", "TS"):
            continue
        for std, pat in COMMON_NAMES:
            if x["idShort"] != std and pat.match(x["idShort"]):
                cm.append(f"{x['code']} {x['idShort']} → {std}")
    add("N2", "형식 수정", "공통 항목 이름",
        "공통 항목은 공통 이름(DeviceRunState, PowerConsumptionActual, CumulativeOperatingHours, EmergencyStopStatus). "
        "장비 이름을 붙인 별도 이름을 만들지 않기. 뜻이 다르면 이유를 적기", sorted(set(cm)))
    # 같은 값은 같은 이름: OD↔TS 같은 물리량인데 이름 또는 semanticId가 다름
    same = []
    od = {}
    for x in own:
        if x["code"] == "OD" and x["qty"]:
            od.setdefault(x["qty"], {}).setdefault(x["idShort"], x["sid"])
    for x in own:
        if x["code"] != "TS" or not x["qty"] or x["qty"] not in od:
            continue
        for oname, osid in od[x["qty"]].items():
            if oname != x["idShort"] or osid != x["sid"]:
                what = "이름" if oname != x["idShort"] else "semanticId"
                same.append(f"OD {oname} ↔ TS {x['idShort']} ({what} 다름)")
    # 한 모델 안에서 대소문자만 다른 이름, 같은 물리량·같은 역할인데 이름이 다른 것
    by_low = {}
    for x in own:
        by_low.setdefault(x["idShort"].lower(), set()).add(x["idShort"])
    for v in by_low.values():
        if len(v) > 1:
            same.append("대소문자만 다름: " + ", ".join(sorted(v)))
    by_qr = {}
    for x in own:
        if x["qty"] and x["code"] in ("TD", "PP", "OD"):
            by_qr.setdefault((x["code"], x["qty"], tuple(sorted(set(x["roles"])))), set()).add(x["idShort"])
    for (c, q, r), v in by_qr.items():
        if len(v) > 1 and len({n.lower() for n in v}) > 1:
            same.append(f"{c} 같은 물리량·같은 역할에 이름 여러 개: " + ", ".join(sorted(v)))
    add("N3", "형식 수정", "같은 값인데 이름이나 semanticId가 다름",
        "현황(OD)과 이력(TS)의 같은 값은 이름과 semanticId를 같게. 한 모델 안에서 한 가지 이름만 쓰기", sorted(set(same)))

    # 계획서 템플릿 버전·발행일
    if mapping:
        pv = []
        for s in mapping.get("submodels", []):
            d = s.get("dev") or {}
            if d.get("template") != "IDTA":
                continue
            miss = [k for k, lab in (("version", "버전"), ("issued", "발행일")) if not d.get(k)]
            if miss:
                pv.append(f"{s.get('idShort')}: {', '.join({'version': '버전', 'issued': '발행일'}[k] for k in miss)} 없음")
        add("V4", "형식 수정", "계획서의 IDTA 템플릿 버전·발행일",
            "계획서 2.3 개발 방법에 '버전: Ver.x.y.z / 발행일: YYYY-MM-DD' 형식으로 적기", pv)

    # 참고: 표준 사전 검토 대상
    gq = sorted({f"{x['code']} {x['idShort']}" for x in own if x["code"] in ("TD", "OD", "PP")
                 and x["num"] and x["qty"] and x["qty"].split()[-1] in GENERAL_QTY})
    add("S1", "참고", "표준 사전을 먼저 찾아볼 일반 물리량(자체 정의)",
        "IDTA, ECLASS, IEC CDD에 맞는 항목이 있으면 그것을 쓰기. 코드는 사전에서 찾은 것만 쓰고 지어내지 않기", gq)

    items = [i for i in items if i["count"] > 0]
    counts = {v: sum(1 for i in items if i["verdict"] == v) for v in VERDICTS}
    res = {"counts": counts, "flow": flow, "items": items,
           "flow_table": flow_table(own, pointed, judge_codes)}
    if max_list:
        for i in res["items"]:
            i["entries"] = i["entries"][:max_list]
    return res


def _camel(q):
    return "".join(w[:1].upper() + w[1:] for w in (q or "").split())


def unused_cds(store):
    """어떤 요소도 참조하지 않는 ConceptDescription [(id, idShort)].
    참조: 요소·서브모델 semanticId, 보조 semanticId, SML 원소 semanticId, qualifier semanticId, valueId,
    CD의 isCaseOf·valueList valueId."""
    used = set()
    def addref(ref):
        if ref is not None and getattr(ref, "key", None):
            used.add(ref.key[0].value)
    def rec(el):
        addref(getattr(el, "semantic_id", None))
        for r in (getattr(el, "supplemental_semantic_id", None) or []):
            addref(r)
        for q in (getattr(el, "qualifier", None) or []):
            addref(getattr(q, "semantic_id", None)); addref(getattr(q, "value_id", None))
        addref(getattr(el, "value_id", None))
        if isinstance(el, m.SubmodelElementList):
            addref(el.semantic_id_list_element)
        for k in _kids(el):
            rec(k)
    for sm in [o for o in store if isinstance(o, m.Submodel)]:
        rec(sm)
        for e in sm.submodel_element:
            rec(e)
    cds = [o for o in store if isinstance(o, m.ConceptDescription)]
    for cd in cds:
        for r in (cd.is_case_of or []):
            addref(r)
        for eds in (cd.embedded_data_specifications or []):
            c = eds.data_specification_content
            vl = getattr(c, "value_list", None)
            for p in (vl or []):
                addref(getattr(p, "value_id", None))
    return [(cd.id, cd.id_short) for cd in cds if cd.id not in used]


def flow_table(own, pointed, judge_codes):
    """제출 양식 '장비별 흐름표' 초안: 두 자리 이상에 나오는 물리량. 칸이 비면 비운 이유를 담당자가 적는다."""
    by = {}
    for x in own:
        if not x["qty"] or x["code"] not in ("TD", "PP", "OD", "TS"):
            continue
        by.setdefault(x["qty"], {}).setdefault(x["code"], set()).add(x["idShort"])
    rows = []
    for q, d in by.items():
        if len(d) < 2:
            continue
        ops = d.get("OD", set()) | d.get("TS", set())
        judge = sorted(ops & pointed)
        rows.append({"qty": q,
                     "TD": ", ".join(sorted(d.get("TD", []))), "PP": ", ".join(sorted(d.get("PP", []))),
                     "OD": ", ".join(sorted(d.get("OD", []))), "TS": ", ".join(sorted(d.get("TS", []))),
                     "judge": (", ".join(judge) + "을(를) 판단 서브모델이 가리킴") if judge else "",
                     "n": len(d) + (1 if judge else 0)})
    rows.sort(key=lambda r: (-r["n"], r["qty"]))
    return rows


# ---------------- 리포트 ----------------
def report_lines(res, list_limit=30):
    f = res["flow"]
    L = ["", "## 지침 점검 (참조모델 점검 결과와 수정 지침 2026-11-17 기준)", "",
         "게이트 판정과 별개입니다. 판정 방법은 점검 대장과 같으며 이름 규칙으로 세므로 틀릴 수 있습니다. "
         "틀렸다고 보면 근거를 적어 이견으로 보고하세요.", "",
         "| 판정 | 건수 |", "|---|---|"]
    for v in VERDICTS:
        L.append(f"| {v} | {res['counts'].get(v, 0)} |")
    L += ["", "### 쓰임새 흐름 (자체 정의 항목, 서브모델마다 같은 물리량은 1번)", "",
          "| 구간 | 짝 있음 / 앞 단계 |", "|---|---|",
          f"| ① 기준 → 운전(②·③) | {f['spec_to_run']} / {f['spec']} |",
          f"| ② 설정 → ③ 현황 | {f['set_to_cur']} / {f['set']} |",
          f"| ② 중 공정 설정 영역 → ③·④ | {f['procset_to_run']} / {f['procset']} |",
          f"| ③ 현황 → ④ 이력 | {f['cur_to_hist']} / {f['cur']} |",
          f"| ②→③→④ 이어진 사슬 | {f['chain_234']} |",
          f"| ①→②→③→④ 완전 사슬 | {f['chain_full']} |",
          f"| ⑤ 판단 서브모델이 가리키는 운전 항목 | {f['judge_points'] if f['judge'] == '있음' else '판단 서브모델 없음'} |", ""]
    for v in VERDICTS:
        its = [i for i in res["items"] if i["verdict"] == v]
        if not its:
            continue
        L.append(f"### {v}")
        for i in its:
            L.append(f"\n**{i['title']}** ({i['count']}건)" + (f" · {i['detail']}" if i["detail"] else ""))
            if i["todo"]:
                L.append(f"- 할 일: {i['todo']}")
            for e in i["entries"][:list_limit]:
                L.append(f"  - {e}")
            if i["count"] > list_limit:
                L.append(f"  - 외 {i['count'] - list_limit}건 (전체 목록은 _validation.json)")
        L.append("")
    rows = res["flow_table"]
    L += ["### 장비별 흐름표 초안 (제출 양식)", "",
          "두 자리 이상에 나오는 물리량만 자동으로 채웠습니다. ⑤ 판단과 '왜 관리하는가'는 담당자가 장비 자료를 근거로 적고, "
          "빈 칸은 비운 이유를 적습니다. 주요 물리량 5개 이상을 제출합니다.", ""]
    if rows:
        L += ["| 물리량 | ① 기준 (TD) | ② 설정 (PP) | ③ 현황 (OD) | ④ 이력 (TS) | ⑤ 판단 | 왜 관리하는가 |",
              "|---|---|---|---|---|---|---|"]
        for r in rows:
            L.append(f"| {r['qty']} | {r['TD']} | {r['PP']} | {r['OD']} | {r['TS']} | {r['judge']} | |")
    else:
        L.append("두 자리 이상에 나오는 물리량이 없습니다.")
    return L


def strip_internal(res):
    """JSON 저장용(요소 객체 제외)."""
    return json.loads(json.dumps(res, ensure_ascii=False, default=str))


if __name__ == "__main__":
    import sys
    from basyx.aas.adapter.aasx import AASXReader, DictSupplementaryFileContainer
    if len(sys.argv) < 2:
        sys.exit("사용: python guideline_check.py <모델.aasx>")
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    st, fs = m.DictObjectStore(), DictSupplementaryFileContainer()
    with AASXReader(sys.argv[1]) as r:
        r.read_into(object_store=st, file_store=fs)
    try:                                   # 생성기와 같은 예외(선제검토 #77의 같은 idShort 원본 CD)
        from generate_aasx import official_no_cd
        keep = {a for g in official_no_cd().values() for a in g[2]}
    except Exception:
        keep = set()
    res = analyze(st, sys.argv[1], keep_cds=keep)
    print("\n".join(report_lines(res)))
    print("\n(계획서 없이 AASX만 점검했으므로 '계획서의 IDTA 템플릿 버전·발행일'은 보지 않았습니다.)")
