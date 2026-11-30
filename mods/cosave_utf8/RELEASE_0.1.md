# xOBSE 한글 파일명 보조 저장 교정 0.1

한글 파일명의 .ess는 생성되지만 같은 이름의 .obse가 생성되지 않던 문제를 수정했습니다. xOBSE의 보조 저장 파일 생성·읽기·백업 이름 변경·삭제를 Unicode API로 처리합니다.

xOBSE 22.15, obCJK 20261104, UTF8 환경에서 일반 메뉴 저장과 불러오기를 검증했습니다. 게임을 완전히 종료한 뒤 다시 실행해 한글 파일명의 본편·보조 세이브를 불러왔고, 문자열·배열·전역 데이터 복원 및 정상 진행을 확인했습니다.

MO2에서 ZIP을 별도 모드로 설치하고 활성화하세요. 기존 obCJK와 xOBSE_CJKFix가 필요합니다. 이미 누락된 과거 .obse 데이터는 복구되지 않습니다. 초기 시험본의 크래시는 수정했고 실제 API 교체 회귀 시험을 통과했습니다. 생성형 AI를 사용해 제작한 비공식 교정입니다.

[소스와 검증 기록](https://github.com/munument1/Oblivion-KR-Translation/tree/main/mods/cosave_utf8) · [Nexus 선택 파일](https://www.nexusmods.com/oblivion/mods/56688?tab=files)
