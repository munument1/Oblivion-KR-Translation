> 최신 본편 설치기: [v1.2.7](https://github.com/munument1/Oblivion-KR-Translation/releases/tag/v1.2.7). 언오피셜 패치 사용자는 Nexus의 UOP 3.5.9a-KR1.19 / USIP 1.6.2-KR1.15 / UODP 27-KR1.16을 함께 사용하세요. 자세한 변경은 [v1.2.7 릴리즈 노트](release_notes_v1.2.7.md)를 참조하세요.

> **번역 데이터 주의:** `canonical_translation_v2.csv`에는 과거 초안이 혼재합니다. 신규 모드 번역 메모리로 직접 쓰지 마세요. [검수 출처 규칙](docs/translation_memory/README.md)을 따르세요.

> 모드 번역: [OOO Enhanced 6.9a-KR1.0](mods/ooo_enhanced/README.md) · [Oblivion Content Restoration Project OCRP 한국어 번역](mods/ocrp/README.md) — 한영 대조표·검증 빌더 포함. OOO 6.9a는 xEdit 원본 대비 추가 진단 0건이며 게임 실행은 미검증입니다. OCRP는 게임 내 실증 전입니다.

# Oblivion Original 한국어 번역

오리지널 Oblivion (2006) 본편과 공식 확장팩/DLC용 한국어 번역입니다. obCJK UTF-8 방식과 한글 위치명을 적용하며, 본명조·이롭게바탕체를 자동 설치합니다.

[v1.2.0 설치기](https://github.com/munument1/Oblivion-KR-Translation/releases/tag/v1.2.0)는 이슈 #8의 제보 용어집을 기준으로 본편·공식 DLC의 1,486개 번역 레코드와 장소 이름·장비·대사·일지·책의 고유명사 불일치를 수정합니다. 상세 내역은 [v1.2.0 릴리즈 노트](release_notes_v1.2.0.md)를 참고하세요. 기존 v1.1.9의 이슈 #6 교정과 런타임을 유지합니다. **언오피셜 패치 사용자는 [v1.2.0 용어 호환판](https://github.com/munument1/Oblivion-KR-Translation/releases/tag/v1.2.0-unofficial-sync)**의 UOP 3.5.9a-KR1.13 / USIP 1.6.2-KR1.10 / UODP v27-KR1.11을 별도로 적용해야 새 용어가 기존 패치에 덮어써지지 않습니다. 최초 v1.2.0 릴리즈에 동봉된 이전 버전은 이 용어 호환 수정이 빠져 있습니다.

## 설치

1. MO2를 준비하고 [xOBSE](https://www.nexusmods.com/oblivion/mods/37952)와 [obCJK](https://www.nexusmods.com/oblivion/mods/56434) **20261003 이상**을 별도로 설치합니다.
2. 제공받거나 직접 빌드한 최신 설치기 ZIP의 전체 압축을 풉니다.
3. `install.bat`을 실행하고 원본 게임의 **Data 폴더**를 지정합니다. Python은 필요하지 않습니다. 게임과 설치기는 서로 다른 드라이브에 있어도 됩니다. 예를 들어 F:\Games\Oblivion\Data 경로를 입력하거나 탐색기에서 복사한 경로를 붙여 넣으세요.
4. 생성된 `output\Oblivion_KR_Mod` 폴더를 MO2에 모드로 넣고 활성화합니다.
5. MO2 왼쪽 목록에서 obCJK보다 아래에 두고, 기존 바이트 방식 한글 패치와 시험판 번역 모드는 끕니다.
6. MO2 실행 대상에서 **Oblivion**을 선택합니다. 필요한 경우 [MO2의 xOBSE 강제 로드 안내](https://github.com/ModOrganizer2/modorganizer/wiki/Running-Oblivion-OBSE-with-MO2)를 확인합니다.

설치기는 원본 게임 Data를 읽고 별도 번역 모드 폴더를 만듭니다. 여기에 ESM/ESP, 메뉴 문자열, 수정된 `OBSE\plugins\obCJK.dll`과 `OBSE\plugins\obCJK\obCJK.ini`가 들어갑니다. 인트로·엔딩 한국어 자막 영상은 설치기와 분리해 Nexus에서 별도 배포합니다. 프로필과 세이브는 생성하거나 포함하지 않습니다.

v1.1.8 설치기에는 일부 모드의 한글 물음표와 능력치 이름 끝 글자 잘림을 수정한 **비공식 obCJK 임시 해결본 2**를 포함합니다. obCJK 원제작자는 AophMiSaki이며 공식 업데이트가 아닙니다. 생성한 번역 모드의 DLL과 INI가 기존 obCJK보다 우선하도록 두고, 이전 별도 임시 해결본 모드는 끄세요. `XOBSEStringUtf8Enable = 1`은 기본 적용됩니다. 확인된 xOBSE 22.13 빌드에서만 보정이 작동하며, Ultimate Leveling 알림·능력치 이름의 정상 표시는 게임에서 확인했습니다. 저장·재로드와 장시간 플레이는 미검증입니다. 출처와 검증 정보는 설치기 ZIP의 `obcjk_runtime`에서 확인할 수 있습니다. 수정 소스는 GitHub 저장소에서 제공합니다.

xOBSE 업데이트 뒤 일부 한글이 `?`로 표시되면 [obCJK Nexus 파일 탭](https://www.nexusmods.com/oblivion/mods/56434?tab=files)의 **Optional DLL (2026-10-29)**을 별도로 설치해 보세요. 이 DLL은 xOBSE의 CJK/UTF-8 문자열 처리 문제를 수정하기 위해 배포된 별도 xOBSE 플러그인이며, 이슈 #6의 제보자는 설치 후 증상이 해결됐다고 확인했습니다. obCJK 본체 `obCJK.dll`과 구별되는 파일이므로 MO2에서 해당 플러그인이 실제 활성화되었는지 확인하세요.

기존 설치기와 같이 문서 폴더의 `My Games\Oblivion\Oblivion.ini`를 자동으로 찾습니다. 찾은 기존 파일에서 글꼴 경로만 복원하고 최초 변경 전 파일을 백업합니다. INI 주소 입력 단계는 없습니다. INI가 없으면 새 파일을 만들지 않습니다.

MO2에서 프로필별 INI를 사용하는 경우, 해당 기존 INI의 `[Fonts]`가 아래 원본 경로인지 확인하세요. 이전 한글 패치 설정이 남아 있으면 다음 값으로 복원합니다.

```ini
[Fonts]
SFontFile_1=Data\Fonts\Kingthings_Regular.fnt
SFontFile_2=Data\Fonts\Kingthings_Shadowed.fnt
SFontFile_3=Data\Fonts\Tahoma_Bold_Small.fnt
SFontFile_4=Data\Fonts\Daedric_Font.fnt
SFontFile_5=Data\Fonts\Handwritten.fnt
```

기존과 같은 명령 실행도 지원합니다. 두 번째 인수는 기존 INI를 직접 지정할 때만 사용합니다.

```bat
install.bat "C:\Games\Steam\steamapps\common\Oblivion\Data"
```

출력 폴더가 이미 사용 중이면 덮어쓰지 않습니다. 업데이트할 때는 새 폴더에 설치기 ZIP을 풀어 실행하세요.

v1.1.3의 경갑 오역과 v1.1.4의 성소 메시지 수정 및 이전 버전의 번역·글꼴 설정도 포함합니다. 새 설치기로 번역 모드를 다시 생성해 교체하세요. 비공식 패치용 한국어 ZIP도 UOP KR1.13 / USIP KR1.10 / UODP KR1.11로 교체하세요. 기존 버전은 본편 v1.2.0의 새 명칭 일부를 예전 표기로 덮어씁니다. 플러그인 활성화 상태와 로드 순서는 유지하세요.

## 인트로·엔딩 동영상 자막

한국어 자막을 입힌 `OblivionIntro.bik`와 `OblivionOutro.bik`는 GitHub 설치기와 분리해 **Nexus에서 별도 영상 파일로 배포**합니다. 일반 설치 과정에서는 FFmpeg나 RAD Video Tools를 설치하거나 내려받지 않으며, 원본 게임 영상도 GitHub 설치기 ZIP에 포함하지 않습니다.

저장소의 `video_subtitles` 자막 소스와 `build_video_subtitles.py`는 유지합니다. 개발자가 영상을 다시 만들 때는 FFmpeg·ffprobe와 RAD Video Tools를 직접 준비한 뒤 `--video-subtitles auto` 또는 `required`를 사용할 수 있습니다. 빌더는 외부 영상 도구를 자동으로 내려받지 않습니다.

## 글꼴

- 메뉴·일반 책·대사/HUD·지도/팝업: **본명조 KR Medium**.
- 편지·손글씨 책: **이롭게바탕체 Medium**.
- MenuQue 7/8, NorthernUI 33–37: 본명조 KR Regular.
- 영문·숫자·제어문자는 원래 게임 렌더링을 사용합니다.

본명조 Regular/Medium과 이롭게바탕체를 현재 Windows 사용자에게 등록합니다. 관리자 권한은 필요하지 않습니다. OFL 원문은 설치기 ZIP의 `licenses`, 출처와 해시는 `font_sources.json`에 있습니다. [슬롯별 글꼴 안내](https://github.com/munument1/-KR-Oblivion-Translation/blob/main/docs/obcjk/font_slots_guide.md)를 참고하세요.


### NorthernUI Full 글자 윤곽선

NorthernUI **Full**에서 기존 한글 패치의 검은 윤곽선이 없어져 흰색·회색 글자가 잘 보이지 않는 문제를 완화하기 위해, 2026-10-31 **소스 프리셋**에서 NorthernUI 전용 슬롯 33~37에 1px 검은 윤곽선을 설정했습니다. 기존 바닐라 자막/HUD 슬롯 2의 2px 윤곽선은 유지합니다. 실제 Full/Away 게임 화면 검증은 아직 완료되지 않았습니다.

- 일반 배포 `NorthernUI.dll` 기준 `OBSE\\plugins\\obCJK\\obCJK.ini`의 `[obCJK] NorthernUIEnable = 1`을 사용합니다. 값 2는 별도로 재컴파일한 메시징 지원 NorthernUI DLL용입니다.
- `[UTF8]`의 `FontParam33_OutlineMode`부터 `FontParam37_OutlineMode`까지 모두 `2`(Outline), 각 `OutlineSize = 1`, `OutlineAlpha = 100`으로 설정합니다. 다른 글꼴 설정은 바꾸지 않습니다.
- 모드 관리자를 사용할 때는 **실제 적용되는 최종 obCJK.ini**를 확인하고, 기존 파일을 백업한 뒤 게임을 재시작하세요.
- **v1.2.0 동일 버전 재배포 완료(2026-10-31):** GitHub 설치기 ZIP과 체크섬 및 Nexus 본편 설치기 파일을 갱신했습니다. 이전에 내려받은 v1.2.0 ZIP은 자동 갱신되지 않으므로 **다시 다운로드**해 새 출력 폴더에 한글 모드를 재생성하세요. UOP/USIP/UODP 배포 파일은 변경하지 않았습니다.

정확한 슬롯 목록과 공식/수정 NorthernUI DLL의 차이는 [글꼴 슬롯 안내](docs/obcjk/font_slots_guide.md)를 참고하세요.

## 언오피셜 패치

GitHub 설치기는 본편·공식 DLC용입니다. Nexus용 언오피셜 번역은 세 ZIP으로 따로 제공합니다.

| 번역 | 대상 원본 | 안내 |
|---|---|---|
| UOP | 3.5.9a | [UOP](docs/unofficial/UOP.md) |
| USIP | 1.6.2 | [USIP](docs/unofficial/USIP.md) |
| UODP | v27 | [UODP](docs/unofficial/UODP.md) |

각 번역은 해당 영문 패치 위에 적용하는 ESP 오버레이입니다. 원본 패치의 메시·텍스처·음성은 별도로 설치합니다.

**UOP 한국어판 책 본문 수정 (2026-10-15):** 과거 UOP 한국어 ESP에서 112개 BOOK 본문이 제목 한 줄로 치환된 문제를 복구했습니다. 기존 UOP 한국어판을 새 ESP로 교체해야 하며, 본편 설치기만 다시 실행해서는 해결되지 않습니다. 복구 내용과 호환 안내는 [UOP 문서](docs/unofficial/UOP.md)를 참고하세요. Dunbarrow Cove / UODP는 추후 별도로 조사합니다.

## 검증과 개발

게임 원본은 읽기 전용으로 사용하며 FormID와 레코드 구조를 보존합니다. 컴파일된 스크립트는 하수도 출구·철문·대학 출입문과 9개 성소의 원문이 고정된 표시 문구만 원래 바이트 길이로 번역하며, 명령·참조·분기 위치는 보존합니다. 종족 이름은 음성 경로를 위해 영어로 유지합니다. 검증 보고서는 모드 폴더 옆 `Oblivion_KR_Mod.validation.json`에 저장합니다.

MO2에서 한국어 메뉴 표시, 한글 위치명이 들어간 세이브 생성, 본명조 및 줄바꿈·입력 커서 표시를 확인했습니다. 모든 기존 세이브 재로딩과 장시간 플레이의 전수 검증을 완료한 것은 아닙니다.

[빌드와 저장소 구성](docs/development.md), [v1.0.8 표시 설정 검증 기록](docs/obcjk/release_validation_v1.0.8.md), [변경 이력](docs/release-changelog.md)을 참고하세요. [v1.0.8](https://github.com/munument1/-KR-Oblivion-Translation/releases/tag/v1.0.8)은 이전 버전으로 기존 릴리스에서 받을 수 있습니다.

## 특정 글자 깨짐 진단

제보된 강철 흉갑·책 저자·아일레이드 게이트만 읽기 전용으로 검사합니다. MO2를 사용한다면 아래 실행 파일을 MO2 실행 항목으로 등록해 가상 Data를 읽게 해야 합니다.

```text
OblivionKRBuilder.exe --diagnose-display --data-dir "게임의 Data 경로"
```

설치·글꼴 등록·플러그인 쓰기를 수행하지 않습니다. 해당 레코드를 가진 파일별 텍스트와 GBK 오해석 패턴, 유효한 obCJK.ini의 코드페이지와 DLL 해시를 출력합니다. 덮어쓰기 최종 승자를 판정하려면 `--load-order "활성 플러그인 순서.txt"`를 덧붙이세요. 이 목록에는 **활성 플러그인만 실제 로드 순서대로** 한 줄씩 적어야 하며, 비활성 항목까지 있는 loadorder.txt를 그대로 사용해서는 안 됩니다. 목록을 생략하면 파일별 후보만 나열하고 최종 승자를 추측하지 않습니다. 실행 중 다른 모드가 바꾸는 문자열이나 훅 충돌은 이 검사로 확정하지 않습니다.

v1.2.5는 대사 전수 검수에서 확정한 수정 19,656줄을 반영합니다. 저널·책·UI와 언오피셜 패치는 이 검수의 범위가 아닙니다.

설치기 v1.2.4부터는 한글 파일명의 `.obse` 보조 저장 교정 DLL도 생성 모드에 자동 배치합니다. 새 설치기로 번역 모드를 다시 생성하세요. 기존 설치자는 Nexus 선택 파일의 `xOBSE Korean Filename Co-save Fix`를 별도 모드로 설치할 수 있습니다. 보조 저장 교정은 xOBSE 22.15·obCJK 20261104 UTF8·xOBSE_CJKFix 환경에서 게임 완전 재시작 후 복원까지 확인했습니다. 이미 누락된 보조 저장 데이터는 복구되지 않습니다.
