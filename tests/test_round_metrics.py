"""
회귀 테스트 — scripts/round_metrics.py (운영 회차 지표 · 전사록 읽기만)

실행: $PY -m unittest tests.test_round_metrics

전사록은 합성만 쓴다(공개 저장소). 실제 전사록의 글·명령·금액·가맹점을 넣지 않는다.
"""
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import round_metrics as rm  # noqa: E402

SECRET = ["시험가맹점", "1,234,567", "시험비밀말", "시험명령글"]     # 출력에 나오면 안 되는 합성 낱말
DEPLOY = "$RUN deploy --run latest --confirm 0a1b2c3d && { $RUN live --run latest; $RUN record --run latest; }"
START = datetime(2026, 12, 3, 8, 0, tzinfo=timezone(timedelta(hours=9)))


class Session:
    """합성 전사록. 시각은 START부터의 초로 준다."""

    def __init__(self):
        self.rows, self.n = [], 0

    def add(self, sec, kind, content, **more):
        at = (START + timedelta(seconds=sec)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        self.rows.append({"type": kind, "timestamp": at, "isSidechain": False,
                          "message": {"content": content, **more.pop("message", {})}, **more})
        return self

    def say(self, sec, text="시험비밀말"):
        return self.add(sec, "user", text, origin={"kind": "human"})

    def use(self, sec, name="Bash", took=1, error=False, result="시험가맹점 1,234,567", **inputs):
        """도구 호출과 결과 → 도구 id."""
        self.n += 1
        tid = f"toolu_{self.n}"
        self.add(sec, "assistant", [{"type": "tool_use", "id": tid, "name": name, "input": inputs}],
                 message={"usage": {"input_tokens": self.n, "cache_read_input_tokens": 2000,
                                    "cache_creation_input_tokens": 19}})
        if took is not None:
            self.add(sec + took, "user", [{"type": "tool_result", "tool_use_id": tid, "is_error": error,
                                           "content": [{"type": "text", "text": result}]}])
        return tid

    def note(self, sec, tid, status="completed"):
        return self.add(sec, "user", f"<task-notification>\n<tool-use-id>{tid}</tool-use-id>\n"
                                     f"<status>{status}</status>\n</task-notification>",
                        origin={"kind": "task-notification"})

    def round(self, sec):
        """가장 작은 회차: 말 → scan → 배포 말 → 배포 → 끝 알림(60초)."""
        self.say(sec)
        self.use(sec + 5, command="$IMP scan")
        self.say(sec + 30)
        self.note(sec + 60, self.use(sec + 32, command=DEPLOY, run_in_background=True))
        return self


class RoundMetrics(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="metrics-")
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.log = self.dir / "log.md"
        self.log.write_text("", encoding="utf-8")

    def put(self, name, session, tail=""):
        text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in session.rows) + tail
        (self.dir / f"{name}-0000.jsonl").write_text(text, encoding="utf-8")

    def rows(self, since="2026-12-01"):
        return rm.collect(self.dir, datetime.strptime(since, "%Y-%m-%d").replace(tzinfo=rm.KST))

    def run_main(self, since="2026-12-01"):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = rm.main(["--since", since, "--projects", str(self.dir), "--log", str(self.log)])
        self.assertEqual(rc, 0, buf.getvalue())
        return buf.getvalue()

    def test_two_rounds_in_one_session_are_counted_apart(self):
        """한 세션 · 배포 둘 → 앞 회차 끝에서 나눈다. 셈 규칙마다 값 하나씩, 회차 밖의 일은 안 센다(3-4)."""
        s = Session()
        s.add(0, "user", "<command-name>/model</command-name>", origin={"kind": "human"})   # 말로 안 센다
        s.say(10)
        s.use(20, "mcp__x__plan")
        s.use(30, command="$IMP scan")
        s.use(40, command="$PY -c 'print(1)'; grep x pc_import.py")                          # 즉석 코드 · 코드 읽기
        s.use(50, command="$IMP apply --run a && $IMP apply --run a \\\n  --confirm", error=True)
        s.use(60, "AskUserQuestion", took=100, questions=[{"question": "시험비밀말"}] * 2)
        s.use(170, command="$RUN build --csv a && $RUN review --run latest")
        s.say(200)                                                                          # 앞 사건(171초)에서 29초 기다림
        first = s.use(210, command=DEPLOY, run_in_background=True)
        s.note(215, "toolu_other")                                                          # 다른 작업의 끝 알림
        s.note(250, first)
        s.use(260, command="$PY -c 1")                                                      # 회차 사이
        s.round(300)
        s.say(400)
        s.use(410, command="cat <<'E' > a.md\n" + DEPLOY + "\nE")                            # 글 속의 배포 명령
        s.use(420, command='echo "$RUN deploy --confirm x"')
        s.use(430, command='RUN="$PY pc_run.py --rehearsal"\n$RUN deploy --run latest --confirm x')
        self.put("aaaaaaaa", s)
        a, b = self.rows()
        want = {"wall": 4.0, "net": (240 - 129) / 60, "tools": 7, "widget": 1, "fail": 1, "scan": 1, "dry": 1, "confirm": 1,
                "build": 1, "review": 1, "code": 1, "source": 1, "asked": 2, "words": 2,
                "chars": 7 * len("시험가맹점 1,234,567"), "context": 7 + 2019}
        self.assertEqual({k: round(a[k], 6) for k in want}, {k: round(v, 6) for k, v in want.items()})
        self.assertEqual([b[k] for k in ("wall", "tools", "code", "words")], [1.0, 2, 0, 2])
        self.log.write_text("| 2026-12-03 08:02 | 내역 20261203-080200 | a | b | +1/-0 | 확인필요 4·보류 0 | 시험가맹점 |\n"
                            "| 2026-12-03 08:04 | 20261203-080300 | a | b |\n"
                            "| 2026-12-03 08:06 | 20261203-080500 | a | b |\n", encoding="utf-8")
        out = self.run_main()
        self.assertIn("운영 회차 2 (셈 2 · 못 셈 0)", out)
        self.assertRegex(out, r"\| 12-03 08:00 \| aaaaaaaa \| 4\.0/1\.9 \| 7\(1\) \| 1 \| 1/1/1/1/1 \| 1 \| 4 \| 2 \| 2 \|")
        self.assertRegex(out, r"\| 합 \| 2회차 \| 5\.0/2\.5 \| 9\(1\) \| 1 \| 2/1/1/1/1 \| 1 \| 4 \| 2 \| 4 \|")
        self.assertIn("모두 위에서 센 회차 안에 있다", out)

    def test_failed_deploy_does_not_close_the_round(self):
        s = Session().say(0)
        s.note(20, s.use(10, command=DEPLOY, run_in_background=True), status="failed")
        s.say(30)
        s.note(60, s.use(40, command=DEPLOY, run_in_background=True))
        self.put("aaaaaaaa", s)
        (r,) = self.rows()
        self.assertEqual((r["wall"], r["tools"], r["words"]), (1.0, 2, 2))

    def test_unknown_shape_is_uncountable_not_zero(self):
        """모르는 꼴이면 0이 아니라 '못 셈' · 전사록에서 못 찾은 배포는 log.md로 알린다."""
        def without(change):
            s = Session().round(0)
            change(s)
            return s
        cases = {
            "앞선 사용자 말 없음": without(lambda s: [r.pop("origin", None) for r in s.rows]),
            "성공한 배포의 끝 알림 없음": without(lambda s: s.rows.pop()),
            "결과를 못 찾은 도구": without(lambda s: s.rows.pop(2)),
            "모르는 전사록 꼴": without(lambda s: [r["message"].pop("usage", None) for r in s.rows]),
        }
        for i, (why, s) in enumerate(cases.items()):
            self.put(f"{i}aaaaaaa", s)
        self.put("8aaaaaaa", Session().round(0), tail="{시험비밀말\n{}\n")          # 가운데 깨진 줄
        self.put("9aaaaaaa", Session().round(0), tail='{"type": "us')                # 쓰고 있는 마지막 줄 → 센다
        got = {r["session"]: r.get("why") for r in self.rows()}
        self.assertEqual(got, {**{f"{i}aaaaaaa": why for i, why in enumerate(cases)}, "8aaaaaaa": "깨진 줄 1",
                               "9aaaaaaa": None})
        self.log.write_text("| 2026-12-05 09:00 | 20261205-085900 | a |\n", encoding="utf-8")
        out = self.run_main()
        self.assertIn("(셈 1 · 못 셈 5)", out)
        self.assertIn("못 셈 — 결과를 못 찾은 도구", out)
        self.assertIn("세지 못한 배포 1: 20261205-085900", out)
        self.log.unlink()
        self.assertIn("log.md를 읽지 못했다", self.run_main())

    def test_since_is_the_deploy_day_in_korea(self):
        self.put("aaaaaaaa", Session().round(0))                 # 12-03 08:00 KST = 12-02 23:00 UTC
        self.assertEqual(len(self.rows("2026-12-03")), 1)
        self.assertEqual(len(self.rows("2026-12-04")), 0)

    def test_output_has_no_text_and_nothing_is_written(self):
        """출력에 금액·가맹점·명령·대화 0 · 쓰기 0(3-5) — 못 센 회차의 까닭 글에도."""
        s = Session().round(0)
        s.use(100, command="시험명령글 " + DEPLOY)
        self.put("aaaaaaaa", s)
        self.put("bbbbbbbb", Session().round(0), tail="{시험비밀말 1,234,567\n{}\n")
        self.log.write_text("| 2026-12-03 08:01 | 20261203-080000 | 시험가맹점.csv | 1,234,567 | 시험명령글 |\n", encoding="utf-8")

        def state():
            return {p.name: (hashlib.md5(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns) for p in self.dir.iterdir()}
        before = state()
        out = self.run_main()
        self.assertEqual(state(), before)
        self.assertIn("(셈 1 · 못 셈 1)", out)
        for word in SECRET + ["$RUN", "0a1b2c3d", "scan"]:
            self.assertNotIn(word, out)


if __name__ == "__main__":
    unittest.main()
