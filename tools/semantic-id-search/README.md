# 시맨틱ID 검색 효율성 개선 도구

Windows PC에서 ECLASS 사전을 검색하고 후보의 정의와 적용 조건을 비교하여 IRDI를 선정하는 도구입니다. 단일·엑셀·음성·문장 입력과 AASX에서 읽어 온 항목의 일괄 검색을 지원합니다.

**버전 1.0 · 배포 갱신 2026-11-30 · EXE 빌드 2026-11-07 · Windows 64비트 시험 배포**

## 다운로드

처음 설치할 때 아래 설치용 파일 6개를 같은 폴더에 저장하고 `Install-SemanticFinder.cmd`를 실행합니다. 설치 후 `SemanticFinder-1.0-20261130` 폴더의 **SemanticFinder.exe**를 실행합니다.

| 구분 | 다운로드 | 내용 |
|---|---|---|
| 설치 1/6 | [실행 패키지](https://github.com/HYU-AAS/aas-portal-site/releases/download/semantic-finder-v1.0/SemanticFinder-1.0-windows.zip) | EXE, 언어 모델 실행 도구, 도움말, 예제, 라이선스 |
| 설치 2/6 | [언어 모델 1/2](https://github.com/HYU-AAS/aas-portal-site/releases/download/semantic-finder-v1.0/SemanticFinder-1.0-model.part1) | Qwen3 4B Q4_K_M 분할 파일 |
| 설치 3/6 | [언어 모델 2/2](https://github.com/HYU-AAS/aas-portal-site/releases/download/semantic-finder-v1.0/SemanticFinder-1.0-model.part2) | 위 파일과 함께 준비 |
| 설치 4/6 | [음성 인식 패키지](https://github.com/HYU-AAS/aas-portal-site/releases/download/semantic-finder-v1.0/SemanticFinder-1.0-speech.zip) | Whisper large-v3-turbo Q5_0 모델과 whisper.cpp 실행 도구 |
| 설치 5/6 | [설치 실행 파일](https://github.com/HYU-AAS/aas-portal-site/releases/download/semantic-finder-v1.0/Install-SemanticFinder.cmd) | 더블클릭하여 설치 |
| 설치 6/6 | [설치 스크립트](https://github.com/HYU-AAS/aas-portal-site/releases/download/semantic-finder-v1.0/Install-SemanticFinder.ps1) | 파일 검증, 압축 해제, 언어 모델 결합 |
| 사전 | [ECLASS 16.0 사전](https://github.com/HYU-AAS/aas-portal-site/releases/download/semantic-finder-v1.0/ECLASS-16.0-dictionaries.zip) | ADVANCED XML, ASSET XML, BASIC CSV |
| 확인용 | [SHA-256 목록](https://github.com/HYU-AAS/aas-portal-site/releases/download/semantic-finder-v1.0/SHA256SUMS.txt) | 배포 파일 검증값 |
| 개발용 | [도구 소스 ZIP](https://github.com/HYU-AAS/aas-portal-site/releases/download/semantic-finder-v1.0/SemanticFinder-1.0-source.zip) | 최신 코드, 의존성 목록, 빌드 설정, 회귀 검사 |

| 자료 | 링크 |
|---|---|
| 발표자료 | [편집 가능한 최신 PPT 다운로드](https://github.com/HYU-AAS/aas-portal-site/raw/refs/heads/main/tools/semantic-id-search/시맨틱ID_검색_효율성_개선도구.pptx) |
| 도움말 | [도움말.html](도움말.html) |
| 엑셀 입력 예제 | [검색항목_예제.xlsx](검색항목_예제.xlsx) |
| 변경 내역 | [CHANGELOG.md](CHANGELOG.md) |
| 전체 배포 파일 | [버전 1.0 배포 페이지](https://github.com/HYU-AAS/aas-portal-site/releases/tag/semantic-finder-v1.0) |

최초 다운로드와 설치를 마친 뒤 검색·음성 인식·참고 번역·파일 변경은 사용자 PC에서 처리합니다. Python 설치나 API 키는 필요하지 않습니다. 설치된 EXE와 models 폴더를 함께 보관하세요.

## 사전 연결

1. 사전 ZIP을 원하는 위치에 압축 해제합니다. 보유한 지원 형식의 사전도 연결할 수 있습니다.
2. 앱의 가져올 자료 종류에서 **전체 통합**을 선택합니다.
3. **사전 폴더 연결**에서 ADVANCED·ASSET·BASIC 자료를 함께 담은 상위 폴더를 지정합니다.
4. 현재 검색 사전에 실제 연결한 자료 종류가 표시되는지 확인합니다. 최초 색인 준비에는 시간이 걸릴 수 있습니다.

폴더 위치와 이름은 자유롭게 지정할 수 있습니다.

```text
원하는 저장 위치/
├─ SemanticFinder-1.0-20261130/
│  ├─ SemanticFinder.exe
│  ├─ 도움말.html
│  └─ models/
│     ├─ qwen-ko/       # 언어 모델과 llama.cpp
│     └─ speech/        # 음성 모델과 whisper.cpp
└─ dictionaries/       # 원하는 사전 폴더 이름 사용 가능
   ├─ ADVANCED 자료/
   ├─ ASSET 자료/
   └─ BASIC 자료/
```

## 사용 흐름

| 작업 | 순서 |
|---|---|
| 단일 검색 | 항목명·전체 IRDI 입력, 필요 시 ECLASS 장비 분류와 명시 단위 선택, 후보 정의 비교 |
| 엑셀 일괄 검색 | 예제 양식에 항목명 입력, 파일 불러오기, 조건 확인, 후보 검색과 검토 자료 저장 |
| 음성·문장 검색 | 녹음 종료 또는 WAV 불러오기, 인식 문장과 자동 추출 항목 확인, 일괄 검색 |
| AASX 항목 검색 | AASX 불러오기, 검색할 항목 체크, 기존 정보로 검색, 후보 검토·확정 |
| 확정 이력 | 후보 선택, 검토자·선정 근거 기록, 확정, 원하는 이력 체크 |
| 파일 반영 | 체크한 확정 결과와 대상 AASX 연결, 변경 규칙과 적용 위치 확인, AASX 또는 JSON 저장 |
| 계획서 비교·검증 | 문서 선택, 추출 항목·기존 ID 대조, 독립 검색 비교, 검토 결과 HTML·Excel 내보내기 |

AASX에서 시작한 검색은 원본 파일과 서브모델·요소 경로를 보관하여 확정 결과를 원래 위치에 적용합니다. AASX 출력은 모델과 첨부파일을 보존하고, JSON 출력은 내부 첨부파일의 File 요소를 Blob으로 변환해 내용을 담습니다. 외부 URL의 파일은 다운로드하지 않습니다. 변환할 수 없는 구조나 연결 정보는 저장 전 검사에서 확인합니다.

단위는 발화·입력·사전에서 확인한 정보를 구분합니다. 비어 있는 단위를 임의로 채우거나 값의 단위를 자동 환산하지 않습니다. 단위가 다르면 **입력 단위와 사전 단위 차이 확인 필요**를 표시합니다. 단위 선택은 물리량·단위 표와 출처 안내를 함께 제공합니다.

ECLASS 속성·제품 분류·구조 클래스는 입력에 따라 함께 검색합니다. 클래스는 조회·IRDI 복사를 지원하고, 확정 이력과 파일 반영은 속성에 적용합니다. 한국어 정의와 분류명은 참고 번역으로 표시합니다. 음성 인식 문장과 후보 정의를 확인한 뒤 최종 IRDI를 선정하세요.

## 기존 사용자 업데이트

1. 기존 앱을 종료합니다. 기존 사전·사용자 데이터 폴더는 보관합니다.
2. 설치용 파일 6개를 준비합니다. 기존 언어 모델 분할 파일과 사전은 SHA-256이 같으면 재사용할 수 있습니다.
3. 새 폴더에 설치합니다. 기본 사용자 데이터 위치를 사용하던 PC는 기존 데이터 위치를 계속 사용합니다.
4. 기존 EXE 옆에 `local-data.json`이 있으면, 이전 설치 경로를 지정하여 그 데이터 위치를 이어받을 수 있습니다. PowerShell에서 다음과 같이 실행합니다.

```powershell
.\Install-SemanticFinder.ps1 -PreviousInstallation 'D:\이전설치폴더'
```

사용할 기존 데이터 폴더를 직접 지정하려면 `-DataDirectory 'D:\기존데이터폴더'`를 사용합니다. 경로는 실제 사용자 폴더로 지정하세요. 설치 스크립트는 이전 데이터 파일을 수정하지 않고 새 설치 폴더의 설정으로 해당 위치를 연결합니다.

기본 저장 위치는 `%LOCALAPPDATA%\SemanticIDStudio`입니다. 도움말의 저장 위치에서 현재 위치를 확인할 수 있습니다. 개인 DB·처리 결과·확정 이력은 배포 파일에 포함하지 않습니다.

## 개발용 실행

Windows x64와 Python 3.12를 기준으로 구성했습니다. 소스 ZIP을 풀고 `python -m pip install -r requirements.txt`로 의존성을 설치합니다. 설치한 앱의 `models` 폴더를 소스 옆에 준비한 뒤 `python run_app.py`로 실행합니다. EXE 빌드는 PyInstaller 설치 후 `pyinstaller SemanticFinder_v1.0.spec`으로 수행합니다. 회귀 검사는 `python -m unittest discover -s tests -p "test_*.py"`로 실행할 수 있습니다.

## 제공 자료와 이용 조건

ECLASS 사전의 권리와 적용되는 이용 조건은 원문 안내를 따릅니다. 제공 사전은 ECLASS 16.0 ADVANCED XML·ASSET XML·BASIC CSV입니다. 모델 출처와 라이선스는 models의 각 모델 폴더, 그 밖의 구성요소는 licenses에 함께 제공합니다.

후보 순위와 번역은 검토 보조 정보이며, 정의·대상·사용 목적을 대조한 뒤 사용자가 확정합니다. Windows 시험 빌드의 코드 서명은 제공하지 않습니다. 계획서 추출과 자동 연결·파일 변환은 문서 구조와 모델 형식에 따라 추가 확인이 필요할 수 있습니다.

[저장소의 도구 목록으로 이동](../../README.md#도구)
