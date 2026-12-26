"""Offline checks for the conic generators and manual/optional model interface."""
import base64
from fractions import Fraction
import io
import json
import math
import os
import random
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import tutor as t
else:
    import tutor as t


def number(v):
    v = v.replace("−", "-")
    if "√" not in v:
        return float(Fraction(v))
    a, b = v.split("√")
    b, _, c = b.partition("/")
    return int(a or "1") * math.sqrt(int(b)) / int(c or "1")


def slope(v):
    return int(v.replace("−", "-").replace("+", "") + ("1" if not v.strip("+−") else ""))


def axes(text):
    a2, op, b2 = re.search(r"x²/(\d+)([+−])y²/(\d+)", text).groups()
    return int(a2), int(b2), 1 if op == "+" else -1


class PracticeTests(unittest.TestCase):
    def test_order_scope_count(self):
        self.assertEqual(t.practice("圆锥曲线", 15, 83), t.practice("", 15, 83))
        for name in ["数列", "函数最值", "抛物线离心率", "椭圆渐近线"]:
            with self.assertRaises(ValueError):
                t.practice(name, 2, 1)
        for n in [0, 101, True, 3.4]:
            with self.assertRaises(ValueError):
                t.practice("椭圆", n, 1)
        for topic in [*t.CURVES, *t._ALIASES, "双曲线弦长", "抛物线参数范围", "椭圆几何性质"]:
            rows = t.practice(topic, 100, 1)
            self.assertEqual(len({r["text"].split("\nA. ")[0] for r in rows}), 100)
            keys = [(t.KINDS.index(r["kind"]), r["difficulty"]) for r in rows]
            self.assertEqual(keys, sorted(keys))
            for r in rows:
                self.assertTrue(r["solution"] and r["answer"])
                self.assertIn(topic, "".join(r["tags"]) if topic in t._ALIASES else
                              "".join([k for k in r["tags"] if k in topic]))
                if r["kind"] == "单选题":
                    self.assertIn(r["answer"], r["text"].splitlines())
        self.assertEqual({x["kind"] for x in t.practice("圆锥曲线", 4, 1)}, set(t.KINDS[:4]))

    def test_multi(self):
        for row in t.practice("几何性质", 100, 27):
            a2, b2, s = axes(row["text"])
            a, c = math.isqrt(a2), math.isqrt(a2 - s*b2)
            correct = {f"右顶点为 ({a}, 0)", f"右焦点为 ({c}, 0)",
                       f"离心率为 {Fraction(c, a)}", f"焦距为 {2*c}"}
            opts = row["text"].splitlines()[1:]
            self.assertEqual("".join(x[0] for x in opts if x[3:] in correct), row["answer"])
            self.assertIn(len(row["answer"]), (2, 3))

    def test_basic_equations_and_single_choices(self):
        rng = random.Random(112)
        for _ in range(100):
            for curve in t.CURVES[:2]:
                text, answer, _ = t._axes_eq(rng, curve)
                c = int(re.search(r"F₂\((\d+),", text)[1])
                a = int(re.search(r"为 (\d+)，", text)[1])//2
                a2, b2, s = axes(answer)
                self.assertEqual(a*a, a2)
                self.assertEqual(c*c, a2-s*b2)
                self.assertEqual(s > 0, "距离之和" in text)
                text, answer, _ = t._ecc(rng, curve)
                a2, b2, s = axes(text)
                self.assertAlmostEqual(number(answer[3:])**2, 1-s*b2/a2)
            text, answer, _ = t._asymptote(rng, "双曲线")
            a2, b2, _ = axes(text)
            self.assertAlmostEqual(number(answer[3:])**2, b2/a2)
            text, answer, _ = t._focus(rng, "抛物线")
            coeff, z = re.search(r"²=([−\d]+)([xy])", text).groups()
            h = number(coeff)/4
            point = tuple(map(number, answer[4:-1].split(", ")))
            self.assertEqual(point, (h, 0) if z == "x" else (0, h))

    def test_chord_endpoints(self):
        for r in t.practice("弦长", 100, 88):
            text = r["text"]
            parts = re.fullmatch(r"（1）(.*?)\s*（2）(.+)", r["answer"]).groups()
            k, h = re.search(r"=[ ]*([−\d]*)[xy]\+(\d+)", text).groups()
            k, h = slope(k), int(h)
            if "抛物线" in text:
                p = int(re.search(r"y²=(\d+)x", text)[1])/4
                y, width = number(parts[0])/2, number(parts[1])/math.hypot(1,k)/2
                for z in (y+width, y-width):
                    self.assertAlmostEqual(z*z, 4*p*(k*z+h))
            else:
                a2,b2,s = axes(text)
                mx, my = [number(v) for v in parts[0][1:-1].split(", ")]
                self.assertAlmostEqual(my, k*mx+h)
                half = number(parts[1])/math.hypot(1,k)/2
                for x in (mx+half, mx-half):
                    self.assertAlmostEqual(x*x/a2+s*(k*x+h)**2/b2, 1)

    def test_position(self):
        for r in t.practice("参数范围", 100, 4):
            text, ans = r["text"], r["answer"]
            k = slope(re.search(r"y=([−\d]*)x\+m", text)[1])
            if "抛物线" in text:
                p = int(re.search(r"y²=(\d+)x", text)[1])/4
                self.assertEqual(ans[:2], "m<" if k>0 else "m>")
                self.assertAlmostEqual(number(ans[2:]), p/k)
            else:
                a2, b2, s = axes(text)
                if s == 1:
                    self.assertTrue(ans.startswith("−"))
                    upper = ans.split("<m<")[1]
                    self.assertEqual(ans, f"−{upper}<m<{upper}")
                else:
                    upper = ans.split(" 或 m>")[1]
                    self.assertEqual(ans, f"m<−{upper} 或 m>{upper}")
                self.assertAlmostEqual(number(upper)**2, a2*k*k + s*b2)

    def test_fixed_point(self):
        for r in t.practice("定点定值", 100, 54):
            a2, b2, s = axes(r["text"])
            a, q = map(int, r["answer"][1:-1].split(", "))
            value = number(re.search(r"斜率之和为 ([^。]+)", r["text"])[1])
            self.assertEqual(a*a, a2)
            # Construct real chords through (a,q) and measure both slopes from P.
            tested = 0
            for k in (0, 1, 2, 3, 5, 10):
                h = q-k*a
                u, v, w = 1/a2+s*k*k/b2, 2*s*k*h/b2, s*h*h/b2-1
                d = v*v-4*u*w
                if not u or d < 1e-10:
                    continue
                x1, x2 = (-v+math.sqrt(d))/(2*u), (-v-math.sqrt(d))/(2*u)
                self.assertAlmostEqual((k*x1+h)/(x1-a)+(k*x2+h)/(x2-a), value, places=5)
                tested += 1
            self.assertTrue(tested)

    def test_parabola_minimum(self):
        for seed in range(100):
            text, ans, _ = t._parabola_min(random.Random(seed), "抛物线")
            p, h, y = map(int, re.search(r"y²=(\d+)x 的焦点，点 A\((\d+), (\d+)\)", text).groups())
            x = y*y/p
            self.assertAlmostEqual(math.hypot(x-p/4, y)+abs(h-x), number(ans))


class ReplyTests(unittest.TestCase):
    example = dict(text="x=3，求 2x。", solution="代入得 2×3=6。", answer="6",
                   kind="填空题", difficulty=1, tags=["代数"])
    config = dict(SHIJUAN_AI_BASE_URL="https://example.invalid/v1", SHIJUAN_AI_MODEL="model",
                  SHIJUAN_AI_KEY="mock-key")

    def test_parse(self):
        fence = chr(96)*3
        v = dict(self.example, tags=[" 代数 ", "代数"], id="foreign-id")
        raw = f"{fence}json\n{json.dumps(v)}\n{fence}"
        self.assertEqual(t.parse_reply(raw, "vary"), self.example)
        self.assertEqual(set(t.parse_reply(raw, "solve")), {"solution","answer","tags","difficulty"})
        for malformed in ["", "未作答", "[]", "{}", json.dumps(dict(error="缺图")),
                          json.dumps(dict(v, tags="代数")), json.dumps(dict(v, kind="错误")),
                          json.dumps(dict(v, difficulty=True)), json.dumps(dict(v, difficulty=8))]:
            with self.assertRaises(ValueError):
                t.parse_reply(malformed, "vary")

    def test_grade(self):
        grade = dict(score=3.5, cause="计算失误", feedback="注意运算顺序。")
        self.assertEqual(t.parse_reply(json.dumps(grade), "grade", 5), grade)
        for invalid in [True, -1, 5.5, "5", None, math.nan, math.inf]:
            with self.assertRaises(ValueError):
                t.parse_reply(json.dumps(dict(grade, score=invalid)), "grade", 5)
        with self.assertRaises(ValueError):
            t.prompt(self.example, "grade")

    def test_manual_offline(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(t.request, "build_opener") as op:
            self.assertFalse(t.configured())
            with self.assertRaises(ValueError):
                t.ask(self.example, "solve")
            q = dict(self.example, image="private_path", student="latest", title="private_title")
            for action in ("grade", "solve", "vary"):
                p = t.prompt(q, action)
                self.assertNotIn("private", p)
                self.assertIn("中国普通高中", p)
                self.assertEqual("latest" in p, action == "grade")
            op.assert_not_called()

    def test_settings(self):
        with patch.dict(os.environ, self.config):
            for url in ("http://localhost:8888/v1", "http://127.0.0.1:8000/v1",
                        "https://example.invalid/v1/chat/completions"):
                os.environ["SHIJUAN_AI_BASE_URL"] = url
                self.assertTrue(t.configured())
                self.assertTrue(t._settings()[0].endswith("v1/chat/completions"))
            for url in ("file:///invalid", "https://a:b@example.invalid", "https://example.invalid/?token",
                        "http://example.invalid", "https://example.invalid:abc"):
                os.environ["SHIJUAN_AI_BASE_URL"] = url
                self.assertFalse(t.configured())

    def test_model_mock(self):
        from PIL import Image
        with patch.dict(os.environ, self.config), patch.object(t.request, "build_opener") as op:
            conn = op.return_value.open
            msg = dict(choices=[dict(message=dict(content=json.dumps(self.example)))])
            conn.return_value.__enter__.return_value.read.return_value = json.dumps(msg).encode()
            with tempfile.TemporaryDirectory() as root:
                path = Path(root)/"private_path.png"
                Image.new("RGB", (20, 60), "white").save(path)
                self.assertEqual(t.ask(dict(self.example, image=path), "vary"), self.example)
            req = conn.call_args.args[0]
            self.assertEqual(req.full_url, "https://example.invalid/v1/chat/completions")
            self.assertNotIn(b"private_path", req.data)
            self.assertNotIn(b"mock-key", req.data)
            url = json.loads(req.data)["messages"][1]["content"][1]["image_url"]["url"]
            with Image.open(io.BytesIO(base64.b64decode(url.split(",")[1]))) as img:
                self.assertEqual(img.size, (20, 60))
            conn.side_effect = OSError("mock-key")
            with self.assertRaises(ValueError) as err:
                t.ask(self.example, "solve")
            self.assertNotIn("mock-key", str(err.exception))


if __name__ == "__main__":
    unittest.main()
