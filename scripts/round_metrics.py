"""
가계부 운영 회차의 지표를 Claude Code 전사록에서 센다 — 개선 회차에서만 쓴다(운영 회차는 부르지 않는다 · 읽기만 · 쓰기 0).

사용법:
    $PY scripts/round_metrics.py --since 2026-12-01 [--projects <전사록 폴더>] [--log <runs/log.md>]

회차 = 배포 1회. 끝 = 성공한 `pc_run.py deploy … --confirm`의 작업 끝 알림. 시작 = 그 세션의 첫 사용자 말, 한 세션에
배포가 여럿이면 앞 회차가 끝난 뒤의 첫 사용자 말. 실패로 끝난 deploy는 회차를 닫지 않는다(다시 배포한 것까지 한 회차).

벽시계 = 시작 → 끝. 대기 뺀 = 사용자 말과 AskUserQuestion 답을 기다린 시간을 뺀 값(사이트 로그인 대기는 안 뺀다).
도구(괄호는 진행 표시 등 mcp__ 도구) · 실패 = is_error 결과 · 반복 = scan/dry-run/confirm/build/review ·
즉석 코드 = python -c·heredoc·임시 .py를 돌린 명령 수 · 확인 = log.md '확인필요' · 문항 = AskUserQuestion의 물음 수 ·
말 = 사용자 메시지(첫 말 포함) · 코드 읽기 = 저장소 코드를 grep·sed·cat·head로 읽은 명령 수 ·
결과 글자 = 도구 결과 본문 길이 합 · 끝 문맥 = 회차 마지막 응답의 입력 토큰. 정정·되묻기는 사람이 판정한다(빈칸).

모르는 꼴(전사록 꼴이 앱 판에 따라 바뀐다)이면 0이 아니라 '못 셈'으로 찍고, log.md의 배포 기록과 회차 수를 견준다.
출력에는 날짜·세션 앞 8자·회차 이름·개수만 있다 — 금액·가맹점·명령·대화 원문을 찍지 않는다.
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

KST = timezone(timedelta(hours=9))
SELF = os.path.abspath(__file__)
PROJECTS = Path.home() / ".claude" / "projects" / "D--household"
LOG = Path(SELF).parents[2] / "runs" / "log.md"      # clone의 부모 폴더 = 작업 루트

# 셈 규칙(2026-12-31 개선 대장과 같게 — 바꾸면 앞 회차 표와 견줄 수 없다)
CODE = re.compile(r"""(python(\.exe)?|\$PY)("|')?( -[IXW]( ?\w+)?)* (-c\b|- *<<|-\s*$)|python(\.exe)? [^|;&\n]*scratchpad"""
                  r"""|\$S/\w+\.py|<<'?E\w*'?[^\n]*\n\s*import""")
SOURCE = re.compile(r"(sed|grep|cat|head)[^\n]*(pc_import|pipeline|pc_fetch|import_sources|scripts/|\*\.py)")
SCAN = re.compile(r"(\$IMP|pc_import\.py) scan")
DRY = re.compile(r"(?:\$IMP|pc_import\.py) apply(?![^\n&|]*--confirm)")
CONFIRM = re.compile(r"(?:\$IMP|pc_import\.py) apply[^\n&|]*--confirm")
BUILD = re.compile(r"\$RUN build")
REVIEW = re.compile(r"(\$RUN|pc_run\.py) review")

# 실제로 친 배포 명령만(명령 자리에 있는 것) — heredoc 속 글과 echo 는 배포가 아니다
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?^\s*\2\s*$", re.S | re.M)
DEPLOY = re.compile(r"(?:^|[;&|{(])\s*(?:\$RUN|\S*(?:\$PY|python)\S*\s[^\n;&|]*pc_run\.py\S*)\s+deploy\b[^\n;&|]*--confirm\b",
                    re.M)
NOTE = "<task-notification"
UNKNOWN = (AttributeError, IndexError, KeyError, TypeError, ValueError)


class Uncountable(Exception):
    """이 회차는 셀 수 없다 — 까닭은 고정된 글만(원문을 싣지 않는다)."""


def when(x):
    return datetime.fromisoformat(x["timestamp"].replace("Z", "+00:00")).astimezone(KST)


def text_of(content):
    if isinstance(content, str):
        return content
    return " ".join(b.get("text") or text_of(b.get("content", "")) for b in content if isinstance(b, dict))


def body(x):
    return text_of(x["message"]["content"])


def blocks(x, kind):
    content = x["message"]["content"]
    return [] if isinstance(content, str) else [b for b in content if b.get("type") == kind]


def command(block):
    """셸 명령 글(줄 이음은 한 줄로). 셸 도구가 아니면 빈 글자."""
    return re.sub(r"\\\n\s*", "", block["input"]["command"]) if block["name"] in ("Bash", "PowerShell") else ""


def is_human(x):
    return (x["type"] == "user" and (x.get("origin") or {}).get("kind") == "human" and not x.get("isMeta")
            and "<command-name>/model" not in body(x))


def is_deploy(block):
    cmd = HEREDOC.sub("", command(block))
    return bool(DEPLOY.search(cmd)) and "--rehearsal" not in cmd


def read_session(path):
    """→ (user·assistant 사건, 깨진 줄 수). 지금 쓰고 있는 세션의 덜 적힌 마지막 줄은 세지 않는다."""
    lines = Path(path).read_text(encoding="utf-8", errors="replace").split("\n")
    events, broken = [], 0
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            x = json.loads(line)
        except ValueError:
            broken += i < len(lines) - 1
            continue
        if isinstance(x, dict) and x.get("type") in ("user", "assistant") and not x.get("isSidechain"):
            events.append(x)
    return events, broken


def deploy_end(events, block, started):
    """배포 명령의 작업 끝 알림 → (시각, 성공했나). 알림이 없으면 (None, False)."""
    for x in events:
        if x["type"] == "user" and when(x) > started and NOTE in body(x):
            note = body(x)
            if f"<tool-use-id>{block['id']}<" in note or "<tool-use-id>" not in note:
                return when(x), "<status>completed<" in note
    return None, False


def split_rounds(events):
    """한 세션을 회차로 자른다 → [(시작, 끝)]. 시작이나 끝을 못 찾으면 그 자리가 None(→ '못 셈')."""
    rounds, after, opened = [], None, None
    deploys = [(when(x), b) for x in events if x["type"] == "assistant" for b in blocks(x, "tool_use") if is_deploy(b)]
    for at, block in deploys:
        start = next((when(x) for x in events if is_human(x) and (after is None or when(x) > after)), None)
        start = start if start and start <= at else None
        end, done = deploy_end(events, block, at)
        opened = (start, None, at)
        if done:
            rounds.append((start, end, at))
            after, opened = end, None
    return rounds + ([opened] if opened else [])


def measure(events, start, end):
    """[시작, 끝] 회차 하나의 셈."""
    if start is None:
        raise Uncountable("앞선 사용자 말 없음")
    if end is None:
        raise Uncountable("성공한 배포의 끝 알림 없음")
    results = {b["tool_use_id"]: (bool(b.get("is_error")), text_of(b.get("content") or ""), when(x))
               for x in events if x["type"] == "user" for b in blocks(x, "tool_result")}
    part = [x for x in events if start <= when(x) <= end]
    tools = [(when(x), b) for x in part if x["type"] == "assistant" for b in blocks(x, "tool_use")]
    if any(b["id"] not in results for _, b in tools):
        raise Uncountable("결과를 못 찾은 도구")
    waited, before, words = 0.0, None, 0
    for x in part:
        if is_human(x):
            words += 1
            waited += (when(x) - before).total_seconds() if before else 0
        before = when(x)
    asked = [(at, b) for at, b in tools if b["name"] == "AskUserQuestion"]
    waited += sum((results[b["id"]][2] - at).total_seconds() for at, b in asked)
    commands = [command(b) for _, b in tools]

    def having(rx):
        return sum(bool(rx.search(c)) for c in commands)

    def times(rx):
        return sum(len(rx.findall(c)) for c in commands)
    usage = [x["message"]["usage"] for x in part if x["type"] == "assistant"][-1]
    wall = (end - start).total_seconds()
    return {
        "wall": wall / 60, "net": (wall - waited) / 60,
        "tools": len(tools), "widget": sum(b["name"].startswith("mcp__") for _, b in tools),
        "fail": sum(results[b["id"]][0] for _, b in tools),
        "scan": having(SCAN), "dry": times(DRY), "confirm": times(CONFIRM), "build": having(BUILD),
        "review": having(REVIEW), "code": having(CODE),
        "asked": sum(len(b["input"]["questions"]) for _, b in asked), "words": words, "source": having(SOURCE),
        "chars": sum(len(text) for _, text, at in results.values() if start <= at <= end),
        "context": sum(usage[k] for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")),
    }


def read_log(path):
    """runs/log.md → [(적은 시각, 회차 이름, 확인필요 건수 | None)]. 파일이 없으면 None."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return None
    rows = []
    for m in re.finditer(r"^\| (\d{4}-\d\d-\d\d \d\d:\d\d) \| ([^|]+) \|(.*)$", text, re.M):
        need = re.search(r"확인필요 (\d+)", m[3])
        rows.append((datetime.strptime(m[1], "%Y-%m-%d %H:%M").replace(tzinfo=KST), m[2].strip(),
                     int(need[1]) if need else None))
    return rows


def collect(projects, since):
    """→ [{"at", "session", "start", "end", "why" | 셈}] 시각 순. since(KST 날짜) 뒤에 배포한 회차만."""
    found = []
    for path in sorted(Path(projects).glob("*.jsonl")):
        if datetime.fromtimestamp(path.stat().st_mtime, KST) < since:
            continue
        sid = path.name[:8]
        events, broken = read_session(path)
        try:
            rounds = split_rounds(events)
        except UNKNOWN:
            found.append({"at": datetime.fromtimestamp(path.stat().st_mtime, KST), "session": sid, "start": None,
                          "end": None, "why": "모르는 전사록 꼴"})
            continue
        for start, end, at in rounds:
            if at < since:
                continue
            row = {"at": start or at, "session": sid, "start": start, "end": end}
            try:
                if broken:
                    raise Uncountable(f"깨진 줄 {broken}")
                row.update(measure(events, start, end))
            except Uncountable as e:
                row["why"] = str(e)
            except UNKNOWN:
                row["why"] = "모르는 전사록 꼴"
            found.append(row)
    return sorted(found, key=lambda r: r["at"])


def line(name, sid, r, need):
    f = {k: f"{v:g}" for k, v in r.items() if isinstance(v, (int, float))}
    return (f"| {name} | {sid} | {r['wall']:.1f}/{r['net']:.1f} | {f['tools']}({f['widget']}) | {f['fail']} | "
            f"{f['scan']}/{f['dry']}/{f['confirm']}/{f['build']}/{f['review']} | {f['code']} | {need} | {f['asked']} | "
            f"{f['words']} | {f['source']} | {r['chars']:,.0f} | {r['context']:,.0f} |  |")


def median(values):
    s = sorted(values)
    return (s[(len(s) - 1) // 2] + s[len(s) // 2]) / 2


def main(argv=None):
    ap = argparse.ArgumentParser(prog="round_metrics.py", description="운영 회차 지표(읽기만)")
    ap.add_argument("--since", required=True, type=lambda s: datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=KST),
                    metavar="YYYY-MM-DD", help="이 날(한국 날짜)부터 배포한 회차")
    ap.add_argument("--projects", default=PROJECTS, help="전사록 폴더")
    ap.add_argument("--log", default=LOG, help="runs/log.md")
    args = ap.parse_args(argv)
    if not Path(args.projects).is_dir():
        print("[FAIL] 전사록 폴더가 없다(--projects)")
        return 1
    rows = collect(args.projects, args.since)
    log = read_log(args.log)
    counted = [r for r in rows if "why" not in r]
    print(f"가계부 운영 회차 {len(rows)} (셈 {len(counted)} · 못 셈 {len(rows) - len(counted)}) · {args.since:%Y-%m-%d}부터")
    print("| 회차 | 세션 | 벽시계/대기 뺀(분) | 도구(mcp) | 실패 | 반복 | 즉석 코드 | 확인 | 문항 | 말 | 코드 읽기 | "
          "결과 글자 | 끝 문맥 | 정정/되묻기(손 판정) |")
    print("|" + "---|" * 14)
    seen, needs = set(), []
    for r in rows:
        name = f"{r['at']:%m-%d %H:%M}"
        if r["start"] and r["end"] and log is not None:
            mine = [x for x in log if r["start"].replace(second=0, microsecond=0) <= x[0] <= r["end"]]
            seen |= {x[1] for x in mine}
            need = sum(x[2] or 0 for x in mine)
        else:
            need = "못 셈"
        if "why" in r:
            print(f"| {name} | {r['session']} | 못 셈 — {r['why']} |" + " |" * 11)
            continue
        needs.append(need)
        print(line(name, r["session"], r, need))
    if counted:
        keys = [k for k, v in counted[0].items() if isinstance(v, (int, float))]
        for label, fn in (("합", sum), ("중앙", median)):
            need = "못 셈" if "못 셈" in needs else f"{fn(needs):g}"
            print(line(label, f"{len(counted)}회차", {k: fn([r[k] for r in counted]) for k in keys}, need))
    if log is None:
        print("[주의] log.md를 읽지 못했다 — '확인'을 못 세고 회차가 빠졌는지 견주지 못했다")
    else:
        lost = [name for at, name, _ in log
                if at >= args.since and re.fullmatch(r"\d{8}-\d{6}(-\d+)?", name) and name not in seen]
        print("log.md의 배포 기록은 모두 위에서 센 회차 안에 있다" if not lost else
              f"[주의] log.md에는 있는데 위에서 세지 못한 배포 {len(lost)}: {', '.join(lost)}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
