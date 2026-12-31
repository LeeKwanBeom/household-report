---
name: q-household-run
description: 이 PC(D:\household) Claude Code 탭에서 가계부 리포트를 재계산·확인·배포한다. "가계부 업데이트", "가계부 리포트", "가계부 CSV 넣어줘", "가계부 배포", "household report", "가계부 갱신", "리포트 다시 만들어줘" 같은 말이 나오거나 가계부 CSV를 다룰 때 반드시 이 스킬을 쓴다. 금융사 내역 파일을 받아 오는 "내역 받기"("카드 내역 받아줘", "내역 받아줘")와 그 파일을 CSV 행으로 정리하는 "내역 정리"("카드 내역 넣었어", "통장 내역 정리")도 이 스킬이다. 인자 없이 부르면 내역 받기부터 정리·리포트·배포 승인 질문까지 잇는다("리포트만"이면 받기·정리를 건너뛴다). 이 폴더에서는 설치본 household-report-update(웹용) 대신 이 스킬이다.
---

# 가계부 리포트 — 이 PC Code 탭 (/q-household-run)

정본은 저장소 `pc/q-household-run/SKILL.md`, 절차 설명은 `pc/code-tab.md`. 웹(claude.ai)은 저장소 SKILL.md 그대로다.

## 지키는 것

- 설치본 `household-report-update` 스킬을 부르지 않는다. codeload로 받지 않고 `/home/claude`·`/mnt/…` 경로를 만들지 않는다.
- 토큰을 묻거나 출력·저장하지 않는다. `git credential fill`을 치지 않는다. `scripts/deploy.py`(토큰 API)로 올리지 않는다.
- git 쓰기(커밋·push)는 `pc_run.py`만 한다. 손으로 `git add -A`·`commit -a`·`push`·`--force`를 쓰지 않는다. `reset --hard`는 아래 안전망에서 사용자가 버리라고 답했을 때만.
- `D:\household` 루트에서 `git init`·원격 추가 금지. 실 CSV·bundle·report는 clone 밖(`uploads\`·`work\`)에만 있다.
- 파이썬은 `$PY`만(`python3` 금지). `stamp.json`·`deploy.json`을 손으로 쓰거나 고치지 않는다.
- 배포는 사용자가 **"배포 <승인 코드>"**라고 답한 뒤에만. 승인 코드는 `review`가 찍은 것만 쓴다(md5를 직접 계산해 묻지 않는다).

## 매 Bash 호출 첫머리

```bash
export PY=/d/household/.venv/Scripts/python.exe PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=never; unset GIT_ASKPASS SSH_ASKPASS
RUN="$PY /d/household/household-report/scripts/pc_run.py"
IMP="$PY /d/household/household-report/scripts/pc_import.py"
FETCH="$PY /d/household/household-report/scripts/pc_fetch.py"
```

**리허설** — 사용자가 첫 말에 "리허설"과 개발 clone 경로를 줄 때만: `RUN="$PY <개발 clone>/scripts/pc_run.py --rehearsal"`(경로는 `/d/...` 꼴). 출력 첫 줄이 `[리허설]`이어야 한다. 리허설은 ④ dry-run까지다: 승인 질문은 보이기만 하고, `deploy`를 `--confirm` 없이(`$RUN deploy --run latest`) 돌린 뒤 끝낸다. 운영 회차에서는 쓰지 않는다.

## 0. 처음 한 번 — 운영 clone에 `scripts/pc_run.py`가 없을 때(병합 직후)

운영 clone이 origin/main보다 **뒤에만** 있을 때만 빨리 감는다.

```bash
cd /d/household/household-report && git status --porcelain && git fetch origin && git rev-list --left-right --count HEAD...origin/main
```

status 줄이 하나도 없고 숫자가 `0 N`(N ≥ 1)이면 `git merge --ff-only origin/main` → `$RUN sync`(exclude 줄) → 1로. 그 밖(앞섬·갈라짐·바뀐 파일)이면 멈추고 사용자에게 보인다.

## 시작 — 첫 말로 어디서 시작할지 정한다

| 첫 말(인자) | 시작 | 이어서 |
|---|---|---|
| 없음 · "가계부 업데이트"·"갱신" · "내역 받기"·"내역 받아줘" | 아래 내역 정리 **0 받기** | 0 → 1~4 → 흐름 1~7을 한 번에 잇는다 |
| "내역 정리"·"내역 넣었어"(파일을 이미 넣었다) | 내역 정리 **1 scan** | 1~4 → 흐름 1~7 |
| "리포트만"·"리포트 다시 만들어줘"·"배포만"·"CSV 넣었어" | 흐름 **1 S0** | 흐름 1~7 (받기·정리 건너뜀) |

- 단계 사이에 "다음 단계로 갈까요?"라고 묻지 않는다. 멈추는 곳은 사용자 몫뿐이다: 사이트 로그인 · 카카오뱅크 앱 '받기' · 받지 못한 출처 파일 넣기 · 확인 필요 답 · apply 확정 · "배포 <승인 코드>" · 아래 각 단계의 `[FAIL]`·`[멈춤]`.
- scan에 새 행·지울 행·확인 필요가 하나도 없으면 apply를 건너뛰고 흐름 1로 간다.
- 흐름 ③ review가 "공개판과 바이트까지 같은 판"이면 그대로 알리고 배포를 권하지 않는다(받은 내역에 새 거래가 없었다는 뜻).

## 내역 정리 — 받기 → scan → 답 → apply, 그다음 흐름 1(S0)

절차 설명은 `pc/code-tab.md` 12절. 세션은 금융사 사이트를 직접 열거나 누르지 않는다 — 받기는 `$FETCH`만 하고, 로그인·인증은 사용자가 창에서 한다.
비밀번호(카카오뱅크 암호 엑셀 포함)를 묻거나 받지 않는다 — 암호는 사용자가 Claude 밖에서 자격 증명 관리자에 넣은 것을 `pc_fetch`가 읽기만 하고,
하향 길은 엑셀에서 풀어 저장한 `_v.xlsx`만 쓴다. 자격 증명은 사용자가 **Claude 앱 밖의 별도 cmd 창**에서
`cmdkey /generic:household/naver-imap /user:<네이버 아이디> /pass`·`cmdkey /generic:household/kakaobank-xlsx /user:xlsx /pass`를
`/pass` 뒤에 값 없이 쳐서 프롬프트에 입력한다 — Claude는 대신 치지도 묻지도 않고, 그 직후 터미널 판을 읽지 않는다.

0. **내역 받기**(위 '시작' 표에서 받기부터일 때):
   `$FETCH`(dry-run) 표를 보인다(출처별 기간·근거 · 사이트마다 사용자 몫). 이어서 묻지 않고 `$FETCH --run`을 Bash `run_in_background`로 돌리며
   사용자에게 알린다: "전용 크롬에 신한카드 → 현대카드 → 신한은행이 차례로 뜹니다 — 사이트마다 로그인해 주세요(신한카드 SOL페이 앱 인증 ·
   현대카드 간편번호 · 신한은행 공동인증서, 곳마다 최대 10분 대기)". 세션은 그동안 창을 누르거나 입력하지 않는다.
   - **카카오뱅크는 메일 자동 수거**(2026-10-28 다시 켬 — dry-run 표의 카뱅 줄 '메일 IMAP'). `--run`을 띄울 때 함께 안내한다:
     카카오뱅크 앱 → 거래내역 다운로드 → 기간은 **`--run` 시작 때 찍히는 `[카카오뱅크]` 줄(또는 dry-run 표)의 버튼**(1개월·3개월·12개월 중
     권장 시작을 덮는 가장 짧은 것 — 셋 다 못 덮으면 직접 입력) 그대로 → 이메일 → 받기. 사용자는 엑셀에서 풀지 않는다 — `--run`이 끝에 네이버 메일에서 가져와 푼다
     (`--run` 시작 10분 전 이후에 온 메일만). 카뱅 겹침은 `[kakao] overlap_days`(운영 14일 · 웹 3곳은 `[period]` 30일) — 1개월 버튼이
     권장 시작을 덮지 못하면(지난 받기가 약 16일 넘게 전) `[카카오뱅크]` 줄(또는 dry-run 표)이 3개월을 찍는다.
     카뱅이 '받지 못함'이고 사유가 '메일 없음'·'IMAP 연결 끊김'이면(메일이 늦게 옴) 손 하향 길을 안내하기 전에
     `$FETCH --run --no-web`(메일만 다시 수거 · 로그인 없음 · 새 폴더 규칙 같음)을 한 번 돌린다. 그래도 받지 못하면 손 하향 길(메일 첨부를 엑셀에서 암호로 열어
     암호 없이 `…_v.xlsx`로 저장).
     dry-run 표에 카뱅 줄이 없으면 `[mail]`이 꺼진 것이다 — 그때는 처음부터 손 하향 길로 안내한다.
   - 끝나면 결과 표(받음·0건·이미 있음·받지 못함)와 새 폴더(`uploads\내역\<YYYYMMDD>[_N]\`)를 전한다.
     받지 못한 출처의 파일은 사용자가 **같은 새 폴더**에 받은 이름 그대로 넣는다(카카오뱅크는 엑셀에서 푼 `_v.xlsx`만 — 암호 원본은 넣지 않는다).
     받음이 0개라 새 폴더가 없으면 `uploads\내역\<오늘 YYYYMMDD>\`(있으면 `_2`·`_3`…)를 새로 만들어 넣게 한다 — 기존 폴더에 섞지 않는다.
   - 사용자가 "넣었어"라고 하면 1로. 받기를 건너뛰고 싶다고 하면 그대로 1로(이미 넣은 파일로).
   - `--run`이 종료 1(설정·프로필 잠금 — 열린 전용 크롬 창 등)이면 그 줄을 보이고 멈춘다.
1. `$IMP scan` — 파일(이번 폴더만 풀림 · 앞 폴더는 개수, 실패 파일은 늘 한 줄씩)·출처별 건수·확인 필요(모든 항목)·카드대금 대조·잔액 대조·apply 막힘을 대화로 전한다.
   `[FAIL]`(설정 없음·CSV 둘 이상 등)이면 멈추고 그 줄을 보인다.
2. 확인 필요를 묻는다(종류별로 묶어서). 답을 제안할 근거는 scan 출력의 항목 줄(`제안`)과 그 아래 `지난 n건`·`지난 기록 없음` 줄이다 —
   출력에 있는 것을 즉석 코드로 `확인필요.xlsx`·`거래.json`·CSV에서 다시 읽지 않는다. 지난 기록이 갈리면(괄호 안 분류가 둘 이상) 갈린다고 말하고 묻는다.
   '비슷한' 줄은 글자만 비슷한 것이라 그대로 믿지 않는다. 처리 값은 종류 줄의 `(처리: …)`에 찍힌 것만 쓴다 —
   `(처리: …)`에 '이체'가 없는 항목을 이체로 적을 때는 `처리=추가` + `구분=이체`(소분류 = 받는 계좌)다.
   사용자가 `확인필요.xlsx`를 채우면 그 파일을, 대화로 답하면
   `$IMP answer --run <회차> --item <번호> --set 처리=… [--set 대분류=…]`로 적는다(열린 엑셀이 있으면 닫아 달라고 한다).
   새 가맹점을 물을 때는 규칙 칸(저장/매번/이번만)도 함께 묻는다 — 같은 가게가 데이트비용·개인 둘 다 되는 곳(카페·식당·편의점 등)은 '매번'을 권한다.
   답하지 않은 항목은 보류로 남아 다음에 다시 올라온다 — 다 답하지 않아도 된다.
   신한은행 이체는 매달 1일 한 번, 통장에서 직접 빠지는 고정비만큼이다(2026-12부터 — 금액 원본은 `pipeline.py` `EXPECTED_MONTHLY_TRANSFERS`).
   생활비 → 신한은행 이체는 `이체/신한은행/고정비 이체`로 답한다. **카드로 내는 고정비의 결제수단은 생활비**(비고에 카드명)라 신한은행 → 생활비
   카드값 채움은 없다 — 그래도 올라오면 무엇인지 사용자에게 묻고, 카드값 채움과 잔액이 섞인 금액이면 잔액 몫만 나눠 적는다(한 이체를
   도구가 나누지 못하므로 거래는 '제외', 잔액 몫은 CSV 손 행 → 다음 scan에서 `csv_only` '기타').
   커플통장 선이체(다음 달 몫을 미리 보냄)는 몇 월분인지 묻는다 — 그 이체 행 비고가 `N월분`이어야 리포트가 그 달 지출로 센다. 지금 `answer`는 이체 행 비고를 빈칸만 받아 `--set 비고=N월분`이 답 오류다(내여자 실질 지출 회차 이월) — 비고 없이 답하고, 그 행이 보낸 달로 셈해진다고 사용자에게 알린다.
3. `$IMP apply --run <회차>`(dry-run) — 새 행·지울 행·규칙 추가·막힘을 보인다. 막힘(`--skip`·`--ack-*`)은 사용자에게 사유를 받아서만 붙인다.
4. 사용자가 적용하라고 하면 `$IMP apply --run <회차> [같은 --skip·--ack-*] --confirm` → 아래 흐름 1(S0)부터.
   CSV를 고치고 싶다고 하면 scan부터 다시(새 회차).

## 흐름 — Bash 두 번

`--run latest` = 회차 폴더(`work\` · 리허설은 `work-rehearsal\`) 중 가장 최근 회차 — deploy의 '가장 최근 회차만' 판정과 같은 함수다.
출력 앞줄에 `[정보] --run latest = <회차>`가 찍힌다(그 회차에 stamp.json이 없거나 회차가 없으면 `[FAIL]`). `--run <회차 이름>`도 그대로 받는다.

**Bash ① = 흐름 1~4.** 먼저 ① CSV를 정한 뒤 한 번에 `$RUN check && $RUN build --csv /d/household/uploads/<파일> && $RUN review --run latest`.

1. **S0** check — `[FAIL]`이 있으면(&&가 멈춘다) 그 줄을 보이고 멈춘다. "뒤에만 있다"면 `$RUN sync` 뒤 Bash ①을 다시. `[주의]`는 알리고 계속한다.
2. **① CSV** — `D:\household\uploads\`의 CSV. 하나면 그것, 여럿이면 이름·수정 시각을 보이고 묻는다(Bash ① 전에).
3. **② build** — `[FAIL]`이면 멈춘다(&&라 review는 돌지 않는다).
4. **③ review** — 출력 앞줄의 `--run latest`가 방금 build가 찍은 회차인지 본다.
   - `[경고]`·종료 추정은 펼쳐진 줄(`[새로 생김]`·`[수가 바뀜]`, 달 첫 배포면 모두)은 그대로, `지난 배포 …와 같음 n건` 줄은
     그 한 줄만 전한다 — 접힌 것을 로그에서 다시 꺼내 나열하지 않는다(사용자가 물으면 보인다).
   - 이체 · 커플통장 정산 줄(받을 금액 · 이체 행 예시 — 찍힌 그대로) · 기준판 대비 변동을 대화로 전한다.
   - exit 2 `[멈춤]`: 질문을 그대로 묻고 답을 기다린다.
     - 이체 질문에 "그대로 진행" → `$RUN review --run latest --ack-transfer`
     - CSV를 고친다·새 CSV → 사용자가 uploads에 둔 뒤 ①부터(새 회차 · 새 승인 코드)
     - 종료 항목·시작 잔고 같은 코드 수정 → 코드 회차(`pc/code-tab.md`) — 사용자와 따로 정한다
   - exit 0: "승인 질문" 블록을 그대로 보이고 답을 기다린다.

**Bash ② = 흐름 5~7.** 답이 정확히 "배포 <승인 코드>"일 때만, Bash `run_in_background`로 한 번에 돌리고 끝나기를 기다린다(live가 push 뒤 최대 약 12분):
`$RUN deploy --run latest --confirm <승인 코드> [--ack-transfer] && { $RUN live --run latest; $RUN record --run latest; }`
(`[--ack-transfer]`는 review에 `--ack-transfer`를 붙였을 때만 붙인다.)

5. **④⑤ deploy** — `[FAIL]`이면 멈추고 보인다 — 다시 시도·push하지 않는다. 답이 다르면 배포하지 않는다.
   (&&라 deploy가 `[FAIL]`이면 live·record는 돌지 않는다.)
6. **⑥ live** — exit 0 반영 확인 · 3 Pages 성공·CDN 반영 미확인 · 1 실패. 어느 쪽이든 record가 이어서 돈다.
7. **⑦ record** → 결과 한 줄과 https://leekwanbeom.github.io/household-report/ 를 보고한다.
   "배포 완료"는 record가 그렇게 찍었을 때만 쓴다.

## 막히면

- check "push되지 않은 배포 커밋"(죽음 안전망): 커밋 목록을 보이고 묻는다. 버리라고 하면
  `git -C /d/household/household-report reset --hard origin/main` 뒤 ②부터.
- deploy가 push 결과를 모르거나 거절: 다시 push하지 않는다. `$RUN check`로 원격·지난 회차를 대조해 보고한다.
- 되돌리기는 사용자가 요청할 때만 — `pc/code-tab.md` "되돌리기".
