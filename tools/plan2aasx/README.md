# plan2aasx

장비개발계획서(AAS 참조모델 개발계획서 양식, `.hwp`/`.hwpx`)를 읽어 **표준 AASX 패키지**와 **사전 검증 리포트**를 자동으로 만드는 변환기입니다.
모든 단계가 규칙 기반 코드로 동작하며, 같은 입력이면 같은 결과를 냅니다.

```
계획서(.hwp/.hwpx) → 매핑표(mapping.json) → AAS 참조모델(.aasx/.json/.xml) → 검증 리포트(.md/.json)
```

현재 버전: **1.2.2** (2026-11-23)

## 주요 기능

- **계획서 파싱:** 계획서의 장비 정보와 서브모델별 프로퍼티 표(idShort, 자료형, 단위, semanticId, 설명)를 읽어 매핑표로 만듭니다.
- **AASX 생성:** Eclipse BaSyx Python SDK로 AAS 3.0 메타모델에 맞는 `.aasx`, `.json`, `.xml`을 함께 씁니다.
- **IDTA 공식 템플릿 우선:** Digital Nameplate, Technical Data, Handover Documentation, Functional Safety, Predictive Maintenance, Time Series, Process Parameters는 IDTA 공식 템플릿의 구조, semanticId, ConceptDescription을 원문 그대로 씁니다.
- **공통 서브모델 자동 채움:** 계획서에 프로퍼티 표가 없는 Nameplate, HandoverDocumentation은 공식 템플릿 요소로 채웁니다.
- **사전 검증:** 생성한 AASX를 다시 읽어 14개 규칙(Critical, Major, Minor)으로 점검하고, Critical이 0이면 게이트 PASS로 판정합니다.
- **지침 점검 (1.2):** 2026-11-17 점검 결과와 수정 지침의 공통 규칙(쓰임새 흐름, 이름 규칙, 형식)으로 점검하고, 제출 양식인 장비별 흐름표 초안을 만듭니다. 게이트와 별개입니다.
- **파일명 규칙 (1.2):** 결과 파일을 `영문모델명_v0.0.0.aasx`로 씁니다.
- **실행 기록:** 도구 버전, 입력 파일, 결과 요약을 로그 JSON으로 남깁니다.
- **두 가지 실행 방식:** 창 프로그램(`plan2aasx.exe`, 파이썬 설치 불필요)과 명령줄(`python run.py`)을 모두 지원합니다.

## 요구사항

- Windows 10/11
- 한컴 오피스: `.hwp` 입력을 `.hwpx`로 바꿀 때만 필요합니다. 한컴이 없으면 계획서를 한컴에서 `.hwpx`로 저장해서 넣으면 됩니다.
- 소스로 실행할 때: Python 3.10 이상

```
pip install basyx-python-sdk==2.0.1 lxml
```

> basyx-python-sdk는 버전에 따라 API가 달라서 2.0.1로 고정합니다.

## 사용법

### 1. 실행 파일

실행 파일은 [Releases](https://github.com/HYU-AAS/aas-portal-site/releases/tag/plan2aasx-v1.2.2)에서 받습니다. `plan2aasx_Setup.exe`는 설치형, `plan2aasx.exe`는 설치 없이 바로 실행하는 단일 파일입니다.

1. `plan2aasx.exe`를 더블클릭합니다.
2. 파일 선택 창에서 계획서를 고릅니다.
3. 변환이 끝나면 완료 창에 결과 폴더와 게이트 판정이 나옵니다.

`plan2aasx.exe "계획서.hwp"`처럼 경로를 주면 창이 열리면서 경로가 미리 채워집니다. 변환은 창에서 실행합니다.

### 2. 명령줄 (소스)

```
python run.py <계획서.hwp|.hwpx> [출력폴더] [장비이미지] [--ver 0.0.1]
```

출력 폴더를 생략하면 계획서 옆에 `<계획서 이름>_AAS` 폴더를 만듭니다. 모델 버전은 `--ver`(창에서는 "모델 버전" 칸)로 정하며 기본은 0.0.1입니다.

단계별로 따로 돌릴 수도 있습니다.

```
python parse_plan.py <계획서.hwpx> mapping.json     # 계획서 → 매핑표
python generate_aasx.py mapping.json out           # 매핑표 → AASX (out 폴더)
python validate_aasx.py out/<영문모델명>_v0.0.1.aasx  # AASX → 검증 리포트
python guideline_check.py <모델.aasx>              # 이미 있는 AASX의 지침 점검만
```

## 출력 파일

| 파일 | 설명 |
|---|---|
| `mapping.json` | 계획서에서 읽어 낸 중간 매핑표입니다. 결과가 이상할 때 프로그램이 계획서를 어떻게 읽었는지 확인하는 용도입니다. |
| `<영문모델명>_v0.0.1.aasx`, `.json`, `.xml` | 생성된 AAS 참조모델. 영문모델명은 계획서 장비명의 영문 표기(예: `ShipWeldingRobot`)이며, 영문 장비명이 없으면 `Equipment`가 되고 검토 필요로 표시합니다 |
| `<영문모델명>_v0.0.1_validation.md`, `.json` | 사전 검증 리포트 (Critical, Major, Minor, 게이트), 지침 점검, 흐름표 초안 |
| `<장비명>_<담당자>_log.json` | 실행 로그 (도구 버전, 입력, 결과) |

고칠 내용이 있으면 출력 파일이나 `mapping.json`을 직접 고치지 말고, **계획서를 고친 뒤 다시 변환**합니다.

### 계획서 옆에 두면 함께 넣는 파일

파일 이름으로 찾으며, 계획서 옆 파일이 항상 우선합니다.

| 파일 이름 | 들어가는 곳 | 없을 때 |
|---|---|---|
| `장비이미지.png` (또는 `productimage.*`) | 썸네일, TechnicalData ProductImages | 비워 두고 검토 필요(NEEDS_REVIEW)로 표시 |
| `인증마크.*` (또는 `marking_example.*`) | Nameplate Markings의 MarkingFile | 공통 예시 파일 `templates/defaults/marking_example.png` |
| `운영매뉴얼.*` (또는 `operation_manual_example.*`) | HandoverDocumentation DigitalFiles | 공통 예시 파일 `templates/defaults/operation_manual_example.pdf` |

공통 예시 파일에는 장비 이름이 없고 "예시, 실제 인증이나 매뉴얼 아님"이라고 적혀 있습니다. 실제 파일이 생기면 계획서 옆에 두고 다시 변환하세요.

## 검증 규칙

| 등급 | 규칙 |
|---|---|
| Critical | C1 AASX 다시 읽기(round-trip), C2 `assetKind=Type`, C3 Submodel `kind=Template`, C4 요소 semanticId에 맞는 ConceptDescription 존재 |
| Major | M1 CD 영문 정의, M2 측정형 CD 단위, M3 서브모델 semanticId (표준은 IDTA, 자체는 smart-factory.kr), M4 SML 원소 idShort 없음, M5 같은 부모 아래 idShort 유일, M6 공식 템플릿 CD가 배포 원본과 같음, M7 File 경로의 실제 파일이 패키지에 있음 |
| Minor | m1 공개 IRI에 장비 고유 id 없음, m2 서브모델 6종 이상, m3 필수 File 값 |

> 이 리포트는 **사전 점검**입니다. 최종 제출 전에 KOSMO, IDTA 검증기로 한 번 더 확인하세요.

## 지침 점검

리포트의 "지침 점검" 칸에 나오며 게이트 판정과 별개입니다. 장비 종류와 상관없이 같은 규칙을 씁니다.

| 판정 | 점검 |
|---|---|
| 미흡 | 장비 고유 항목이 0개이고 운전 항목도 가리키지 않는 추가 서브모델(템플릿 그대로), 기준→설정→현황→이력 완전 사슬 0개, 예지보전·KPI가 운전 항목을 하나도 가리키지 않음 |
| 확인 필요 | 템플릿 그대로이지만 값이 운전 항목을 가리키는 추가 서브모델, 완전 사슬 1~2개, 설정에 현황 짝 없음, 현황에 이력 없음, Process Parameters의 제품·자재 항목, 판단 서브모델 없음 |
| 정리 대상 | 쓰이지 않는 ConceptDescription |
| 형식 수정 | 파일명 규칙, 값에 단위 혼입, 예시 값 없음, Time Series 레코드 과다, 이름 규칙(물리량 뒤에 Actual, Setpoint, Max·Min·Rated·Range), 공통 항목 이름, OD와 TS의 같은 값인데 이름이나 semanticId가 다름, 계획서의 IDTA 템플릿 버전·발행일 |
| 참고 | 표준 사전(IDTA, ECLASS, IEC CDD)을 먼저 찾아볼 일반 물리량, 정의에 이유가 적힌 "현황 짝 없음", 정의에 영향받는 설정값이 적힌 제품·자재 항목 |

- 자리는 놓인 서브모델로 정합니다: ① 기준 TD, ② 설정 PP, ③ 현황 OD, ④ 이력 TS, ⑤ 판단 예지보전·KPI.
- 물리량은 항목 이름에서 역할 표기(Actual, Measured, Current, Setpoint, Target, Max, Min, Rated, Nominal, Range, Limit, Threshold)를 뗀 나머지입니다. 이름 규칙으로 세므로 틀릴 수 있습니다.
- 변환기는 고칠 곳을 알려 줄 뿐, 빈 칸에 값이나 항목을 지어 넣지 않습니다.

## 변환 원칙

- 요소, 값, semanticId는 **계획서에 적힌 그대로** 씁니다. 코드가 의미를 바꾸지 않습니다.
- 표준 IDTA 서브모델은 **IDTA 표준 semanticId**를 씁니다. 표준 템플릿이 없는 서브모델(예: Operational Data)만 `https://www.smart-factory.kr/ids/...` IRI로 자체 정의합니다.
- IDTA 공식 원본(`templates/official/*.json`)의 idShort, semanticId, 자료형, qualifier, ConceptDescription을 원문 그대로 씁니다. 형식 검사기를 통과시키려고 공식 값을 바꾸지 않습니다.
- 원본 템플릿 자체의 결함 가운데 메타모델로 표현할 수 없는 두 가지(같은 언어 태그 중복, CD id 중복)만 최소한으로 처리하고 그 내용을 기록합니다.
- 공식 요소의 semanticId에 맞는 CD가 원본에 없으면 CD를 새로 만들지 않고 원본대로 둡니다. 검증 C4는 이를 "원본 예외"로 표시합니다.
- 실제 파일이 없는 선택(0..1, 0..*) File 요소는 빈 자리로 두지 않고 뺍니다.
- 어떤 요소도 참조하지 않는 ConceptDescription은 넣지 않습니다. 원본 예외로 넣는 같은 idShort의 원본 CD만 남깁니다.
- 계획서의 하이퍼링크 칸은 보이는 글자만 읽습니다.
- 지수 표기 숫자(예: 1.0E-7)를 그대로 읽습니다(1.2.1에서 고침).
- KPI 서브모델 템플릿 IDTA 02066 Process Variables for Manufacturing KPIs(Ver.1.0)를 공식 템플릿으로 인식합니다. 공정 변수의 ISO 22400-2 IRI와 key·currentValue·comment의 공식 IRI, 카디널리티를 원문대로 둡니다(1.2.2).
- `PT20H`처럼 ISO 8601 기간으로 적은 값은 xs:duration이 됩니다. 같은 semanticId라도 부모에 따라 공식 자료형이 다르면 부모별 자료형을 따릅니다(1.2.2).
- 계획서에 값이 없는 공식 템플릿 요소는 `1.0` 같은 의미 없는 값 대신 공식 요소별 대표 예시값을 넣고(예: 점검 시험 주기 8,760 h), 넣은 값을 검토 필요 목록에 모두 적습니다. 제품 분류 코드는 지어내지 않습니다.

## 변환이 멈췄을 때

| 메시지 | 할 일 |
|---|---|
| 입력은 .hwp 또는 .hwpx 여야 합니다 | 한글 계획서 파일인지 확인 |
| HWP→HWPX 변환 실패(한컴 오피스 설치 필요) | 한컴 설치를 확인하거나, 계획서를 `.hwpx`로 저장해서 넣기 |
| 한글 계획서(.hwpx)를 열지 못했습니다 | 파일 손상, 또는 이름만 `.hwpx`인 다른 형식 |
| 계획서 양식의 표를 찾지 못했습니다 | 장비개발계획서 양식이 아닌 문서 |

실패해도 실행 로그(`*_log.json`)에 오류 종류와 내용이 남습니다.

## 폴더 구성

```
plan2aasx/
├─ run.py                 # 오케스트레이터 (한컴 변환 → 파싱 → 생성 → 검증)
├─ gui.py                 # 창 프로그램 (tkinter)
├─ parse_plan.py          # 계획서(HWPX) → 매핑표
├─ generate_aasx.py       # 매핑표 → AASX (BaSyx)
├─ validate_aasx.py       # AASX → 검증 리포트
├─ guideline_check.py     # 지침 점검, 흐름표 초안
├─ idta_semantics.json    # 표준 서브모델 semanticId
├─ ko_descriptions.json   # 공식 템플릿 요소의 한국어 설명
├─ plan2aasx.spec         # PyInstaller 빌드 설정
└─ templates/
   ├─ *.aasx              # IDTA 서브모델 템플릿
   ├─ official/           # IDTA 공식 템플릿 JSON (admin-shell-io/submodel-templates)
   └─ defaults/           # 공통 예시 첨부 (인증마크, 운영매뉴얼)
```

## 실행 파일 빌드

```
pip install pyinstaller
python -m PyInstaller plan2aasx.spec --noconfirm
```

`dist/plan2aasx.exe`가 만들어집니다. 콘솔 없는 창 프로그램이며, `idta_semantics.json`, `ko_descriptions.json`, `templates/`를 함께 담습니다.

## 출처와 라이선스

- `templates/`의 IDTA 서브모델 템플릿은 [admin-shell-io/submodel-templates](https://github.com/admin-shell-io/submodel-templates)에서 받은 공식 배포본이며, 원 저작권과 라이선스(CC BY 4.0)를 따릅니다.
- AAS 처리는 [Eclipse BaSyx Python SDK](https://github.com/eclipse-basyx/basyx-python-sdk) (MIT)를 사용합니다.
