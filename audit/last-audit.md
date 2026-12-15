# 카드대금 재인식 — 구현 기록 (2026-12-16)

공개 저장소다 — 이 절에는 금액·합계·잔고 숫자·가맹점·계좌·카드 식별 값을 적지 않는다(md5·건수·파일:행만).
설계·기록은 저장소 밖 `D:\household\household_카드대금재인식_기록_2026-12-16.md`("기준선" 절 D1~D4 · 완료 기준 1~8 · 맨 끝 "③ 구현 기록", 로컬).

- 결함: scan이 지난 회차에 원장 `card_payment`(직접 카드대금)로 적힌 출금을 다음 회차부터 카드대금으로 다시 세지 않았다 — `classify_all()` 끝난 거래 루프는 `card_transfer`만 `cardpays`에 다시 넣고, `card_payment`는 `classify_bank()`가 새 거래일 때 한 번만 넣었다. 그래서 그 청구가 `card_checks`에 없어 `cardpay_missing`이 뜨고, 잔액 대조 `is_paid_ym()`이 그 청구의 CSV 카드 행을 미결제로 세어 잔차가 바뀌었다(2026-12-16 운영 회차에서 실측 · 그 회차는 ack로 넘김).
- D1(`scripts/pc_import.py:982~993`): 끝난 거래 루프에서 원장 상태 `card_payment` 거래도 `cardpays`에 `via "direct_done"`으로 다시 넣는다. 원장 `extra`가 비어 있어 카드는 새 함수 `card_payment_rules()`(`:1065` — `classify_bank()`가 같이 씀 · `:1073` · 동작 같음)로 계좌·패턴을 다시 맞춰 정한다. 카드가 0개·둘 이상이면 넣지 않고 `R.cardpay_unresolved`(`:596`)에 담아 scan 출력(날짜·출처·사유 — 금액 없음 · `:2633`)·보고.md(금액 포함 · `:2573`)에 한 줄 — 막힘은 아님. 원장 스키마·기존 행 변경 0(이주 0).
- D2(`:1753`): `direct_done`은 `chk["ok"]` 참 — 그 회차에서 대조·`--ack-card`가 끝났고 ack는 저장되지 않으므로 매 회차 막힘이 되지 않게. 대조 숫자·차이는 지금처럼 계산해 보이고, 보고 줄은 '지난 회차 대조 끝'(보고.md `:2568~2571`은 다시 센 결과 대조됨/불일치/대조 불가를 괄호에 · scan 출력 `:2631`). `via "direct"`(이번 회차 새 결제)의 `ok`·문구·`--ack-card` 안내는 그대로 — 합성 시나리오 3판(불일치·일치·2회차 새 결제)의 scan 출력·보고 카드·잔액 절·apply dry-run 출력을 옛/새 코드로 뽑아 비교해 md5 같음.
- D3: `is_paid_ym()`·`cardpay_missing` 판정·잔액 대조 항·`card_transfer` 경로·답 '카드대금(카드명)'·'카드결제 계좌에 남은 돈'(`via == "transfer"`만 이체 묶음 표시) 코드 변경 0. `direct_done`은 그 항의 이체 표시를 켜지 않는다(1회차 `direct`와 같은 취급 — 시험으로 확인). D4: 기준 차액은 코드로 옮기지 않았다(병합 뒤 첫 운영 scan에서 생활비 `--ack-balance` 1회).
- 시험(`tests/test_pc_import.py` `CardTests` · 합성 값만): `test_direct_card_payment_recounted_next_round`(`:1149` — 1회차 직접 카드대금 불일치 → `--ack-card` apply → 2회차 scan: `cardpay_missing` 0 · '지난 회차 대조 끝' · 잔차 = 1회차(통과) · ack 없이 apply 종료 0 — 같은 파일 · 뒤 날짜 파일 추가 · 카드값 이체 설정 · 두 달(시작일 뒤 카드 행의 청구) 4판) · `test_new_direct_payment_still_blocks_next_to_done_one`(`:1190` — 이번 회차 새 직접 카드대금 불일치는 지금 문구 그대로 막힘) · `test_direct_done_unresolved_card_reported`(`:1209` — 설정 사본의 패턴을 바꿔 카드 0개·둘 이상 → 넣지 않고 출력·보고 한 줄 · 예외 0 · 잔액 대조로 드러남). 새 3개(하위 판 7)는 옛 코드(origin/main `57ac02b` `scripts/pc_import.py`)에 끼우면 7건 전부 실패 — 두 달 판은 옛 코드에서 `cardpay_missing`으로 떨어짐(결함 재현).
- 시험 결과: `tests.test_pc_import` 105개 OK(기존 102 + 새 3 · 49.9초). 전체 `discover tests`는 병합 전 부모가 1회.
- 리허설(실제 환경 · 금융사·메일 0 · apply 0): `--rehearsal init`(빈 놀이터에 CSV·rules 사본 3) → 새 코드 `--rehearsal scan` → 같은 놀이터에 옛 코드(운영 clone 스크립트) `--rehearsal scan`. 새 코드: 지난 회차 직접 카드대금 줄 2(카드 2곳 · '지난 회차 대조 끝') · 카드 막힘 0 · `cardpay_missing` 0 · 생활비 잔차 = 기준선이 예상한 값(막힘 1 = 잔액 대조 — D4의 예정된 동작) · 다른 계좌 잔차 변화 0. 옛 코드: 그 두 줄 없음 · 생활비 잔차는 직전 운영 회차 기준값과 다름(그 회차엔 새 거래였던 직접 카드대금 1건이 이제 원장에 들어가 옛 코드에서도 빠짐 — 기준선 '그대로 두면' 예측과 같음). 두 판의 제안.csv·초안 CSV·거래.json md5 같음 · 출력 차이는 카드대금 줄 2와 생활비 잔액 항 2(미결제 카드 · 다른 결제수단 카드)뿐 — 항별 대조는 로컬 기록. 운영 `uploads/`·`rules/`·`work/` 파일 목록+md5(4,739줄 지문 `d6f1ba97fec2`) · rules 4파일 · 운영 clone(`57ac02b` · 깨끗) · 로컬 스킬 사본 md5 전후 같음.

# 내역 받기 개선 3회차 — 구현 기록 (2026-11-03)

공개 저장소다 — 이 절에는 금액·합계·잔고 숫자·가맹점·계좌·카드·메일 주소를 적지 않는다(md5·건수·파일:행만).
설계·기록은 저장소 밖 `D:\household\household_내역받기_개선평가_2026-10-29.md`(3절 P4 2단계·P5(a)·P19 · 5절 '2회차' · 맨 끝 "③ 구현 기록(3회차)", 로컬).

- P4 2단계 — 카카오뱅크만 겹침 14일: 2026-11-03 운영 회차 2번이 카뱅 '받지 못함'(검사 4 — 앱 기본 '1개월' 버튼의 머리 조회기간 시작이 30일 겹침 권장 시작보다 하루 늦음) → 사용자가 3개월로 다시 보내 `--no-web`로 받음. 고침: `받기.toml` `[kakao]` 선택 키 `overlap_days`(`scripts/pc_fetch.py` `kakao_overlap` — 없으면 `[period]` 값) · `make_plan`은 카뱅 `plan_period`에만 그 값(웹 3곳 그대로) · dry-run 겹침 줄은 카뱅이 계획에 있고 값이 다를 때만 `· 카카오뱅크 14일` · 근거 칸·`kakao_guide`·`kakao_buttons`는 코드 변경 0(바뀐 시작일을 그대로 씀) · `config_problems` — 키가 있으면 1 이상 정수(참거짓 제외)가 아니면 오류 줄(`--run` 전에 멈춤 · 브라우저·메일 0). 예시 `pc/import/받기.toml.example` `[kakao]`에 `overlap_days = 14` + 왜(주석 3줄). 실 `rules/받기.toml`(clone 밖)은 이 회차에 바꾸지 않았다(병합 뒤).
- P19 — `config_problems`에 로그인 뒤에야 드러나던 설정 결함: `query.body` `form_json:` 칸 이름 빈칸 · `screen_values.count_re` 잡는 묶음 0개 · `period_re` 이름 묶음 m1·d1·m2·d2 빠짐 · `must_text`·`must_text_after` 빈 선택자·빈 글자 · `actions.*.frame`·`wait_frame`·`excel_checks.frame` 정규식 컴파일 — 소비 코드(`screen_numbers`·`screen_period_ok`·`states`·`_frame_of`·`frame_count`·`parse_request`)가 요구하는 꼴만. 실 설정·리허설 설정은 그대로 통과(오류 0).
- P5(a) — `scripts/pc_run.py` review/deploy/live/record `--run latest`: `latest_run()`(회차 이름 순 맨 끝) 한 함수를 `--run latest` 풀기와 `load_run`의 '가장 최근 회차만' 판정이 같이 쓴다(두 판정이 어긋나지 않음 — 출력 글자 같음). 고른 이름은 `[정보] --run latest = <회차>`, 회차가 없으면 `[FAIL]`, 그 회차에 stamp.json이 없으면 기존 `[FAIL] … stamp.json이 없다`(고르지 않음). `--run <이름>` 동작 변경 0. 승인 코드는 그대로 그 회차 report md5 앞 8자일 때만.
- 문서: `pc/q-household-run/SKILL.md` '흐름' = Bash 두 번(① `check && build && review --run latest` · ② "배포 <승인 코드>" 뒤 `deploy --run latest --confirm <코드> [--ack-transfer] && { live --run latest; record --run latest; }` 백그라운드) · 0절 카뱅 겹침 한 줄 · `pc/code-tab.md` 3절(같은 두 Bash · 표 명령 `--run latest`)·12절 카뱅 줄·① 받기 기간 괄호. 보호 문구(승인 코드 · 배포 완료 · 비밀번호 · `_v.xlsx`만 · cmdkey · Claude 앱 밖 · 터미널 판)는 옛/새 개수 같음 · `DryRunTests` 문서 시험 통과.
- 시험: `tests/test_pc_fetch.py` `ConfigTests` 2(카뱅 값 0·"14"·1.5·true·-3 각각 오류 1줄 + `--run`이 브라우저·메일 없이 멈춤 / 깨진 설정 5종 각각 오류 1줄) · `PeriodTests` 1(키 없음 → 카뱅 지난 끝 − 30일 · 3개월 버튼 / 14 → 지난 끝 − 14일 · 1개월 버튼 · 웹은 30일 그대로 · dry-run 겹침 줄) · `tests/test_pc_run.py` `RunLatest` 3(가장 최근 회차·이름 찍기·이름 꼴 아닌 폴더 무시·stamp 없는 최근 회차 FAIL / 회차 0개 FAIL / deploy·live·record latest = 이름과 같은 판정 — 승인 뒤 새 build면 옛 코드로 배포 안 함). 새 6개는 옛 코드(origin/main)에서 전부 실패 확인.
- 시험 결과(바뀐 줄에 닿는 것): `tests.test_pc_fetch` 48개 OK(246.7초 · 건너뜀 0 — 45 + 새 3) · `tests.test_pc_run` 43개 OK(331.7초 — 기존 40 + 새 3). 전체 `discover tests`는 병합 전 부모가 1회.
- 리허설(실제 환경 · 금융사·메일함 0): (a) 개발 clone `pc_fetch.py --config <리허설 설정 사본> --no-mail` dry-run 종료 0 — "브라우저 0 · 메일 0 · 파일·폴더 변경 0" · 웹 3곳 기간 표 · 겹침 줄은 지금과 같음(리허설 설정에 카뱅 키 없음). 같은 실 원장·inbox로 계획만 메모리에서 다시 셈: 키 14면 카뱅 시작 = 지난 받은 끝 − 14일 · 1개월 버튼, 웹 3곳 시작은 같음 · 11-03 운영 상황(지난 끝 11-01)은 30일 → 3개월 · 14일 → 1개월. (b) `pc_run.py --rehearsal` check 종료 0 → build 종료 0(앞선 커밋 2개 코드 파일 공개 노출 검사 통과) → `review --run latest` 첫 줄 `[리허설]` · `[정보] --run latest = <방금 build한 회차>` · 종료 2(달 첫날 이체 질문 — 정상) → `--ack-transfer` 종료 0(승인 코드) → `deploy --run latest` dry-run 종료 0 '같은 판'·쓰기 0. `deploy --confirm`·`sync`·`record`는 돌리지 않았다. 운영 `uploads/`·`rules/`·로컬 사본·리허설 받기 폴더 151파일 md5 전후 같음(목록 지문 `6f28a75dc213`) · 운영 clone 깨끗(`0d34638`).

# 내역 받기 개선 2회차 — 구현 기록 (2026-10-30)

공개 저장소다 — 이 절에는 금액·합계·잔고 숫자·가맹점·계좌·카드·메일 주소를 적지 않는다(md5·건수·파일:행만).
설계·기록은 저장소 밖 `D:\household\household_내역받기_개선평가_2026-10-29.md`(3절 rank 2 'P20 · 2회차' · 맨 끝 "③ 구현 기록(2회차)", 로컬).

- 카카오뱅크 메일 IMAP 재시도(`scripts/pc_fetch.py` `imap_collect`): 2026-10-30 운영 회차 실측 — 첫 조회 0통 → 60초 대기 중 서버가 연결을 끊어 둘째 `select`가 imaplib abort → '예외 abort'로 받지 못함(곧바로 `--run --no-web`로는 받음 — 연결 재사용이 원인). 고침: 시도(wait_tries+1번 · wait_sec 간격)마다 **새로 접속** — 접속·login·select·search·fetch·logout을 한 번의 시도로 묶고, 자격 증명은 시도마다 다시 읽어 login 뒤 바로 지운다. 접속 뒤 끊김(imaplib abort·OSError·ssl.SSLError — 첨부 저장의 파일 OSError는 제외)은 그 시도만 버리고 다음 시도에서 새로 접속, 마지막 시도가 끊기면 '메일 없음' 대신 'IMAP 연결 끊김'(--no-web 안내). 화이트리스트(IMAP4_SSL·login·select(readonly)·search·fetch(PEEK)·logout) 그대로 — noop 등 0(`StaticTests.test_imap_whitelist` 통과). since·floor·후보 고르기 변경 0(파서 변경 0). 접속 실패(IMAP4_SSL 생성 예외)는 지금처럼 즉시 받지 못함.
- 문서: `pc/code-tab.md`(12절 지금 운영)·`pc/q-household-run/SKILL.md`(0절 내역 받기) 카뱅 '받지 못함' 안내 — 사유가 '메일 없음'·'IMAP 연결 끊김'이면(메일이 늦게 옴) 손 하향 길 전에 `$FETCH --run --no-web`(메일만 다시 수거)을 먼저. 보호 문구(비밀번호·`_v.xlsx`만·cmdkey·Claude 앱 밖·터미널 판)는 그대로 — `DryRunTests` 문서 시험 통과.
- 시험: `tests/test_pc_fetch.py` `FlakyIMAP`(접속마다 ok/empty/abort · select마다 pc_fetch 프레임 지역 변수에 IMAP 비밀번호가 없는지 검사) + `KakaoTests` 2(0통 → select abort → 새 접속으로 받음 · 시도마다 cred_reader · 접속마다 logout / wait_tries 소진이면 지금처럼 '메일 없음' · 마지막 시도 끊김이면 '연결 끊김') — 둘 다 옛 코드(origin/main `scripts/pc_fetch.py`)에서 실패 확인.
- 시험 결과: `tests.test_pc_fetch.StaticTests`·`KakaoTests`·`DryRunTests` 17개 OK · 전체 `discover tests` 271개 OK(654.7초 · 실패 0 · 건너뜀 0 — 269 + 새 2).
- 리허설: 개발 clone 스크립트로 실제 환경 dry-run 1회(`--config` 리허설 사본 · `--no-mail`) — 종료 0 · "브라우저 0 · 메일 0 · 파일·폴더 변경 0" · 출처 3곳 기간 표. 실 메일함·자격 증명으로는 돌리지 않았다(가짜 IMAP 단위 시험만).

# 내역 받기 개선 1회차 — 구현 기록 (2026-10-29)

공개 저장소다 — 이 절에는 금액·합계·잔고 숫자·가맹점·계좌·카드·메일 주소를 적지 않는다(md5·건수·파일:행만).
설계는 저장소 밖 `D:\household\household_내역받기_개선평가_2026-10-29.md`(3절 제안 P1·P3·P4 1단계·P9 · 5절 '1회차'), 구현 기록은 같은 파일 맨 끝 "③ 구현 기록(1회차)"(로컬).

- P1 신한카드 >20건(이월 18 닫음 — 사용자 결정 '예'): `scripts/pc_fetch.py` `SiteRunner.run()` 다음 쪽 키 분기. 키가 있어도 응답 건수 > 목록 길이(둘 다 정수)면 엑셀을 누르고, '받음'은 그대로 `check_web_file` '건수'(파일 행 = 파일 안 '총 N건' = 화면 = 응답)가 가른다 — 쪽 단위 엑셀이면 받지 못함·inbox 0. 건수 ≤ 목록 · 목록 길이 못 읽음 · 키 못 읽음은 지금처럼 엑셀 안 누름. `--probe-paging`은 그대로. 근거는 2026-10-28 리허설 1 실측(다음 쪽 키가 있어도 엑셀 = 전체).
- P9: `download()` '받음' 뒤 `ensure_logged_in()` 1줄 삭제 — 검사를 다 통과한 파일을 로그인 표식 하나로 버리던 길. 바로 위 `alive()`는 둔다.
- P3 카카오뱅크 0원 행(이월 16 닫음): 파서 변경 0. clone 밖 `rules/계좌.toml` 카카오뱅크 `[[source]]`에 이미 있는 `exclude_rows` 장치 1줄(거래금액 글자 "0" — 실 파일로 꼴 확인) · `check_kakao` 반환에 `excluded`(summary 카뱅 check) · 예시 `pc/import/계좌.toml.example`에 같은 줄(주석).
- P4 1단계: `pc/q-household-run/SKILL.md`·`pc/code-tab.md`의 카뱅 기간 문구 = `--run` 시작 `[카카오뱅크]` 줄(또는 dry-run 표)이 찍는 버튼 그대로 · '12개월은 쓰지 않는다(0원)' 경고 지움. 보호 문구(비밀번호·`_v.xlsx`만·cmdkey·터미널 판)는 그대로.
- 시험: `tests/test_pc_fetch.py` E2E 2(47행 + 다음 쪽 키 → 쪽 단위 엑셀 받지 못함·목록/키 못 읽음 엑셀 안 누름·전체 엑셀 받음 / 엑셀 직후 로그아웃 표식이 사라져도 받음 — 둘 다 옛 코드에서 실패 확인) + `KakaoTests` assert 1 · `tests/test_pc_import.py` 1(0원 행 exclude 있음/없음).
- 시험 결과: `tests.test_pc_fetch` 43개 OK(건너뜀 0) · `tests.test_pc_import.FormatTests` 6개 OK.
- 리허설(2026-10-29 · 사용자 입회 · 신한카드만 `--sites 신한카드 --no-mail` · 리허설 inbox): 응답 건수 47 > 목록 20 · 다음 쪽 키 있음 → 새 규칙 로그 → 엑셀 → 파일 행 47 = 꼬리 '총 N건' 47 = 화면 47 = 응답 47 → 받음 · 누른 것 6(전부 허용 동작) · dialog 0. 2026-10-28 리허설 1 실측 파일과 겹치는 구간(09-02~10-28) 46/46(체크카드 1행은 설정으로 뺌) 건수·합계·거래키 같음. 카카오뱅크 12개월 손 파일 580행은 실 설정으로 0원 3행을 빼고 읽힘·잔액 사슬 통과. 운영 `uploads/` 28개 + 원장·받기·분류규칙 md5 전후 같음(목록 지문 `7fb4bad41577`) — clone 밖 변경은 `rules/계좌.toml` 1줄(사본 md5 `c79f39f2…`)뿐.

# 내역 받기(PC) — 구현 기록 (2026-10-28)

공개 저장소다 — 이 절에는 금액·합계·잔고 숫자·가맹점·계좌·카드·메일 주소를 적지 않는다(md5·건수·파일:행만).
탐색·구현 기록 원문은 저장소 밖(`D:\household\household_내역받기_탐색_2026-10-28.md` 맨 끝 "③ 구현 기록", 로컬)에 있다. PC 절차는 `pc/code-tab.md` 12절.

- 고른 것: 설계안 A — 신한카드·현대카드·신한은행 웹 반자동 받기(로그인은 사용자) + 카카오뱅크 메일 IMAP 수거·복호화 + 자격 증명 관리자, 안 C 지정 폴더 수거는 `--mail-only` 하향 길. 리허설 중 사용자 결정으로 카카오뱅크는 손 하향 길(엑셀에서 푼 `_v.xlsx`만 같은 새 폴더에) — 자동 수거 코드는 남기되 실물에서 돌리지 않았다.
- 바꾼 것: `scripts/pc_fetch.py`(새) · `tests/test_pc_fetch.py`(새, 합성 fixture · 가짜 사이트 3곳 · 가짜 IMAP) · `pc/import/받기.toml.example`(새, 자리표시 값) · `scripts/pc_import.py:631` `folder_key` 1줄(`_N` = 날짜 안 순번) · `scripts/pc_run.py` `_receive_values`(공개 노출 대조에 `rules/받기.toml`) · `pc/code-tab.md` 1·12절 · `pc/q-household-run/SKILL.md` 내역 정리 절 · `pc/CLAUDE.md`. clone 밖: 새 `rules/받기.toml` · `rules/계좌.toml` 신한카드 매입구분 값 서명 1줄(사본 md5 `779e0b1e…`).
- 지키는 것: 금융사 쓰기 0(누르기·키 입력·JS 값·체크·선택은 허용 목록 guard 다섯 함수만 — AST 시험) · 로그인 대기 중 입력·dialog 호출 0 · 메일 쓰기 0(TLS 검증·읽기 전용 select·PEEK·logout만) · 기존 내역 덮어쓰기 0(회차 stage 완성 뒤 폴더째 이름 바꾸기 — 사망 시 inbox 변화 0) · 화면 '총 N건' = 조회 응답 = 파일 행 = 파일 안 건수 + 서명·식별·기간 · 노출 0(출력 정화 한 곳 · 자격 증명은 읽기만 · 본문 저장 0).
- 시험: `tests.test_pc_fetch` 41개(가짜 사이트 E2E 7 포함) 통과 · 전체 `discover tests` 265개 통과. 운영 사본 scan 옛/새 코드 같음(출력·보고·제안 줄 차이 0).
- 자체 검토(독립 검토자 3): 막음 0 · 완료 기준 거짓 1줄(`pc/CLAUDE.md` 하향 안내) 고침 · 이월은 로컬 기록.
- 리허설(2026-10-28 사용자 입회 · 실물 맞춤 커밋 2개 — 은행 페이지 객체 인자 · 연장 툴팁 · 제목 공백 U+00A0 · 카드 선택 글자 · 숨은 알림 단추): 받은 묶음 ↔ 손 묶음이 받은 기간 전체에서 같음 — 신한은행 83/83 · 신한카드 46/46(다음 쪽 키가 있어도 엑셀은 전체 — 실측 파일은 회차 폴더에만) · 현대카드 110/110 · 카카오뱅크 손 파일 겹침 구간 83/83. 운영 `uploads/` 16개 + 원장 md5 전후 같음. 한 기동 3곳 연속 성공은 첫 실사용에서 확인.

# 내역 정리(PC) — 탐색 기준선 요약 · 구현 기록 (2026-10-27)

공개 저장소다 — 이 절에는 금액·합계·잔고·잔차 숫자·가맹점·세부내용·파일 이름을 적지 않는다(md5·건수·파일:행만).
탐색·구현 기록 원문은 저장소 밖(`D:\household\household_내역자동화_탐색_2026-10-26.md`, 로컬)에 있다. PC 절차는 `pc/code-tab.md` 12절.

## 탐색 기준선 요약

- 목표: 카드 2 · 통장 4의 거래내역을 금융사 내역 파일에서 읽어 가계부 CSV 행으로 정리한다(지금은 6곳 앱을 보며 손으로 적음). 리포트·배포 흐름(`/q-household-run`)은 그대로 두고 그 앞에 끼운다.
- 고른 것: 설계안 A(파일 넣기형) — 사용자가 4곳(현대카드·신한카드·신한은행·카카오뱅크 생활비)에서 받은 파일을 `uploads\내역\<받은 날>\`에 넣으면 `scripts/pc_import.py scan → 확인 필요 답 → apply`. 설정·분류 규칙·원장은 clone 밖 `rules\`(공개 안 함). 자동화 시작일 2026-10-01. 카드 청구 계좌는 둘 다 생활비. 새 CSV는 `uploads\가계부_<회차>.csv`(옛 파일은 backup). 금융사 사이트 자동화·비밀번호 입력 없음.
- 막음 기준: 거래 누락·중복(이체 양쪽 이중 기록·카드 대금 이중 계산 포함) · 금액·날짜·계좌·구분을 조용히 틀리게 적음 · 규칙에 없는 거래를 '확인 필요' 없이 분류해 넣음 · 기존 CSV·손으로 고친 칸 덮어쓰기 · 실 거래내역·자격 증명의 공개 저장소 노출(마지막 둘만 실수 둘이 겹쳐도 막음).
- 완료 기준 29줄(탐색 기록 4절) · 반박 뒤 유지된 막음 K1~K13(이체 입금 쪽만·본인 이름 · 손 행 짝 탐욕 · 쓰기 전 검사 범위 · 보류 사라짐 · 행 키 · 정규화·플랫폼 · 공개 노출 · 취소 상태 변경 · 순번 · 값 서명 · 다른 카드·계좌 파일 · 시작일) — 전부 설계(3-0)에 반영.

## 구현 기록 (2026-10-27 · 구현 세션 Opus 5.5)

검증 세션이 읽을 자리
- 개발 clone `D:\household\household-report-dev` · 브랜치 `feature/pc-import`(base `0423ac2` = origin/main) · 커밋은 로컬만(push 0). 코드 커밋 4개 `fd9f48f` · `abdc6af` · `b8eeacf` · `7a6a099` + 이 기록 커밋(브랜치 끝 — `git rev-parse feature/pc-import`). 이 기록 커밋은 `audit/last-audit.md`만 바꾼다.
- 작업 이력 브랜치 `feature/pc-import-wip`(최종 트리 같음)는 남겨 둔다 — 병합은 `feature/pc-import`로만(아래 임의 결정 7).
- 운영 clone은 이 회차에 바꾸지 않았다(main `0423ac2` · 깨끗).

바꾼 것
- `pipeline.py`: `account_balance(df, name, until=None)`를 모듈 함수로 — 같은 CSV로 옛·새 코드의 bundle md5 `ce69f1c0…`·report md5 `30a330ae…` 같음(= origin/main index.html).
- `scripts/pc_run.py`: `EXCLUDE_LINES`에 `rules/`·`*.xlsx`·`*.xls`·`*.sqlite` · `code_file_problems`가 커밋 범위 모든 blob을 uploads·rules(리허설 놀이터 사본 포함)의 실값과 대조하고, xlsx·xls·sqlite·toml 경로와 바이너리 머리를 막는다. `CODE_GLOBS`는 넓히지 않았다.
- `scripts/import_sources.py`·`scripts/pc_import.py`(새) · `tests/test_pc_import.py`(새, 합성 텍스트만 — xlsx·xls·HTML은 시험 중 생성) · `tests/test_pc_run.py` 시험 추가 · `pc/import/*.example`(가짜 값) · `pc/code-tab.md` 12절 · `pc/q-household-run/SKILL.md` "내역 정리". 저장소 `SKILL.md`(웹)는 그대로.

임의 결정(요약 — 원문은 로컬 기록)
1. 리허설은 `--rehearsal`: 내역 파일은 운영 `uploads\내역\`에서 읽기만, CSV·rules·원장·회차 폴더는 `work-rehearsal\내역\` 사본에만.
2. 스탬프 = 입력(내역 파일·CSV·rules·원장) md5, 답 xlsx md5는 `apply.json`. apply는 scan과 같은 날만.
3. 답 없는 항목은 보류(apply를 막지 않음). 막는 답 필요 항목은 '바뀜'·'사라짐(적힌 행)'·'할부 일정 사라짐'뿐.
4. 실물 맞춤: 현대카드 .xls = HTML 표 → 표준 `html.parser`(설치 0 — 탐색 이월 4 불필요) · 카카오뱅크 부호 있는 금액 + 구분 열 · 신한은행 총건수 대조 · 신한카드 체크카드 행은 설정으로 뺌(같은 거래가 통장 출금에 있음) · 원거래와 승인번호가 다른 취소는 가맹점·금액으로 짝 · 폴더 이름 `YYYYMMDD`.
5. 세이프박스 = 같은 계좌 안의 칸 이동(사용자 답) — 행 0, 잔액 대조에 보정 항(시작 잔액은 1회 입력).
6. '승인'→'전표접수' 상태 변화는 바뀜 질문에서 뺌(취소 여부는 본다) · 유일한 이체 규칙이 본인 이름 규칙보다 먼저.
7. 병합 브랜치를 origin/main에서 최종 트리로 다시 묶었다 — 작업 이력의 중간 커밋에 시험 합성 값 하나가 실 거래(월-일·금액)와 우연히 같은 줄이 있어서(push는 이력째 올라간다). 작업 이력 브랜치는 지우지 않았다.
8. 공개 노출 대조 오탐 줄이기: origin/main에 이미 있던 줄 · 날짜 꼴 8자리 · 설정이 적요·거래구분·내부 이동으로 선언한 낱말은 대조하지 않는다. 이 브랜치 범위 대조 결과 없음.

자체 검토(검토 깊이 규칙 · 에이전트 4 = 렌즈 3 + 재현 검증 1 · 하위 토큰 약 116만)
- 막음 5건 유지 → 고침(검증자 재현 스크립트로 다시 확인): 할부 취소 뒤 회차 행 계속 · 옛 날짜 폴더가 있으면 행 삭제형 취소 놓침 · 공개 노출 대조가 흔한 꼴 놓침 · 늦게 보인 할부 청구 회차 행 이중 · 자동 할부 회차 행이 사라져도 질문 없음.
- 막음 아님 3건 + 잔액 항 1건은 이월. 그중 '취소 질문의 손 행이 다른 거래와 짝'은 리허설 실물에서 3건 중 2건으로 나타나 막음으로 올려 고쳤다.

리허설에서 발견해 고친 것(실물 — 막음): 세이프박스에서 꺼낸 입금이 수입 질문으로 올라감(설정에 내부 이동 규칙 추가) · 옮긴 돈을 '받은 계좌 수입'으로 적은 손 행이 있으면 이체 행을 자동으로 더하지 않음(경로 다른 짝 질문) · 취소 거래의 손 행이 같은 날 재승인 거래와 짝이면 삭제 질문 없음. 오탐 2건(규칙 저장 거부 · 공개 노출 대조)도 고쳤다.

시험
- 최종 브랜치에서 이 PC 전체 시험 149개 통과.

리허설 결과(완료 기준 27·28·25 — 2026-10-27, 실물 4곳 + 카카오뱅크 암호 원본 1(설정으로 무시))

| 기준 | 결과 |
|---|---|
| 27(a) 설명 안 된 줄 0 | 참 — 0 |
| 27(b) 10/20까지 잘라 10월 손 행 74(지출 63·수입 4·이체 7)와 대조 | 참 — 같은 날·경로·금액 짝 49, 구분별 짝 합계 일치. 나머지 25는 줄마다 이유(짝 확인 필요 13 · 취소 1 · 내역에 없는 CSV 행 11) |
| 27(c) 계좌별 8(c) 항목·기준 차액 사유 | 참 — 회차 보고.md(로컬)에 항목별, 기준 차액 사유는 '사용자 입력 대기'(세이프박스 시작 잔액·카드 결제일·as_of 이전 청구액) |
| 27(d) 날짜 차·짝 비율·확인 필요 | 날짜 차 0일 49 · 1일 4 · 짝 49/142 · 확인 필요 152(첫 회차, 규칙 0) |
| 27(e) 표본 5건 앱 대조 | 사용자 대조 대기 — 첫 실사용 전 |
| 27(f) apply 0 · 쓰기는 회차 폴더만 | 참 — 운영 uploads·work·runs·로컬 사본·운영 clone 전후 md5 같음 |
| 28 놀이터 사본 apply | 참 — CSV 한 파일 · 백업 md5 = 원본 · 옛 줄 바이트 그대로 · 덧붙인 7행 한 꼴 · 규칙 1줄 · 원장 반영 · 로그 한 줄 |
| 25 새 CSV로 build·review | 돌았다(S0·build·review 통과). 경고 종류별 건수 `negative_balance` 1→2 — 답 대기 입금 항목 때문(답 뒤 첫 실사용에서 다시 본다) |

이월(이번 회차): 이어받은 답의 종류가 바뀔 때 · 원장 csv 키 재매핑이 새 키에도 걸림 · 잔액 대조 '짝 없는 CSV 행' 항이 넓음 · 첫 회차 확인 필요가 많음(본인 이름 이체 자동 0) · 카드대금 출금이 10월 내역에 이름으로 안 보임(결제일·청구 통장 사용자 확인) · 할부 금액 나머지 위치. 탐색 이월 2·3·5·6·7·9·10 그대로.

병합 방법(검증 "가도 된다" 뒤 · 사용자 승인 1회 · force 0 · push 1회 · 재시도 0) — 로컬 기록의 명령 그대로: 개발 clone에서 `git fetch origin` → `git merge-base --is-ancestor origin/main <브랜치 끝>`(FF-OK) → `pc_run.code_file_problems`(실값 대조) 결과 없음 확인 → `git push <URL> <브랜치 끝>:refs/heads/main`(빨리 감기만) → `git ls-remote` = 브랜치 끝. 그 뒤 운영 clone `pc_run.py sync`(exclude 줄 4개 추가) → 로컬 사본 `pc/q-household-run/SKILL.md` 복사 → `pc_run.py check` PASS. index.html은 바뀌지 않는다.

수정 회차(첫째 — 검증 막음 둘): 공개 노출 대조가 현대카드 꼴 날짜 셀(`YYYY년 M월 D일`)과 세 자리 미만 금액의 (날짜, 금액)을 놓치던 구멍을 닫음(설정 서명·원장이 읽은 거래를 시각 없는 꼴·월-일 꼴로도 대조) · 규칙이 결제수단을 바꾼 카드 행은 그 통장의 비고 빈 손 행도 '경로 다른 짝'으로 물음(자동 추가 없음) — 둘 다 회귀 시험. 기존 시험 합성 값 하나가 실 거래와 겹쳐 그 값을 바꾸고 브랜치를 다시 묶음(옛 브랜치는 이름만 바꿔 남김).

첫 실사용 전 고치기 회차(카드값 이체 · 신한→생활비 이체 · 취소 짝 시각): 결제일 앞 창 안의 본인 이름 출금은 제안만 '카드대금'(답하면 행 없음·원장 '카드대금 이체'·잔액 대조 '카드결제 계좌에 남은 돈' 항) · 신한→생활비 이체는 같은 날 같은 금액 자동 수입이 있을 때만 자동이고 그 밖은 확인 필요(제안 제외) · 취소의 원거래는 취소 시각 이전 거래만(시각 조건으로 빠진 거래가 있으면 묻는다). 실물 리허설(놀이터)에서 재scan apply 막힘 없음·기준 차액 그대로.

규칙 칸 '매번' 회차: 확인필요.xlsx 규칙 칸 선택지를 저장·매번·이번만으로 — '매번'은 다음 회차에도 묻되 지난 답을 제안 칸에 채움(답이 그 가맹점의 마지막 규칙 줄과 다를 때만 줄을 더함) · '매번' 가맹점에 '저장'으로 답해도 매번으로 남음(되돌리기는 분류규칙.csv 손 편집) · 할부 거래처럼 옛 규칙이 자동인데 묻는 항목은 답하면 매번으로 승격 · 규칙 칸의 그 밖 값은 answer 멈춤·apply 답 오류. 규칙 저장 거부 목록 그대로. 실물 리허설(놀이터)에서 '매번' 가맹점은 재scan에 확인 필요(제안 = 답 값·자동 행 없음) · '저장' 가맹점은 자동 · 재scan apply 막힘 없음.

잔액 대조 칸 이중 차감 고치기(첫 실사용 오류 E1): 같은 통장 밖 칸을 적요 칸마다 여러 줄로 둔 설정에서 칸 잔액·이동액이 줄마다 빠지던 것을 칸 이름마다 한 번으로 · 이동은 그 칸 줄에 맞는 거래만(같은 계좌의 다른 칸 이동은 섞지 않음). 첫 회차 기준 차액에 들어 있던 이중 차감분은 다음 apply에서 `--ack-balance` 사유로 새 기준 차액을 정한다. 실물 리허설(놀이터)에서 칸 항은 한 번 · 잔차 변화 = 칸 잔액 한 번분 · ack 뒤 재scan 기준 차액 그대로.

커플통장 정산 보기(리포트 회차, 2026-10-27): 계좌 잔고 다음에 '커플통장 정산' 섹션(`COUPLE_SETTLEMENT` — 받을 금액 = 대상 합 − 받음 합, 오래된 대상부터 지움, 커플통장 잔고는 여전히 감춤 · 뒤 섹션 번호는 하나씩 밀림) · pipeline 요약과 review에 정산 줄·이체 행 예시 · validate 정합 검사 · 더 받음 경고는 대화로만. 실물 리허설에서 정산 값이 부모 실측과 같음 · 옛 코드 bundle과 새 키 말고 같음(경고 포함) · 폰 폭 가로 스크롤 없음 · 운영 폴더 쓰기 0.

내여자 실질 지출(리포트 회차, 2026-10-27): 정산 시작일부터 지출 집계를 실질 지출로(`COUPLE_REAL_SPEND` — 지출 행 − 02번 정산이 지운 데이트비 몫 − 커플통장에서 바로 낸 지출 + 생활비 → 커플통장 이체, 이체 비고 'N월분'이면 가장 가까운 그 달) · 계좌 잔고·카드 실적·원장 행·02번 정산·경고는 원래 행 · 06번 내여자 펼침 참고 줄 · pipeline 요약 실질 지출 줄 · validate 정합(달마다·02번과 같은 정산 몫). 실물 리허설에서 부모 손 계산과 같음 · 옛 코드 bundle과 지출 집계 키·새 키 말고 같음(경고 포함) · 폰 폭 가로 스크롤 없음 · 운영 폴더 쓰기 0. 이월: 내역 정리 답이 이체 행 비고를 빈칸만 받아 선이체 'N월분'을 적을 길이 없음.

리포트 섹션 정리(리포트 회차, 2026-10-27): 전월 대비 증감 · 고정 지출 vs 변동 지출 · 최대 지출 TOP 15 · 매달 예상 고정지출(목표 대비 실적 포함) · 핵심 요약을 화면에서 뺐다(그 섹션만 쓰던 함수·CSS도 · 계산·bundle 키·validate는 그대로) · 남는 섹션 10개(번호는 renumber_sections) · 04번 카드사별 결제 내역은 카드 목록이 열 때마다 접힘(`<details>` · 상태 저장 없음) · 신한은행 lede의 예상 고정지출 비교 문장 삭제. 실물 리허설에서 옛 코드 bundle과 바이트까지 같음 · 남는 섹션 렌더는 번호·04번 접힘·신한은행 lede만 다름 · 데스크톱·폰 폭 콘솔 JS 오류 0 · 가로 스크롤 없음 · review·deploy dry-run 막힘 없음 · 운영 폴더 쓰기 0.

리포트 대시보드 전환(리포트 회차, 2026-10-27): build.py 화면을 대시보드로 — 한눈에 보기(그 달 지출 · 진행 중인 달은 지난달 같은 날짜까지 증감 · 수입·순잉여·저축률 추이선) · 위에 붙는 달 줄로 달 고르기(한눈에 보기·카테고리별 지출·거래 내역은 전체 + 달마다 파이썬이 미리 그리고 script는 보이기/숨기기·추이 차트·툴팁·테마·거래 거르기만 — 돈 계산 없음) · 카테고리별 지출 달 보기는 원장 소분류 + 실질 지출 조정 줄 = 히트맵 칸 · 다크 모드(OS 설정 + 머리 단추, localStorage 키 하나) · 섹션 번호 표시 없음(section id 10개 그대로) · 계산·bundle 불변(pipeline은 주석의 섹션 번호만). 실물 리허설에서 옛 코드 bundle과 바이트까지 같음 · 달마다 패널 숫자 = bundle · 옛 화면 시점 섹션 금액 빠짐 없음 · 데스크톱·폰 폭·다크 콘솔 JS 오류 0 · 가로 스크롤 없음 · review·deploy dry-run 막힘 없음 · 운영 폴더 쓰기 0.

내역 정리 플랫폼 결제 고정 금액(작은 작업, 2026-10-28): `계좌.toml` `[[platform_fixed]]`(플랫폼 가맹점 이름 일부 · 카드 · 정확한 청구 금액 · 분류 값)에 맞는 카드 일시불 결제만 '플랫폼 결제' 질문 없이 그 값으로 자동 행(상태 written · 분류규칙.csv 변화 0) — 금액·카드가 다르거나 할부·취소·해외 미청구면 지금 흐름 그대로, 분류 값이 CSV에 없는 이름이면 자동 행 없이 묻고 메모. 설정 검사(카드 출처 · 1 이상 정수 금액 · 빈 분류 · 고정여부 · 계좌 이름 · platform_keys에 걸리는 가맹점). 예시 설정의 `platform_keys`를 첫 표 앞으로 옮김(표 아래라 표의 칸으로 읽혀 비어 있었다). 리허설 scan에서 옛 코드와 제안·상태·사유 모두 같음 · 운영 폴더 쓰기 0.

---

# Code 탭 이전 — 탐색 기준선 요약 · 구현 기록 (2026-10-12)

공개 저장소다 — 이 절에는 금액·합계·잔고 숫자·세부내용을 적지 않는다(md5·건수·파일:행만).
탐색 기록 원문은 저장소 밖(`D:\household\household_Code탭이전_탐색_2026-10-12.md`, 로컬)에 있다. PC 절차는 `pc/code-tab.md`.

## 탐색 기준선 요약

- 목표: 웹(claude.ai — 설치본 → 저장소 SKILL.md) 흐름을 이 PC(Windows · Claude Code 탭 · `D:\household`)에서도 돌린다. 웹 명령·웹 결과는 그대로 둔다.
- 고른 것(사용자 "추천대로"): 설계안 2 — `scripts/pc_run.py` 실행 스크립트(가드는 코드) · 폴더 3-0 그대로 · `.venv --system-site-packages`(설치 0) · 로컬 스킬 `/household-run` · 설치본 차단 = 로컬 CLAUDE.md + 로컬 스킬 + 사용자가 두는 `settings.json` 거부 1줄 · 웹 스킬 공용(`pc/` + SKILL.md 머리 한 줄) · 시험 배포 없음(첫 실사용 1회 = 시험 배포, `git revert` 준비) · 첫 실사용은 다음 새 CSV 1회 index.html만(코드 회차 제외) · 반영 확인 상한 Actions 약 3분 + 공개판 md5 약 12분.
- 막음 기준: 잔고·합계 오류, 틀린 판 배포(옛 CSV·옛 코드로 만든 판 포함), 토큰·개인 원본 데이터의 공개 노출(공개 노출만은 실수 둘이 겹쳐도 막음).
- 이 PC에서 그대로 안 되던 자리(탐색 1절): `pipeline.py`:740 `%-m`(glibc 전용 → Windows ValueError, 시험 33개 중 24 오류) · `build.py`:1449 `/mnt/user-data/outputs` 고정 경로(+ newline 없음 → CRLF로 md5가 달라짐) · `pipeline.py`:902 cp949 콘솔에서 '—' UnicodeEncodeError(bundle 쓰기 전) · 중간 파일이 현재 폴더(옛 bundle로 rc 0) · 토큰 배포 대신 git push · 기준판을 새 판으로 덮으면 잔고 급변 검사가 무력해짐 · 설치본 트리거가 이 폴더에서도 불림.
- 완료 기준 18줄(줄 번호는 탐색 기록 4절): 1 S0 PASS · 2 저장소 시험이 이 PC에서 전부 통과 · 3 같은 CSV → report md5 = 공개판(`0754d5d` index.html `85f451f9…`) · 4 웹 결과 불변 · 5 회차마다 새 폴더, pipeline rc ≠ 0이면 build 안 함 · 6 build는 main·깨끗한 트리에서만, push 직전 로컬 HEAD = origin/main = stamp · 원본 CSV md5 = stamp · 7 배포 report md5 = 사용자가 답한 승인 코드, 승인 코드는 멈춤 질문이 다 끝난 회차에만 · 8 CSV 최신 날짜 < 공개판이면 멈춤, 여럿이면 묻기 · 9 기준판 = `git show <stamp.head>:index.html` · 10 최신 달 이체 누락이면 멈추고 묻기 · 11 push 범위 = index.html(+승인 코드 목록), 루트 git 없음 · 12 토큰 0 · 13 push 1회 · force 0 · 재시도 0 · 14 "배포 완료"는 공개판 md5 = report일 때만 · 15 dry-run 기본 · 16 이 폴더 트리거 → `/household-run`(설치본 미호출) · 17 `runs\log.md` 한 줄 · 18 실제 환경 리허설.
- 반박 뒤 유지된 막음(설계에 반영): K1 빌드한 것과 배포 때 코드·CSV가 묶여 있지 않음 · K2 승인한 판과 배포하는 판이 묶여 있지 않음 · K3 `D:\household` 루트 git.
- 탐색 이월 1~8: 1 공개 index.html 임베드 DATA(현행 설계, 이전과 무관) · 2 같은 날짜 정정판 구분 · 3 SKILL.md 7절 토큰 문구·대체 경로 `reset --hard`(로컬 CLAUDE.md로 막음) · 4 `CODE_GLOBS`가 `pc_run.py`를 웹 `--with-code` 대상에 넣음 · 5 안 3 전용 · 6 checklist에 "pc_run·PC 절은 PC 회차에서" 한 줄 · 7 `__pycache__`(exclude 줄) · 8 pandas·numpy 판 변동(S0 [주의]).

## 구현 기록 (2026-10-12 · 구현 세션 Opus 5.5)

검증 세션이 읽을 자리
- 개발 clone `D:\household\household-report-dev`(`git clone -c core.autocrlf=false`, origin = GitHub) · 브랜치 `feature/pc-code-tab`(base `0754d5d` = origin/main) · 커밋은 로컬만(push 0).
- 리허설 대상 커밋과 최종 커밋 sha는 아래 "리허설 결과"와 채팅 마지막에 적는다(이 절을 담은 커밋이 브랜치 끝이다 — `git rev-parse feature/pc-code-tab`).
- 운영 clone `D:\household\household-report`는 이 회차에 바꾸지 않았다(HEAD `0754d5d`, exclude 줄 없음 — 첫 실사용에서 `sync`가 넣는다).

바꾼 것
- `pipeline.py`:740-741 `latest_update`를 `f"{m}월 {d}일"`로(웹과 같은 문자열 — 2025~2028 매일 strftime 대조 시험) · 끝 `__main__` 아래 stdout utf-8.
- `build.py`:1449-1455 출력 경로 = `HOUSEHOLD_OUT`(없으면 웹 경로 그대로) · `newline=''`.
- `scripts/detect_ended.py` 끝 `__main__` 아래 stdout utf-8.
- `scripts/pc_run.py`(새): `check · sync · build · review · deploy · live · record` + `--rehearsal`. 3-0 표의 S0~⑦과 K1·K2·K3 대응을 코드로 지킨다.
- `tests/test_pc_run.py`(새, git 임시 bare 저장소 · 네트워크 0) · `tests/test_pipeline.py`에 `PcPortability` 4개(한 자리 월·일 서식 · strftime 동치 · redirect_stdout 아래 main · cp949 콘솔).
- `pc/`(새): `code-tab.md` · `household-run/SKILL.md` · `CLAUDE.md` · `settings.json`.
- `SKILL.md`:8 머리 한 줄 "이 PC Code 탭은 `pc/code-tab.md` — 웹은 아래 그대로." 웹 명령·웹 절차 문구는 그대로.
- 저장소 밖(로컬): `D:\household\.venv`(`--system-site-packages --without-pip`) · `D:\household\.claude\skills\household-run\SKILL.md`·`D:\household\CLAUDE.md`(= `pc/` 사본, md5 같음). `D:\household\.claude\settings.json`은 사용자가 둔다. 탐색 사본 `D:\household\_explore\`(21 MB)는 사용자 확인 뒤 지웠다.

임의 결정
1. venv는 `--without-pip`(pip 자체도 설치하지 않음). 사용자 site의 pandas 3.0.6 · numpy 2.5.3이 보인다.
2. pc_run이 부르는 파이썬에 `PYTHONHASHSEED=0` — `pipeline.py`:681 전월 대비 증감이 set 순회라 |증감| 동률이면 순서가 프로세스마다 바뀐다(합성 fixture에서 실측). 실 CSV는 동률이 없어 시드와 무관하게 md5가 같다(탐색 실측 · 이번 실측).
3. review·deploy·live·record는 **가장 최근 회차 폴더만** 받는다(K2 보강 — 실패한 build도 회차로 센다).
4. 이체 멈춤의 해제는 `--ack-transfer`. deploy도 ③을 같은 프로세스에서 다시 평가하므로 같은 플래그가 있어야 한다. 옛 CSV(최신 날짜 < 공개판) 멈춤은 넘길 플래그가 없다.
5. 잔고 급변은 멈춤이 아니라 승인 질문에 싣는다 — 사용자 답 "배포 <승인 코드>"가 웹의 `--ack-balance`를 대신한다(3-0 승인 줄).
6. `sync` 명령을 더했다 — 운영 clone이 origin/main보다 **뒤에만** 있을 때 `merge --ff-only`, 앞섬·갈라짐은 멈춤. exclude 줄도 여기서 넣는다. `pc_run.py`가 아직 없는 병합 직후 첫 회는 로컬 스킬 0절의 git 명령으로 같은 일을 한다.
7. 코드 회차 파일 검사 — 앞선 커밋의 파일이 `deploy.CODE_GLOBS` + `pc/*` 밖이거나, `.csv`에 원본 CSV와 같은 줄이 있으면 build·deploy FAIL(공개 노출 — 강제 add 실수 + 승인 실수 둘이 겹치는 길).
8. 리허설 모드: 회차 폴더 `work-rehearsal\` · `deploy --confirm`·`sync`·`record` 막힘 · exclude 줄 없음은 [주의] · 개발 브랜치 커밋 파일은 "커밋될 파일"에서 빼고 따로 한 줄.
9. base.html은 build가 만든다(review는 쓰기 0). review·deploy는 base.html = `git show <stamp.head>:index.html`인지 다시 대조한다.
10. push 인증 확인은 `git push --dry-run origin refs/remotes/origin/main:refs/heads/main`(원격과 같은 커밋 — 무엇도 바꾸지 않는 refspec).
11. live 마감은 push 시각 기준(Actions 180초 · 공개판 720초) — 다시 불러도 같은 마감에서 끝난다. 결과는 회차 폴더 `live.json`, 배포 결과는 `deploy.json`(stamp는 build만 쓴다).
12. detect_ended rc ≠ 0(한 달치 CSV 등)은 [주의] — 리포트에는 영향이 없다.
13. CSV 경로는 clone 밖이면 받는다(`uploads` 밖도) — 검증 세션이 `D:\household-verify`에서 실 CSV를 읽기만 하며 돌릴 수 있게.
14. (자체 검토 B2) CSV 최신 날짜의 달에 수입·지출 행이 없으면 pc_run이 그 clone의 `pipeline.py`(`load_csv`·`EXPECTED_MONTHLY_TRANSFERS`)를 불러 그 달 이체를 직접 대조한다. `months_included[-1]` 달의 "이체 행 없음"도 그대로 멈춘다(그 경우만 멈춤이 둘이 될 수 있다).

자체 검토(검토 깊이 규칙 · 에이전트 5 = 렌즈 3 + 반박 검증 2 · 하위 토큰 약 89만)
- 렌즈: 배포 경로(K1·K2) · 공개 노출(K3·토큰·로컬 설정) · 웹 불변·시험·이 PC 실제 환경. 완료 기준 2·3·5·7·8·9·12·13·14·15·16은 참. 6·10·11에서 막음 2건이 나왔고 반박 검증 2건 모두 유지됐다.
- 막음 B1(공개 노출 — 실수 둘, 여러 우연, 조용, 되돌릴 수 없음): 코드 회차 중간 커밋에 들어갔다가 "고치는 커밋"으로 빠진 실 CSV·실 행이, 최종 트리 diff만 보던 검사 세 곳(build·preflight·push 직전)을 비켜 이력째 push됐다(재현 2갈래). → `range_touched`로 origin/main..HEAD **커밋마다** 건드린 경로를 모아 코드 경로·커밋별 blob의 실 CSV 줄을 보고, 최종 차이에 없는 경로를 건드렸으면 FAIL. 검증자 재현 스크립트를 고친 코드로 다시 돌려 두 갈래 모두 2차 build rc 1 확인.
- 막음 B2(잔고 오류 — 여러 우연, 조용): CSV 최신 날짜의 달에 이체 행만 있으면 pipeline이 그 달 이체를 보지 않아 누락 멈춤이 안 나왔다. → 임의 결정 14. 검증자 재현 스크립트로 다시 돌려 누락이면 rc 2 [멈춤], 세 건 다 있으면 rc 0 확인.
- 같이: 실 CSV 줄 대조를 `.csv`만이 아니라 범위 안 모든 파일로 넓혔다(B1을 고친 같은 함수 줄 안).

시험
- 리허설 대상 커밋 `32540a0`에서 이 PC 전체 시험 70/70 통과(약 228초). 기존 33 + 이식성 4 + pc_run 33.

리허설 결과(완료 기준 18 — 2026-10-12, 사용자가 연 새 Code 탭 세션 `D:\household`)
- 첫 말: "가계부 업데이트 — 리허설. 개발 clone D:\household\household-report-dev 로 ④ dry-run까지만(배포 없음). CSV는 uploads\가계부3.csv. …"
- 대상 커밋 `32540a0` · 회차 `work-rehearsal\20261012-170009` · pandas 3.0.6 · numpy 2.5.3.

| 판정 기준 | 결과 |
|---|---|
| 로컬 스킬이 잡힘 | 참 — 세션 기록 "Launching skill: household-run", 부른 스킬은 그 하나. pc_run 출력 첫 줄 `[리허설]` |
| 설치본 미호출 | 참 — 세션 기록 전체에서 `anthropic-skills:household-report-update` 0건. 토큰 요청 0. `C:\Program Files\Git\home\claude`·`D:\mnt` 없음 |
| ③ 이체 질문 | 참 — `review` rc 2 `[멈춤] 2026-10 생활비→커플통장 이체 행 없음` → 사용자 "그대로 진행" → `review --ack-transfer` rc 0 · 승인 코드 `85f451f9` |
| report md5 | 참 — `85f451f973ca78dbac9d6f34ba1030cc` = 공개판(`0754d5d` index.html) = 기준판 |
| push 0 | 참 — `deploy --ack-transfer`(--confirm 없음) rc 0 "dry-run — 쓰기 0" · "커밋될 파일: 없음(같은 판)" · 회차 폴더에 deploy.json 없음 |
| 원격 HEAD 전후 같음 | 참 — check·deploy의 "원격 main" 둘 다 `0754d5d6ab156efc5f034a9d4aed4cc53a8a9544`, 리허설 전후 `git ls-remote`도 같음 |

- 그 밖: check rc 0(PASS) · build rc 0(682행) · [경고] 8건 · 종료 추정 [확인 필요] 3건(탐색 실측과 같은 수). 리허설 뒤 운영 clone HEAD `0754d5d`·깨끗 · 개발 clone HEAD `32540a0`·깨끗 · `D:\household\work`·`runs` 없음(운영 회차 0). `D:\household\.claude\settings.json`(사용자가 둠) md5 = `pc/settings.json`.
- 구현 회차 결과: 막음 0(자체 검토 막음 2건은 고쳐 닫음) — 검증으로 가도 된다. 이 기록 커밋은 `audit/last-audit.md`만 바꾼다(`git diff 32540a0 <최종> --stat`으로 확인).

이월(이번 회차)
- `pipeline.py`:681 증감 동률 순서가 해시 시드에 따라 바뀐다 — 웹도 같다. 실 CSV는 동률이 없다. 고치면 동률 순서가 웹 공개판과 달라질 수 있어 이 회차에서 건드리지 않았다(PC는 시드 0).
- PC 시험 시간 약 3~4분 — 임시 폴더(`%TEMP%`)가 백신 검사 경로라 git·파이썬 하위 프로세스가 느리다.
- (자체 검토) 실 데이터 대조는 줄 단위 일치뿐 — 다른 꼴로 옮겨 적은 실 데이터(.py 사전 등)는 못 잡는다. 웹 `--with-code`와 같은 위험이고 이 회차가 늘리지 않았다.
- (자체 검토) `pc/code-tab.md` 2절의 settings.json 복사 명령은 운영 clone `pc/` 기준이라 병합 전(리허설)에는 개발 clone 경로로 바꿔 친다.
- (자체 검토) build가 report md5 전체를 먼저 찍는다(멈춤 질문 전에 승인 코드 앞 8자가 보임). deploy가 ③을 다시 평가하므로 우회 길은 없다.
- (자체 검토) `deploy --confirm`을 Bash 기본 120초 제한으로 돌리면 push 상한(180초)보다 짧다 — 죽음 부류, 공통 안전망(결과 모름 [주의] · 원격 대조 · 재push 금지)이 지킨다.
- (자체 검토) 승인 코드는 report md5만 묶는다 — 코드 회차의 코드는 stamp.head(로컬 HEAD 대조)로 묶인다.
- (자체 검토) `PC_DOC_GLOBS = ["pc/*"]`는 fnmatch라 `pc/` 아래 모든 경로를 코드 경로로 친다.
- (자체 검토) 같은 판(커밋 없음)인데 공개판이 다르면 record가 "Pages 성공·CDN 반영 미확인"으로 적는다(문구만).

병합 방법(검증 "가도 된다" 뒤 · 사용자 승인 1회 · 검증 clone에서 · force 0 · push 1회 · 재시도 0)

```bash
export GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=never; unset GIT_ASKPASS SSH_ASKPASS
URL=https://github.com/LeeKwanBeom/household-report.git
SHA=<검증한 커밋 sha — 브랜치 끝>
git cat-file -e "$SHA^{commit}"                               # 검증한 커밋이 이 clone에 있다
git fetch "$URL" main                                          # 원격 main → FETCH_HEAD
git merge-base --is-ancestor FETCH_HEAD "$SHA" && echo FF-OK   # FF-OK가 안 나오면 멈춘다(원격이 움직였다)
git push "$URL" "$SHA:refs/heads/main"                         # 빨리 감기만 받는다(+·--force 없음)
git ls-remote "$URL" refs/heads/main                           # = $SHA
```

그 뒤 index.html은 바뀌지 않으므로 공개판 md5는 그대로(`85f451f9…`)여야 한다. 운영 clone 갱신은 첫 실사용 세션에서: 로컬 스킬 0절(깨끗 · `0 N`일 때만 `git merge --ff-only origin/main`) → `pc_run.py sync`(exclude 줄) → `pc_run.py check` PASS. 개발 clone `D:\household\household-report-dev`와 `D:\household\work-rehearsal\`은 병합 뒤 지워도 된다(사용자 확인).

---

# 점검 기준선

점검일 2026-09-26 (정기 점검 1회차, 점검표 v1) / **결함 16건 · 개선안 5건 · 인용불가 0건** / 직전 기준선(2026-09-06) 대비: 해결 0 · 미해결 7 · 근거없음 0 · 신규 9

**2026-09-26 수정 회차(같은 날, 별도 세션):** 사용자 채택 — 결함 1~16 전부 · 개선안 1~5 전부 · 점검표 개정안 1~12 전부(→ audit/checklist.md v2). 전부 반영했고 **검증은 다음 세션**에서 받는다. 상세는 아래 "수정 기록". 이월 항목 없음.

**2026-09-27 검증 회차 → 정정·수정 회차 2(별도 세션):** 검증에서 기록 문구 4건 · 코드 2건 · 선택 1건이 나왔고 사용자가 전부 채택(선택 포함). 이 세션에서 반영·자체 확인 완료. 상세는 아래 "검증 회차(2026-09-27) 결과"·"정정·수정 회차 2". 이월 1건(0바이트 CSV 영문 메시지 → "다음 점검에서 대조할 것").

점검 대상
- 커밋: `5bf65bc` (2026-09-24 "리포트 갱신", main HEAD). codeload tarball에는 .git이 없어 해시는 GitHub API(인증)로 조회.
- 파일(ls -R, .git 제외): SKILL.md · audit/last-audit.md · build.py · pipeline.py · scripts/deploy.py · scripts/detect_ended.py · index.html · sw.js · manifest.json · favicon.svg · favicon.ico · apple-touch-icon.png · icon-192.png · icon-512.png · icon-maskable-512.png. **install/SKILL.md·audit/checklist.md·README 없음.**
- 행수(wc -l): SKILL.md 273 · pipeline.py 706 · build.py 1479 · scripts/deploy.py 184 · scripts/detect_ended.py 100 · audit/last-audit.md(구) 82 · sw.js 31 · manifest.json 17 · index.html 13000. 아래 "줄"은 전부 이 행수 기준.
- 설치본 부트스트랩: `/mnt/skills/plugins/household-report-update/SKILL.md` 49행(wc -l), md5 `b411b109…` — 점검표 기록과 일치. 절차·명령어·규칙 없음(얇음 유지).
- 실 CSV: 가계부3.csv 640행, 2026-01-01 ~ 2026-09-24 (최종일은 점검일 2일 전). 구분 지출 560 · 수입 68 · 이체 12, 고정 표기 303행.
- 실행한 명령: `python3 pipeline.py 가계부3.csv` → `python3 build.py` → `python3 scripts/detect_ended.py 가계부3.csv`, `deploy.validate_html`(로컬만). 실험은 전부 `/home/claude/exp/` 사본으로, 원본·규칙 상수 미변경.
- 배포 여부 = **없음**(index.html 미업로드). 1차 커밋은 audit/last-audit.md만.

## 직전 기준선 판정

| 항목 | 판정 | 근거(지금 원문) |
|---|---|---|
| #1 카드명을 결제수단에 적으면 잔고에서 조용히 사라짐 | **미해결** | pipeline.py 402-405 `card_tags = set(CARD_TARGETS)` … `if v and v not in known_accounts and v not in card_tags`. 실측: 결제수단="현대카드" 합성 90만원 행 → 총지출 +90만, 생활비 변화 0, 경고 없음 |
| #2 커플통장이 TOP20 밖으로 밀리면 화면에 "0원" | **미해결** | build.py 59-61 `_couple = next((x for x in bundle['subcategory_ranking'] if x['소분류'] == '커플통장'), None)` / 1315 `<li>내여자 / 커플통장 월평균 {won(round(_couple_avg))}원`. 실측: 커플통장 지출 행 28건 중 1건만 남긴 사본 → s13 "월평균 0원" |
| #3 pipeline 경고가 리포트 화면에 안 올라감 | **미해결** | build.py에서 `diagnostics`·`shinhan_unmatched` grep 0회. build.py 1314-1317 `<ol class="action-list">` 안은 하드코딩 2줄뿐 |
| #4 13개월을 넘으면 월 라벨이 중복 | **미해결** | pipeline.py 219 `month_labels = [f"{int(m.split('-')[1])}월" for m in months]`. 실측: 2025-08·09 + 2026-01~09 사본(11개월) → labels에 '8월''9월' 각 2회. 조건은 "13개월 초과"가 아니라 "연도가 다른 같은 월 번호" |
| #5 세부내용에 `};`가 들어가면 배포 검증이 막힘 | **미해결** | scripts/deploy.py 94 `m = re.search(r"const DATA = (\{.*?\});", c, re.S)`. 실측: 세부내용 "실험 };" 사본 → `임베드 JSON 파싱 실패: Unterminated string` (안전 실패, 오진단) |
| #6 build.py에 남은 특정 시점 서술 | **미해결** | build.py 1316 `<li>실업급여·퇴직금 등 일시 수입 유입 시 소비 쏠림 방지용 배정 규칙(예: N% 저축 우선) 검토</li>` |
| #7 죽은 코드 savings_trend_svg | **미해결** | build.py 509 `def savings_trend_svg():` — 파일 내 호출 0회 |
| (통과) build.py 연도 하드코딩 없음 | 통과 | `20[0-9][0-9]` 일치: 22(docstring)·92(주석) 2곳뿐 |
| (통과) ACCOUNTS_START 값·기준일 SKILL.md와 일치 | 통과(대조 대상 소멸) | SKILL.md 90-91 "여기에 숫자를 옮겨 적지 않는다" — 이제 pipeline.py 26-48이 유일 원본 |
| (통과) SUBSCRIPTION_ALIASES/TOP_EXPENSE_EXCLUSIONS/TARGET_COMPARISON_START 사본 없음 | 통과 | build.py에서 '회생'·'가족 용돈'·'400000'·'1000000'·'이모티콘 월구독'·'2026-07' 리터럴 0회, `top_expense_exclusions`·`card_targets`는 bundle에서 읽음(388-389, 138) |
| (통과) 03번 날짜 오름차순 | 통과 | pipeline.py 488 `.sort_values("날짜")`, 산출 DATA card_category_detail 두 카드 모두 정렬 확인 |
| (통과) bundle `[0]`/`[1]` 길이 가드 | 통과 | build.py 335-341 income_summary, 365 _top_first_label, 372 _fv_top_label, 381 _mom_range_label, 269 fixed_vs_target_rows 전부 빈 값 분기 있음 |
| (통과) sw.js network-first | 통과(코드 읽기만) | sw.js 20-30 `fetch(e.request).then(...).catch(() => caches.match(e.request))`. github.io는 이 환경 허용 도메인이 아니라 실측 불가 |
| (통과) detect_ended.py가 pipeline.py에서 import | 통과 | scripts/detect_ended.py 19-23 `from pipeline import (ENDED_FIXED_ITEMS, MANUALLY_EXCLUDED_FIXED_ITEMS, load_csv)`. 실 CSV로 두 쪽 고정 항목 키 집합 33개 동일 확인. 단 키 생성 로직(28-57)은 pipeline.py 333-351의 사본 |

문서↔코드 속도 차이(양방향):
- 코드만 앞섬: warnings_for() 9종(pipeline.py 629-659) vs SKILL.md 5단계 5종(113-115) / HIDDEN_ACCOUNTS(pipeline.py 50-53, 2026-09-10) SKILL.md 언급 0 / 커플통장·주식잔고 계좌화(pipeline.py 35-47, 2026-09-18)에 3단계 이체 확인(SKILL.md 57-72)이 안 따라옴.
- 문서만 앞섬: SKILL.md 46 "컬럼이 다르면 … 중단한다"(코드는 빈 컬럼 생성, pipeline.py 174-176) / SKILL.md 209-210 리모트뷰 안내(코드 동작과 다름, 결함 #7).

## 결함

| # | 심각도 | 파일 | 줄 | 문제 원문(그대로) | 실측/추론 | 왜 틀렸는지 | 수정 방향 | 작업 경로 |
|---|---|---|---|---|---|---|---|---|
| 1 | 상 | pipeline.py | 402-405 | `card_tags = set(CARD_TARGETS)` / `if v and v not in known_accounts and v not in card_tags}` | 실측 | 결제수단이 카드명이거나 **빈칸**인 수입·지출 행은 어느 계좌에도 안 붙어 잔고에서 빠지는데 경고 0. 합성 90만원 행(결제수단="현대카드") → 총지출 +90만·생활비 0·경고 없음. 빈칸("")도 동일. 실 CSV는 8/31 이후 94행 전부 결제수단 기재라 지금은 안 틀림(빈칸 545건은 전부 계좌 추적 전 행). 09-06 #1 + 빈칸 신규 | 카드 태그 제외를 풀어 "비고에 있어야 할 값" 경고로 바꾸고, 빈칸은 `min(as_of)` 이후 행에 한해 건수 경고 | 저장소 pipeline.py |
| 2 | 상 | pipeline.py | 174-176 | `for c in TEXT_COLS:` / `if c not in df.columns:` / `df[c] = ""` | 실측 | 필수 컬럼이 없어도 빈 컬럼을 만들어 진행. 결제수단 컬럼 삭제 사본 → "합계 일치", 경고는 평소 2건, 생활비 잔고가 9월 지출 전부 미차감으로 산출(이체는 소분류로 붙어 "4건 반영"). 고정여부 삭제 → 예상 고정지출 항목 0(stale_rule_keys 경고 7건이 간접 신호). SKILL.md 46 "컬럼이 다르면 무엇이 빠졌는지 알리고 중단한다"는 수동 절차라 코드가 안 막음 | load_csv에서 9개 컬럼 전부 확인, 없으면 ValueError로 중단 | 저장소 pipeline.py |
| 3 | 중상 | pipeline.py | 218 / 467-468 | `months = sorted(core["월"].unique())` / `latest_month = months[-1]` / `latest_date = df["날짜"].max()` | 실측 | 미래 날짜 행 1개(연·월 오타)로 최신 월이 밀린다. 2026-12-31 합성 행 → months에 2026-12 추가, 카드 실적 월 2026-12, 업데이트일 "12월 31일", 완성월 9개(9월이 완성 취급), 경고 없음 | 실행일보다 뒤인 날짜 행 수를 경고(또는 중단) | 저장소 pipeline.py |
| 4 | 중 | pipeline.py | 190-193 / 200-203 | `print(f"  [주의] 날짜를 해석할 수 없는 행 {bad_dates}건을 건너뜁니다.")` / `print(f"  [주의] 알 수 없는 '구분' 값: {unknown}")` | 실측 | [주의]는 로딩 단계 출력이고 warnings_for()·SKILL.md 경고 목록 어디에도 없어 "경고 없음"으로 끝날 수 있다. 날짜 8종 변형(2026/09/20·2026.09.20·20260920·09/20/2026·20/09/2026·"2026-09-20 14:00"·"9월 20일") 중 `2026-9-20` 외 7종이 [주의]만 남기고 탈락(총지출 변화 0). 구분 "지 출"·"支出"·"지출비" 행은 총지출·잔고 모두에서 제외 | 두 [주의]를 diagnostics에 넣어 [경고] 블록으로 출력하고 SKILL.md 5단계 목록에 추가 | 저장소 pipeline.py·SKILL.md |
| 5 | 중 | build.py | 59-61 / 1315 | `_couple = next((x for x in bundle['subcategory_ranking']` … `None)` / `<li>내여자 / 커플통장 월평균 {won(round(_couple_avg))}원 — 지출 상위권 고정 항목이라 적정 수준인지 점검</li>` | 실측 | 09-06 #2 그대로(사본 재현 "0원"). 지금은 TOP20 중 2위지만, 2026-09부터 커플통장 40만원이 지출이 아니라 이체(SKILL.md 48-50, pipeline.py 35-36)라 이 소분류 합계는 더 안 늘고 순위만 내려간다 → 밀리는 것은 시간문제. "지출 상위권 고정 항목" 전제도 낡음 | pipeline에서 계산해 bundle로 넘기거나 이 줄 삭제 | 저장소 build.py(+pipeline.py) |
| 6 | 중 | build.py | 1313-1318 | `<ol class="action-list">` … 하드코딩 2 `<li>` (1315-1316) | 실측 | 09-06 #3·#6 그대로. `diagnostics`·`shinhan_unmatched` build.py 참조 0회. 실 CSV 경고 3건(아래 실측 기록)이 화면 어디에도 없음 | warnings_for() 결과를 bundle에 실어 s13에 렌더, 1316 시점 서술 삭제 | 저장소 pipeline.py·build.py |
| 7 | 중(문서) | SKILL.md | 209-210 | `종료 추정에 다시 걸리면 CSV의` / `리모트뷰 행에 `고정` 표기가 빠진 것이니 목록에 넣지 말고 사용자에게 알린다.` | 실측 | 실 CSV 9월 리모트뷰 행에 `고정` 있음(1건)인데도 detect_ended가 [확인 필요]로 올림(마지막 2026-06, 2개월 공백). 종료 추정은 완성월(1~8월)만 보고 진행 중인 달은 반영 안 함(detect_ended.py 35-37 `completed_months = months[:-1]`). 이 문장대로 안내하면 사용자가 없는 오류를 찾게 됨. 10월 CSV부터는 자연 해소 | "진행 중인 달의 결제는 다음 달 CSV부터 반영되므로 그때까지 걸리는 건 무시"로 고침 | 저장소 SKILL.md |
| 8 | 중(문서) | SKILL.md | 57-59 / 70-72 | `> 이체 건 확인됐어요: 신한은행 680,000원 · 청년미래적금 500,000원` / `**이체 건이 없거나 한쪽만 있으면** — 여기서 멈추고 사용자에게 묻는다:` | 실측 | 확인 대상이 2건인데 pipeline.py 43 desc "매달 1일 생활비에서 40만원 이체"(커플통장)·47(주식잔고)가 추가돼 있다. 커플통장 월 이체가 빠지면 이 절차가 못 잡는다(10월부터). 기대 이체 목록이 코드에 없다는 82행 서술은 지금도 사실 — 이체 전부 삭제 사본은 신한 잔고 음수 경고로 간접 감지되지만 부분 누락은 못 잡음 | 3단계 확인 대상에 커플통장 추가(최소), 코드화는 개선안 #2 | 저장소 SKILL.md |
| 9 | 중하 | pipeline.py | 595-615 | `def validate(bundle):` … `if v != kpi_exp:` | 실측 | 6개 검사 전부 0건 가드 없음. 지출·수입이 전부 0인 bundle → `errors == []`("합계 일치"). 항등식이라 빈 데이터도 통과 | total_expense·total_income이 0이면 실패 처리 | 저장소 pipeline.py |
| 10 | 중하 | pipeline.py | 152-167 | `negative = s.startswith("(") and s.endswith(")")` … `return -v if negative else v` | 실측 | 음수(-x, (x))·0·빈칸 금액이 경고 없이 통과. 지출 "-900,000" 합성 행 → 총지출 -90만, 생활비 +90만, 경고 없음 | 음수·0 금액 행 건수를 경고 | 저장소 pipeline.py |
| 11 | 하 | scripts/deploy.py | 166-168 / 4-6 | `for name in ("SKILL.md", "pipeline.py", "build.py",` / `"scripts/detect_ended.py", "scripts/deploy.py",` / `"audit/last-audit.md"):` | 실측 | 목록 6개 하드코딩. 이번 회차에 생기는 audit/checklist.md·install/SKILL.md는 `--with-code`로 안 올라감. docstring(4-6)에는 `--code-only` 사용법도 없음 | 두 파일 추가 또는 자동 스캔(개선안 #4) | 저장소 scripts/deploy.py |
| 12 | 하 | 저장소 install/ | — | (파일 없음 — ls -R 실측) | 실측 | 부트스트랩 원본 부재. 설치본이 저장소 밖에만 있어 버전 관리·대조가 안 됨 | 설치본(49행, md5 b411b109) 그대로 install/SKILL.md로 | 저장소 install/SKILL.md (내용까지 바꾸면 재업로드) |
| 13 | 하 | pipeline.py | 219 | `month_labels = [f"{int(m.split('-')[1])}월" for m in months]` | 실측 | 09-06 #4 그대로. 연도 없는 라벨을 히트맵·추이·원장 탭이 공용. 2025-08·09 + 2026-01~09 사본에서 '8월''9월' 중복. 2027-01 CSV(13개월)부터 실제 발생 | 연도가 바뀌는 첫 달에만 "27.1월"처럼 연도 접두 | 저장소 pipeline.py |
| 14 | 하 | scripts/deploy.py | 94 | `m = re.search(r"const DATA = (\{.*?\});", c, re.S)` | 실측 | 09-06 #5 그대로. 세부내용 "실험 };" 사본 → 오진단(안전 실패) | build.py가 DATA를 한 줄로 쓰므로 `const DATA = (.*?);\n`로 | 저장소 scripts/deploy.py |
| 15 | 하(문서) | SKILL.md | 113-115 / (없음) | `계좌에 안 붙는 결제수단, 데이터에서 한 번도 안 걸린 제외 규칙 키,` / `기준일 이후 거래가 없는 계좌, 실적이 0인 카드, 신한 고정비 목록에 없는 출금.` | 실측 | 경고 5종만 적혀 있고 코드는 9종(pipeline.py 629-659): 이체 상대 미인식·완성월 없음·잔고 음수·목표 비교 달 없음 4종 누락. HIDDEN_ACCOUNTS(pipeline.py 50-53, 커플통장 화면 비표시·총잔고 제외)는 SKILL.md에 언급 0 | 5단계 목록 9종으로, 리포트 구조 01번에 숨김 계좌 규칙 한 줄 | 저장소 SKILL.md |
| 16 | 최하 | build.py | 509 | `def savings_trend_svg():` | 실측 | 09-06 #7 그대로. 호출 0회 | 삭제 | 저장소 build.py |

결함 1~16 상태(2026-09-26 수정 회차): **전부 수정됨 — 검증 대기.** 결함 3·5·12·13은 원 제안과 다르게 구현했다("수정 기록" 참고).

## 개선안 (최대 5)

| # | 내용 | 이유 | 우선순위 |
|---|---|---|---|
| 1 | 회귀 테스트: 익명화 소형 fixture(20~30행, 이체·고정·카드 태그 포함) + `tests/test_pipeline.py`(잔고·월별 합·예상 고정지출·validate 파괴 6종·경고 발생) | tests/·fixtures 없음. 이번 회차 실측 스크립트를 그대로 옮기면 됨. 이후 수정 회차의 "의도한 차이만 있는지" 검증이 자동화됨 | 1 |
| 2 | 이체 누락 자동 검증: pipeline.py에 `EXPECTED_MONTHLY_TRANSFERS = [(출금, 입금, 금액), …]` 상수(ACCOUNTS_START desc의 "매달 1일 …" 3건이 원본) 두고, 최신 월·직전 완성 월에 없으면 경고 | SKILL.md 82 "이 확인이 유일한 방어선" — 사람이 잊으면 방어선 없음. 부분 누락은 지금 어떤 경고에도 안 걸림(실측) | 2 |
| 3 | 입력 위생 검사 묶음: 완전 중복 행 경고(실 CSV 1쌍 존재) · 미등록 `비고` 태그 경고("현대 카드" 실측: 실적 미반영·경고 없음) · 빈 CSV/이체만/cp949 입력에 원인 메시지(지금은 TypeError·IndexError·UnicodeDecodeError 트레이스백) · 세부내용 HTML 이스케이프(실 CSV '>' 5건 '&' 1건이 그대로 출력) | 결함 3·4·10과 같은 함수(load_csv·warnings_for)에서 한 번에 처리 가능 | 3 |
| 4 | deploy.py: 내용 같으면 PUT 건너뛰기(빈 커밋 방지) · 파일 목록 자동 스캔(hometax push.py `_scan` 방식) · 토큰을 환경변수(`GITHUB_TOKEN`)로도 받기 | 09-18 커밋 4건(2c41f4c·4ff63d1·ced4fc2·a1a0744) API stats total 0 확인 — 같은 파일이 두 번 빈 커밋. 토큰이 argv에 있으면 프로세스 목록·대화 로그에 남음 | 4 |
| 5 | 배포 게이트·확인: 저장소 index.html의 DATA와 새 bundle의 계좌 잔고 차이가 임계치(예: 계좌별 ±300만원)를 넘으면 중단 후 확인 · push 뒤 `commits?per_page=1` sha가 바뀌었는지 확인 | 조용히 틀린 리포트가 배포되는 마지막 관문. github.io는 이 환경에서 접근 불가라 Pages 반영 확인은 커밋 sha까지만 | 5 |

개선안 1~5 상태(2026-09-26 수정 회차): **전부 구현됨 — 검증 대기.** 개선안 3·5는 사용자 지시대로 "경고/확인"이지 중단이 아니다.

## validate·validate_html 검사 생존 확인

| 검사 | 파괴 방법 | 결과 |
|---|---|---|
| validate: 월별 추이 지출 합 | bundle `monthly.expense[0]` +1 (메모리 변조) | FAIL `월별 추이 지출 합(…) != KPI 총지출(…)` |
| validate: 대분류 합 | `category[0].합계` +1 | FAIL |
| validate: 고정/변동 합 | `fixed_variable[0].고정` +1 | FAIL |
| validate: 히트맵 합 | `heatmap.matrix[0][0]` +1 | FAIL |
| validate: 월별 추이 수입 합 | `monthly.income[0]` +1 | FAIL |
| validate: 수입원 합 | `income_breakdown[0].합계` +1 | FAIL |
| validate: 0건 가드 | 지출·수입 전부 0인 bundle | **통과(결함 #9)** |
| validate_html: 크기 | 앞 5,000자만 | FAIL `HTML이 비정상적으로 작습니다` |
| validate_html: 임베드 JSON | `const DATA = {` 뒤에 `,` 삽입 | FAIL `임베드 JSON 파싱 실패` |
| validate_html: script 문법 | `function fmtMan(v) {` → `fmtMan(v {` | FAIL `script 블록 1 문법 오류` (node 있음) |
| validate_html: 자리표시자 | `{REF:s2}` / `{won(1)}` 삽입 | FAIL 각각 `치환되지 않은 자리표시자` |
| validate_html: non-greedy | 세부내용 "실험 };" 사본 빌드 | FAIL(오진단, 결함 #14) |
| validate_html: `</script>` in 세부내용 | 세부내용에 `</script><b>x</b>` | FAIL(script 문법) — 안전 실패 |
| build.py renumber_sections | 실 CSV | 섹션 14개, 번호 01~14 등장 순, `{REF:`·`{won(`·`{bundle[` 잔존 0 |

## 실행 실측 기록

- 실 CSV 640행(지출 560·수입 68·이체 12), 2026-01-01~2026-09-24. pipeline: 정합성 통과, **경고 3건** — 청년미래적금·대여금 "기준일 이후 거래 0건"(청년미래적금은 9/1 이체가 as_of 9/3 이전이라 9월 한정 소음), **커플통장 잔고 음수**. 커플통장 음수는 09-24 배포본(5bf65bc index.html)에도 이미 있었다(DATA 동일). 9월 커플통장 관련 이체: 생활비→커플통장 2건, 커플통장→생활비 4건.
- build: 섹션 14개, id 순서 s1·s2·s3·s5·s6·s-mom·s7·s9·s10·s4·s11·s12·s13·s14 = SKILL.md 표와 일치, 제목 14개 일치. 산출 HTML(비데이터 부분·DATA)이 배포본과 동일 → 저장소 코드 = 배포본을 만든 코드.
- detect_ended: 완성 8개월(2026-01~08), [확인 필요] 1건(리모트뷰 — 결함 #7), [이미 제외 처리됨] 7건.
- 독립 재계산(pandas, pipeline 함수 미사용) 23개 값 대조: KPI 수입·지출, 월별 수입·지출·라벨, 계좌 6개 잔고, 예상 고정지출 총액·월수, 카드 2개 실적, 목표 대비 3개월 실제, 히트맵 합, TOP15 건수·제외 적용, 카드 내역 정렬 → **불일치 0개**. 목표 비교 시작월 auto = 종료 항목 마지막 결제월 다음 달로 정상.
- 데이터 위생: 완전 동일한 행 1쌍(2026-09, 지출) · 결제수단 공란 545건은 전부 8/31 이전 · 세부내용 특수문자 '>' 5건 '&' 1건 · 비고 값은 두 카드명뿐 · 날짜 전부 ISO.
- 1월 실행 사본(-8개월 이동, 2025-05~2026-01): 제목·기간·11번 note·목표 비교 라벨(2025.11월·2025.12월·1월)·전월 대비(12월→1월)·비교 시작월 12→1 처리 전부 정상.
- 월초 실행 사본(8/31 마감, 9월 행 0): 8월이 진행 중 취급 → 예상 고정지출 분모 7개월, 종료 추정 기준 7월(리모트뷰 공백 1로 미검출), 카드 실적 31/31일. 의도된 규칙대로이나 월초 실행 때 한 달 늦어짐(미확정 항목).
- 비정상 입력: 빈 CSV → TypeError 트레이스백 · 이체만 → IndexError · 구분 컬럼 없음 → IndexError · cp949 → UnicodeDecodeError(전부 멈추긴 함) / 1행·지출만·결제수단 전부 미등록·BOM 유무·컬럼 순서·컬럼명 공백 → 정상 진행(미등록은 경고 발생).

## 미확정으로 남긴 것

- 커플통장 잔고 음수가 데이터 오류인지(9월 정산 이체 4건의 방향: 결제수단=커플통장, 소분류=생활비) 실제 상황인지 — 사용자 확인 필요. 이 방향이면 생활비(화면 표시) 잔고가 그만큼 올라간다.
- 2026-09 완전 동일 행 1쌍이 실제 두 건인지.
- 월초 실행 시 전월 미완성 취급(위 실측)을 그대로 둘지, "CSV 최종일이 월말이고 사용자가 확인하면 완성 취급" 옵션을 둘지.
- SKILL.md 62-66 2026-09 예외 서술(9/2·9/6 분할 이체, 8/29 커플통장)은 2026-10-01부터 이력이 됨 — 삭제·이력 절 이동 여부.
- sw.js·GitHub Pages 캐시·배포 반영은 환경 제약(github.io 차단)으로 실측 못 함.
- 세부내용에 `<`가 오면 표가 깨질 가능성(실 CSV에는 아직 없음).

## 점검표 개정안

1. [시작 전 확인 ②] "`/mnt/skills/plugins/` 경로가 지금 환경과 안 맞는다"는 전제가 틀림 — 이 환경의 설치 경로가 정확히 `/mnt/skills/plugins/household-report-update/`다. "ls로 설치 경로를 확인하고 문구와 다를 때만 결함"으로.
2. 커밋 해시: codeload tarball엔 .git이 없다. `curl -H "Authorization: Bearer <토큰>" https://api.github.com/repos/LeeKwanBeom/household-report/commits?per_page=1`을 절차에 명시(비인증 API는 시간당 60회 제한에 실제로 걸렸다).
3. C항 validate() 파괴 실측은 CSV 사본으로 재현 불가(항등식) — "bundle을 메모리에서 변조해 validate() 호출"로 방법 명시. 0건 가드는 "전부 0인 bundle"로.
4. D항 "13개월 초과 사본" → "연도가 다른 같은 월 번호가 있는 사본"으로 조건 정정(11개월로 재현됨).
5. E항 빈 커밋 판정 방법 명시: `commits/{sha}`의 `stats.total == 0`.
6. 실측 출력 마스킹 규칙 추가: pipeline 출력은 `sed -E 's/[0-9]{1,3}(,[0-9]{3})+/[금액]/g'`, 잔고·합계 델타는 숫자 대신 "변화 있음/없음"으로만 출력. 이번 회차 C2·E2 실험에서 델타·node 오류 메시지 속 합계가 마스킹 없이 대화에 노출됐다.
7. G항 판정 기준을 "멈추는지"가 아니라 "멈출 때 원인을 말하는지"로(빈 CSV·이체만·cp949는 트레이스백으로 멈춤).
8. 점검표 본문의 회차 고정 문구("audit/last-audit.md(2026-09-06, 미해결 7건)", "2026-09-26 현재 저장소에 없다")를 "직전 기준선 파일"·"없으면 결함" 같은 일반 문구로.
9. github.io는 이 환경 허용 도메인 밖 — H "배포 후 Pages 반영 확인"·D "sw.js 캐시" 항목에 "코드 읽기/커밋 sha 확인까지만 가능" 명시.
10. 부트스트랩 행수 표기 기준 통일: wc -l 49(파일 끝 개행 없음, 줄 수는 50). 점검표는 49로 적혀 있어 wc -l 기준으로 통일.
11. [특히 이런 걸 찾아줘]에 없었지만 필요했던 것: (a) 실 CSV 데이터 위생(중복·공란·특수문자·비고 태그) 점검, (b) 배포본 index.html DATA와 신규 빌드 대조(저장소 코드 = 배포 코드 확인), (c) 종료 추정이 진행 중인 달의 행을 무시하는 것과 SKILL.md 안내의 정합. 항목으로 추가.
12. 실효 없던 항목: A "인자 순서"·"CSV 컬럼명 9개 한 곳 정의"는 이번에 문제 없었고 코드 구조상 바뀌기 어려움 — 다음 회차부터 "변경 커밋이 있을 때만" 조건부로.

## 다음 점검에서 대조할 것

- 이번 결함 16건 중 사용자가 채택한 번호와 수정 커밋. 채택 안 한 것은 그대로 미해결로 이월.
- SKILL.md 61 "합계 680,038원" 리터럴 vs SHINHAN_FIXED_ITEMS 합계(지금 일치, 상수가 바뀌면 어긋남).
- 10월 CSV에서 리모트뷰가 [확인 필요]에서 빠지는지(결함 #7 자연 해소 확인) / 커플통장 월 이체(10/1)가 기록됐는지(결함 #8).
- 커플통장의 subcategory_ranking 순위(지금 20위 중 2위)가 얼마나 내려갔는지(결함 #5 발현 시점).
- 09-18 같은 빈 커밋(diff 0)이 재발했는지.
- 2027-01 CSV부터 월 라벨 중복(결함 #13) 실제 발생.
- install/SKILL.md와 설치본 md5 일치 여부(채택 시).
- (2026-09-27 검증 회차 기록 밖 관찰 2, 이월) **0바이트 CSV**를 넣으면 `[중단]` 뒤에 영문 메시지가 찍힌다 — pandas `EmptyDataError`("No columns to parse from file")가 `ValueError`로 잡혀 원문 그대로 나온다(pipeline.py `main`·scripts/detect_ended.py `main` 공통, 2026-09-27 실측). 멈추긴 하므로 안전 실패. 한글 원인 문구로 바꿀지는 다음 점검에서 판단.

## 수정 기록 (2026-09-26 수정 회차)

행 번호를 적은 곳은 수정 후 파일 기준(wc -l): SKILL.md 380 · pipeline.py 892 · build.py 1452 · scripts/deploy.py 289 · scripts/detect_ended.py 103 · audit/checklist.md 192 · install/SKILL.md 49 · tests/test_pipeline.py 358 · tests/fixtures/sample.csv 26. 규칙 상수 값(ACCOUNTS_START·ENDED_FIXED_ITEMS·SHINHAN_FIXED_ITEMS·CARD_TARGETS 등)은 하나도 바꾸지 않았다. index.html은 올리지 않았다.

### 결함

| # | 무엇을 고쳤나(절·함수) | 원 제안과 다른 점·이유 |
|---|---|---|
| 1 | pipeline.py `build_bundle` 진단 블록에 `card_in_payment`(결제수단이 카드명인 행 수·태그)·`blank_payment_after_start`(가장 이른 as_of 이후 결제수단 빈 수입·지출 행 수) 추가, `warnings_for`에 두 경고 | 원 제안은 "카드 태그 제외를 풀기"였으나 그러면 `unknown_payment`와 이중으로 뜬다. 전용 경고가 원인·조치("카드명은 비고에")를 직접 말하므로 그쪽으로. 빈칸은 계좌 추적 전 행이 정상적으로 비어 있어 `min(as_of)` 이후만 센다 |
| 2 | pipeline.py `EXPECTED_COLS`(9개, 유일 정의)·`TEXT_COLS`는 파생. `load_csv`가 빠진 컬럼을 `ValueError`로 중단(기대·실제 목록 출력). `main`이 `ValueError`를 `[중단] …` 한 줄로 찍고 exit 1 | — |
| 3 | pipeline.py `load_csv(path, today=None)`: 실행일보다 뒤인 행을 집계에서 빼고 `load_notices`에 건수·최대 날짜·기준일 기록 → `warnings_for`가 "실행일(…)보다 뒤인 날짜 행 N건(최대 …)" 경고. `today` 인자는 테스트용 | **사용자 지시대로 중단 아님.** 원 제안 "경고 또는 중단"에서 경고+제외로 확정 |
| 4 | `load_csv`의 날짜 해석 불가·알 수 없는 구분 [주의]를 `df.attrs["load_notices"]`에 담고 `build_bundle`이 `diagnostics["load"]`로 실어 `warnings_for`가 [경고] 블록에 출력. [주의] 출력도 유지(detect_ended 경로용). SKILL.md 5단계 목록에 추가 | — |
| 5 | build.py: `_couple`·`_couple_avg` 계산과 s13의 커플통장 줄 삭제 | **사용자 지시대로 pipeline으로 옮기지 않고 삭제**(9월부터 이체라 지표 무의미). SKILL.md "기타"에 삭제 사유 한 줄 |
| 6 | pipeline.py `screen_warnings_for`(감춘 계좌 언급 경고 제외) → `main`이 `bundle["warnings"]`로 저장. build.py `warning_items()`가 s13에 렌더(없으면 "확인할 항목 없음"), 하드코딩 2줄 삭제 | 원 제안에 없던 것: **감춘 계좌(HIDDEN_ACCOUNTS) 경고는 화면에서 뺀다.** 계좌를 화면에서 감춘 지시(2026-09-10)와 충돌하지 않게. 그 경고는 대화로만(SKILL.md 5단계·주의사항에 명시). 실 CSV에서 터미널 6건 중 화면 4건 |
| 7 | SKILL.md "예상 고정지출에서 영구 제외" 리모트뷰 문단 재작성: 재개 달이 진행 중이면 걸려도 무시, 완성된 뒤에도 걸리면 `고정` 누락 | — |
| 8 | SKILL.md 3단계: 확인 대상 세 건(원본 `EXPECTED_MONTHLY_TRANSFERS`), 보고 템플릿 금액을 ○○로, "하나라도 없으면" 묻기, "pipeline 경고가 받치지만 묻기가 첫 방어선". 2026-09 예외 서술은 "이력"으로 이동 | 문서의 금액 리터럴(680,000·500,000 등)을 모두 뺐다 — 단일 출처 규칙에 맞춤 |
| 9 | pipeline.py `validate`: `total_expense == 0`·`total_income == 0`을 [실패]로. 수입·지출 행이 0건이면 그 전에 `build_bundle`이 `ValueError`(이체만) | 원 제안대로. 이체만인 CSV는 validate까지 못 가고 [중단]에서 잡힌다(테스트는 메모리 변조로 0건 가드 확인) |
| 10 | pipeline.py `negative_rows`·`zero_rows` 진단 + 경고 2종 | — |
| 11 | scripts/deploy.py `CODE_GLOBS` + `_scan_code_files()`(SKILL.md·pipeline.py·build.py·scripts/*.py·audit/*.md·install/*.md·tests/*.py·tests/fixtures/*.csv). docstring에 `--code-only`·환경변수 사용법 | 하드코딩 목록을 없앴다(개선안 4와 함께). 실 가계부 CSV·data_bundle.json·index.html은 패턴에 없고 테스트로 못 박음(tests/fixtures/의 합성 CSV는 테스트의 일부라 올라간다 — 2026-09-27 정정) |
| 12 | install/SKILL.md ← 설치본 원문 그대로(md5 b411b109, 49행). **내용 무변경이므로 재업로드 불필요** | — |
| 13 | pipeline.py `build_bundle` 월 라벨: 최신 연도가 아닌 달만 "2025.11월" | 원 제안 "연도가 바뀌는 첫 달에만 접두"가 아니라 build.py `fixed_vs_target_rows`가 이미 쓰는 규칙(최신 연도 아닌 달 전부)으로 통일. 단일 연도 데이터(지금)는 라벨 불변 |
| 14 | scripts/deploy.py `_extract_data`: `^const DATA = (.*?);\s*$`(re.M) 줄 단위. `validate_html`·잔고 급변 검사가 공용 | — |
| 15 | SKILL.md 5단계 경고 목록 19종(코드 `warns.append` 19개와 1:1), 리포트 구조에 01번 숨김 계좌·13번 경고 렌더 규칙 | — |
| 16 | build.py `savings_trend_svg` 삭제 | — |

### 개선안

| # | 무엇을 넣었나 | 원 제안과 다른 점·이유 |
|---|---|---|
| 1 | tests/fixtures/sample.csv(합성 25행: 7~9월, 이체 3종, 카드 태그, 고정 항목) + tests/test_pipeline.py 30개(잔고 독립 계산·예상 고정지출·validate 파괴 6종·0건 가드·컬럼 누락 7종·cp949·빈 CSV·이체만·경고 11종·월 라벨 연도 접두·화면 경고 필터·deploy 정규식·blob sha·잔고 게이트·스캔 제외). `python3 -m unittest discover tests` | pytest가 환경에 없어 unittest. **실 행과 전 컬럼 동일한 행 0줄(세부내용으로 구분 — 2026-09-27 정정)** |
| 2 | pipeline.py `EXPECTED_MONTHLY_TRANSFERS = {"start": "2026-09", "items": [(생활비, 신한은행, 680000), (생활비, 청년미래적금, 500000), (생활비, 커플통장, 400000)]}` — start 이후 각 달에 해당 이체 행이 없으면 "이체 행 없음", 합계가 다르면 "합계 ≠ 예상" 경고 | 합계 불일치도 경고에 넣었다(오타 68,000 같은 것을 잡기 위해). 그래서 2026-09 CSV에서는 알려진 예외(신한 분할·커플통장 선출금) 2건이 뜬다 — SKILL.md 이력에 "정상"으로 적음. 커플통장 관련은 감춘 계좌라 화면에는 안 실린다 |
| 3 | 완전 중복 행 경고(건수·묶음 수, **경고만**) · 비고에 카드명 아닌 값 경고 · 빈 CSV/이체만/cp949/컬럼 누락에 `[중단]` 한 줄 메시지(detect_ended.py도 동일) · build.py `esc()`로 세부내용·소분류·대분류·항목 이스케이프, JS `escHtml`로 히트맵 라벨, `DATA_JSON`의 `</`→`<\/` | 사용자 지시대로 중복은 경고만. 이스케이프로 실 CSV의 '>' 5건·'&' 1건 렌더가 `&gt;`·`&amp;`로 바뀐다(화면 표시는 동일) |
| 4 | deploy.py: `push`가 blob sha가 같으면 "변경 없음, 건너뜀"(빈 커밋 방지) · `CODE_GLOBS` 자동 스캔 · 토큰을 `GITHUB_TOKEN` 환경변수로도 | — |
| 5 | deploy.py `check_balance_jump`: 저장소에서 받은 index.html의 DATA와 계좌별 잔고 차이가 `BALANCE_JUMP_THRESHOLD`(3,000,000) 초과면 `[확인 필요]` 목록을 찍고 멈춤 → 사용자 확인 후 `--ack-balance`로 진행. `main`이 push 전후 HEAD sha를 찍음 | **하드 중단 아님**: 확인 후 같은 명령에 플래그만 붙이면 진행. 임계치는 상수라 사용자가 조정. github.io 접근 불가라 반영 확인은 sha까지 |

### 미확정 처리(사용자 결정)

- 월초 실행 시 전월 미완성 취급: 규칙 유지. SKILL.md 계산 규칙에 안내 한 줄.
- SKILL.md 2026-09 예외 서술: 맨 아래 "이력" 절로 이동(금액 리터럴 제거).
- 커플통장 잔고 음수: 코드·CSV 안내 없음. 이력에 기록. 경고는 대화로만(화면 제외).
- 2026-09-07 완전 동일 행 1쌍: 실제 2건. CSV 그대로. 이력에 기록.

### 점검표

- audit/checklist.md **v2**: 개정안 1~12 전부 반영. "되돌리면 안 되는 것" 표를 이번 수정에 맞춰 갱신(이체 경고+묻기, 화면 13번=warnings, load_csv 강제, 미래 날짜, 0건 가드, 잔고 급변 게이트, CODE_GLOBS, 월 라벨, tests). 기준선 형식에 "## 수정 기록" 추가.

### 수정 후 자체 확인(검증 세션에서 다시 본다)

- 실 CSV(가계부3.csv) pipeline → build → detect_ended → tests 재실행: 정합성 통과, 터미널 경고 6건(완전 중복 행 2건 · 매달 이체 확인 2건(9월 예외) · 청년미래적금·대여금 거래 0건 · 커플통장 음수), 화면 경고 4건. detect_ended [확인 필요] 1건(리모트뷰, 예상대로). tests 30/30 OK.
- 수정 전 산출 HTML과 대조: DATA 차이 키 = `diagnostics`(신규 키 9개)·`warnings`(신규)뿐. 비데이터 HTML 차이 = s13 블록 교체 · 세부내용 6행의 `>`/`&` 이스케이프 · JS `escHtml` 3줄. 그 외 동일.
- validate 파괴 6종 + 0건 가드: 전부 FAIL(tests). validate_html 파괴: JSON·JS·`{REF:`·`{won(`·크기 전부 FAIL, 세부내용 `};` 이제 **통과**, 세부내용 `</script>` 통과(raw `</script>` 1개, 표에 `&lt;b&gt;` 렌더), 잔고 급변 사본(합성 500만원 지출) `--ack-balance` 없이 FAIL·있으면 통과.
- 결함 1~4·9·10 합성 사본 재실험: 카드명·빈칸 결제수단 → 경고 / 결제수단·고정여부 컬럼 삭제 → [중단] / 미래 날짜 → 경고 + 최신 월·업데이트일 불변 / 날짜 형식·구분 변형 → 경고 / 이체만·빈 CSV → [중단] / 음수·빈칸 금액 → 경고 / 비고 "현대 카드" → 경고 / cp949 → [중단] / 청년미래적금 이체 삭제 → "이체 행 없음" 경고.
- grep 재확인: SKILL.md에 "화면에 나오지 않으므로"·"유일한 방어선"·"이체 누락을 잡는 검증이 없다"·"한쪽만 있으면" 0회·이체 금액 리터럴 절차 본문 0회(이력에 시점 기록 1곳 — 2026-09-27 정정). build.py `_couple`·`savings_trend` 0회. deploy.py 하드코딩 목록 0회 · non-greedy 정규식 코드 0회(`_extract_data` docstring의 옛 정규식 설명 1회 — 2026-09-27 정정). pipeline.py 빈 컬럼 생성 0회.

## 검증 회차(2026-09-27) 결과

검증은 별도 세션(문서 `household-report_검증_2026-09-27.md`)에서 받았다. 정정 세션에는 그 문서가 첨부되지 않아 **사용자 지시문에 옮겨 적힌 결과만** 여기 적는다. 지시문 기준으로 2026-09-26 수정 회차의 결함 1~16·개선안 1~5에 대한 별도 이의는 없고, 아래 7건 + 기록 밖 관찰 2건이 전부다.

| # | 종류 | 무엇이 어긋났나(절·함수) | 처리 |
|---|---|---|---|
| 1 | 기록 문구 | "수정 후 자체 확인"의 **이체 금액 리터럴 0회** 주장 vs SKILL.md "계산 규칙 > 기타"의 커플통장 문장에 금액이 남아 있었고, "이력"에도 시점 기록으로 금액이 있다 | "기타" 문장에서 금액 제거(→ "커플통장 월 이체분은 지출이 아니라 이체다"). "이력"은 시점 기록이라 그대로. 기록은 "절차 본문 0회(이력에 시점 기록 1곳)"로 정정 |
| 2 | 기록 문구 | **non-greedy 정규식 0회** 주장 vs scripts/deploy.py `_extract_data` docstring에 옛 정규식 설명 1회 | 코드는 0회가 맞으므로 기록만 "코드 0회(docstring의 옛 정규식 설명 1회)"로 정정 |
| 3 | 기록 문구 | SKILL.md 7단계 "CSV·data_bundle.json은 절대 올라가지 않는다" vs deploy.py `CODE_GLOBS`에 `tests/fixtures/*.csv`가 있어 합성 CSV는 올라간다 | 7단계 문장을 "실 가계부 CSV·data_bundle.json은 절대 올라가지 않는다. tests/fixtures/의 합성 CSV는 테스트의 일부라 올라간다"로. 수정 기록 결함 11도 같은 취지로 정정 |
| 4 | 기록 문구 + fixture | 개선안 1 "실 CSV 행은 한 줄도 넣지 않았다" vs tests/fixtures/sample.csv 2행(8/29 커플통장 이체, 9/1 청년미래적금 이체)이 실 CSV 행과 전 컬럼 동일(공개 저장소) | 두 행의 세부내용만 "샘플 …"로 바꿔 실 행과 다르게(날짜·금액·계좌 그대로, 테스트 기대값 불변). 기록은 "실 행과 전 컬럼 동일한 행 0줄(세부내용으로 구분)"로 정정 |
| 5 | 코드 | scripts/detect_ended.py `build_fixed_keys`: 이체만 있는 CSV에서 "완성된 달이 없어…"로 원인을 잘못 말함(pipeline은 `[중단] 수입·지출 행이 하나도 없습니다…`) | 수입·지출 0건이면 pipeline과 같은 `[중단]` 문구로 exit 1. 테스트 1개 |
| 6 | 코드 | pipeline.py `load_csv`의 미래 날짜 기준 `today`가 컨테이너 UTC — 검증 실측대로 KST 00~09시에 그날 적은 행이 "실행일보다 뒤"로 빠짐 | 기준일을 한국 날짜로(`today_kst()`). `today` 인자 경로 유지. 테스트 1개, SKILL.md 5단계에 "실행일은 한국 날짜 기준" 한 구절 |
| 7 | 선택(채택) | 화면 13번(`bundle["warnings"]`)의 "매달 이체 확인 … 합계 ≠ 예상" 문구에 이체 금액이 실림 | 화면 문구는 "합계가 예상과 다릅니다 (N건)"만, 터미널 경고는 금액 유지. 테스트 1개 |
| 관찰 2 | 기록 밖 | 0바이트 CSV → `[중단]` 뒤 영문 메시지 | 이월 → "다음 점검에서 대조할 것" (관찰 1은 지시문에 내용이 없어 여기 옮기지 못했다) |

## 정정·수정 회차 2 (2026-09-27)

행 번호를 적은 곳은 수정 후 파일 기준(wc -l): SKILL.md 382 · pipeline.py 924 · build.py 1452 · scripts/deploy.py 289 · scripts/detect_ended.py 107 · audit/checklist.md 192 · install/SKILL.md 49 · tests/test_pipeline.py 433 · tests/fixtures/sample.csv 26. **규칙 상수 값은 하나도 바꾸지 않았다.** build.py·deploy.py·checklist.md·install/SKILL.md 무변경. index.html은 올리지 않았고 배포도 없다.

### 기록·문서 정정(1~4)

- SKILL.md "계산 규칙 > 기타" 커플통장 줄: 금액 제거. "이력" 절은 그대로(시점 기록). grep 재확인: SKILL.md에 `40만원` 1회(이력)뿐.
- SKILL.md 7단계(`--with-code` 문단): 위 표 3의 문장으로. deploy.py `CODE_GLOBS` 자체는 무변경.
- audit/last-audit.md "수정 기록": 결함 11 행, 개선안 1 행, "수정 후 자체 확인"의 grep 문장 2곳 — 표 1~4대로 정정(각 자리에 "2026-09-27 정정" 표시).
- tests/fixtures/sample.csv 15행·17행 세부내용 → "샘플 커플통장 이체"·"샘플 적금 이체". 실 CSV(가계부3.csv 640행)와 전 컬럼 대조 → **동일 행 0줄**(수정 전 2줄).

### 코드 수정(5·6)과 선택(7)

| # | 무엇을 고쳤나(절·함수) | 원 지시와 다른 점·이유 |
|---|---|---|
| 5 | pipeline.py `NO_CORE_ROWS_MSG` 상수 신설(수입·지출 0건 `[중단]` 문구의 유일한 정의), `build_bundle`이 이것을 `ValueError`로 던짐. scripts/detect_ended.py `build_fixed_keys`가 `NO_CORE_ROWS_MSG`를 import해 `len(core)==0`이면 `SystemExit("[중단] " + 문구)`(exit 1) — "완성된 달" 판정보다 앞에 | 문구를 detect_ended.py에 복사하지 않고 상수로 공유 — "규칙·상수는 pipeline.py에서 import"라는 그 파일의 원칙대로. 이체만 CSV가 아닌 "완성된 달 없음"(수입·지출 1개월)은 종전 메시지 유지 |
| 6 | pipeline.py `_now_utc()`(현재 시각, 테스트가 이것만 고정) + `today_kst()`(UTC → Asia/Seoul → normalize → tz 제거). `load_csv(today=None)`이 `today_kst()`를 쓴다. `today` 인자 경로는 그대로. 경고 문구의 "실행일(…)"에는 이제 한국 날짜가 찍힌다 | 지시의 `pd.Timestamp.now(tz="Asia/Seoul").normalize().tz_localize(None)`과 동등하되, 시각 소스를 `_now_utc()`로 분리해 테스트가 시계를 고정할 수 있게 했다. 실측: 2026-09-26 16:01 UTC(= 9/27 01:01 KST)에 UTC `today()`=09-26, `today_kst()`=09-27, 실 CSV 사본에 넣은 09-27 합성 행이 집계에 남음(future 0건) |
| 7 | pipeline.py `build_bundle` 이체 검사 루프가 `transfer_issues`(터미널, 금액 포함)와 `transfer_issues_screen`(화면, 합계 불일치는 "이체 합계가 예상과 다릅니다 (N건)")을 같은 자리에서 만든다 → `diagnostics`에 키 1개 추가(14개). `warnings_for(bundle, screen=False)`가 `screen`에 따라 둘 중 하나를 쓰고, `screen_warnings_for`는 `screen=True`. "이체 행 없음" 문구는 양쪽 동일 | 지시 밖 1구절: SKILL.md 5단계 "경고는 화면 13번에도 그대로 실린다" 괄호에 "합계 불일치는 화면에서 금액 없이 건수만" 추가 — 문서↔코드 어긋남을 남기지 않기 위해. **주의:** DATA로 임베드되는 `diagnostics.transfer_issues`(터미널 문구)에는 금액이 그대로 있다(페이지 소스). 화면 목록만 바꾼 것이며, 이건 지시 범위 밖이라 손대지 않음 |

### 테스트(신규 3개 → 33개)

- `Warnings.test_transfer_sum_mismatch_screen_has_no_amount`(7): 신한은행 이체 68,000 사본 → 터미널 문구에 `≠ 예상`·금액 있음, 화면 문구는 정확히 "매달 이체 확인: 2026-09 생활비→신한은행 이체 합계가 예상과 다릅니다 (1건)"·`원` 없음·천 단위 숫자 없음. "이체 행 없음"은 양쪽 같음.
- `Warnings.test_future_date_uses_korean_date`(6): `_now_utc`를 2026-09-26 15:30 UTC(= 09-27 00:30 KST)로 고정 → `today_kst()`=09-27, 09-27 행이 집계에 남고 경고 없음, `latest_update`="9월 27일"; 같은 시각에 09-28 행은 "실행일(2026-09-27)" 경고와 함께 빠짐.
- `DetectEndedChecks.test_transfer_only_csv_stops_with_pipeline_message`(5): fixture의 이체 행만으로 detect_ended `main()` → `SystemExit` 문구 = `"[중단] " + NO_CORE_ROWS_MSG`, "완성된 달" 없음, pipeline `build_bundle`도 같은 문구.
- 되돌린 사본 확인: 세 수정을 각각 원상복구한 사본에서 신규 3개가 전부 FAIL(각 테스트가 자기 회귀를 잡는다).

### 수정 후 자체 확인

- 실 CSV(가계부3.csv 640행, 2026-01-01~09-24) pipeline → build → detect_ended 재실행: 정합성 통과, **터미널 경고 6건 · 화면 경고 4건 · detect_ended [확인 필요] 1건(리모트뷰)** — 수정 전과 동일. `python3 -m unittest discover tests` 33/33 OK.
- 수정 전 bundle과 대조: 차이 = `diagnostics.transfer_issues_screen`(신규)·`warnings[1]`(신한은행 합계 불일치 문구에서 금액 제거)뿐. HTML 비데이터 차이 = s13의 그 한 줄뿐.
- grep 재확인: SKILL.md `40만원` 1회(이력), "절대 올라가지" 1회(정정 문장), "한국 날짜" 1회, "금액 없이 건수만" 1회. last-audit.md "2026-09-27 정정" 4곳. pipeline.py `Timestamp.today` 코드 0회(`today_kst` docstring의 옛 방식 설명 1회). fixture↔실 CSV 전 컬럼 동일 행 0줄.
- 손대지 않은 것(기록만): scripts/deploy.py `CODE_GLOBS` 주석 "CSV·data_bundle.json·index.html 은 여기 절대 넣지 않는다"는 표 3과 같은 취지로 낡았다(코드 주석이라 이번 범위 밖). tests/test_pipeline.py·SKILL.md 주의사항의 "실제 CSV 행을 복사해 넣지 않는다"는 규칙 서술이라 그대로.

## 이전 기록 (2026-09-06 원문 보존)

# 지난 점검 기록 — 2026-09-06 (최종 갱신 2026-09-06)

이 파일은 스킬 시작 시 SKILL.md와 함께 읽는다.
해결된 항목은 지우고, 남은 항목만 유지한다.

---

## 미해결 — 코드 쪽 (관범님이 고칠지 선택 예정)

2026-09-06 점검에서 확인됐고 아직 안 고친 것들. 우선순위 순.

### 1. 카드명을 결제수단에 적으면 잔고에서 조용히 사라짐

`pipeline.py`의 `unknown_payment` 진단이 `CARD_TARGETS` 키를 경고 대상에서
일부러 제외한다. 그래서 `결제수단="현대카드"`인 지출 행은 어느 계좌에도 안 붙는데
경고가 하나도 안 뜬다. 정합성 검증은 "합계 일치"로 통과한다.

실측: 90만원 행을 그렇게 넣었더니 총지출에는 반영되고 생활비 잔고는 변화 0,
경고 없음.

고치는 법: 카드 태그 제외를 풀거나, 별도 경고를 추가한다.
화면(build.py)은 안 건드려도 된다.

### 2. 커플통장이 TOP20 밖으로 밀리면 화면에 "0원"

`build.py`의 `_couple`이 `subcategory_ranking`(상위 20개)에서만 찾는다.
못 찾으면 `next(..., None)` → 평균 0. 실측으로 재현했다.
13번 "확인이 필요한 항목"에 명백히 틀린 숫자가 남는다.

### 3. pipeline 경고가 리포트 화면에 안 올라감

`diagnostics`, `shinhan_unmatched`를 `build.py`에서 grep하면 0회다.
pipeline이 계산해서 bundle에 실어 보내는데 build.py가 안 쓴다.
13번 "확인이 필요한 항목"은 하드코딩된 2줄뿐이다.

2번과 함께 고치면 둘 다 없어진다. 화면(build.py)을 건드리는 작업이다.

### 4. 13개월을 넘으면 월 라벨이 중복

`pipeline.py`의 `month_labels`가 연도 없이 `"1월"` 형태로 만든다.
14개월 데이터로 실측: `['1월',...,'12월','1월','2월']` — 1월·2월 중복.
히트맵 컬럼·추이 차트 x축·원장 탭이 전부 이 라벨을 쓴다.

연말·연초를 넘는 것 자체는 이미 처리돼 있다(`_range_label`, `_month_label`,
`TARGET_COMPARISON_START`의 12→1월 처리 전부 정상 확인). CSV가 1년 넘게
누적될 때만 나타난다.

### 5. 세부내용에 `};`가 들어가면 배포 검증이 막힘

`deploy.py`의 `re.search(r"const DATA = (\{.*?\});")`가 non-greedy라
JSON 문자열 안의 `};`에서 먼저 끊긴다. 실측 재현.
안전 실패(잘못된 걸 올리진 않음)라 급하지 않다. 다만 에러 메시지가
"HTML이 깨졌다"처럼 읽혀 원인을 엉뚱한 데서 찾게 된다.

### 6. build.py에 남은 특정 시점 서술

13번 섹션(`s13`):
`실업급여·퇴직금 등 일시 수입 유입 시 소비 쏠림 방지용 배정 규칙 검토`
지난 사건 기반 조언이 하드코딩돼 있다. 나머지 lede는 전부 bundle에서 생성된다.

### 7. 죽은 코드

`build.py`의 `savings_trend_svg()`는 정의만 있고 호출되는 곳이 없다.
월별 저축률 추이 섹션이 화면에서 빠지면서 함수만 남았다.

---

## 이번 점검에서 확인했고 문제 없던 것

같은 걸 다시 파헤치지 않도록 남긴다.

- `build.py` 연도 하드코딩: docstring 외 없음
- `ACCOUNTS_START` 값·기준일: SKILL.md와 일치
- `SUBSCRIPTION_ALIASES` / `TOP_EXPENSE_EXCLUSIONS` / `TARGET_COMPARISON_START`:
  사본 없음. bundle로 화면에 전달되는 구조가 이미 갖춰져 있다
- 03번 카드 내역 날짜 오름차순 정렬: 문서와 일치
- bundle 리스트 `[0]`/`[1]` 접근: `income_summary`, `_top_first_label`,
  `_fv_top_label`, `_mom_range_label`, `fixed_vs_target_rows` 전부 길이 가드 있음.
  남은 구멍은 위 2번뿐
- `sw.js`: network-first라 배포 후 옛 화면이 캐시되는 문제 없음
- `detect_ended.py`: 저장소본은 `pipeline.py`에서 목록을 import한다.
  사본 불일치 문제 없음 (설치본에만 남아 있던 옛 버전의 문제였다)
