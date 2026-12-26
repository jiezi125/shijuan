"""从题干重算代表性题目的答案，同时覆盖随机变式的结构和选项。"""
from fractions import Fraction
from itertools import combinations
import re
import unittest

import practice_stem as stem
from school import scores


def numbers(s):
    return [Fraction(v) for v in re.findall(r"[0-9]+(?:[./][0-9]+)?", s)]


class PracticeStemTests(unittest.TestCase):
    def test_all_subjects(self):
        self.assertEqual(set(stem.TOPICS), {"数学", "物理", "化学", "生物"})
        for subject, topics in stem.TOPICS.items():
            self.assertGreaterEqual(len(topics), 5)
            for topic in topics:
                for seed in range(24):
                    with self.subTest(subject=subject, topic=topic, seed=seed):
                        rows = stem.generate(subject, topic, 10, seed)
                        self.assertEqual(rows, stem.generate(subject, topic, 10, seed))
                        self.assertEqual(len({q["text"].split("\nA. ")[0] for q in rows}), 10)
                        self.assertGreaterEqual(len({q["tags"][1] for q in rows}), 2)
                        for q in rows:
                            self.assertIn(topic, q["tags"])
                            self.assertEqual(scores(subject)[q["kind"]], q["max_score"])
                            self.assertIn(q["difficulty"], range(1, 6))
                            self.assertTrue(q["answer"])
                            self.assertGreaterEqual(len(q["solution"].splitlines()), 2)
                            if q["kind"] == "单选题":
                                lines = q["text"].splitlines()[1:]
                                self.assertEqual(len(set(v[3:] for v in lines)), 4)
                                self.assertIn(q["answer"], lines)

    def test_validation(self):
        for bad in [0, -2, 11, 4.5, False, True, "5"]:
            with self.assertRaises(ValueError):
                stem.generate("数学", "数列", bad, 1)
        with self.assertRaises(ValueError):
            stem.generate("物理", "溶液", 3, 1)
        with self.assertRaises(ValueError):
            stem.generate("历史", "函数", 3, 1)

    def test_probability_and_statistics(self):
        for seed in range(20):
            for q in stem.generate("数学", "概率统计", 10, seed):
                values = numbers(q["text"].split("\n")[0])
                if "方差" in q["tags"]:
                    a, b, c, shift = values
                    data = [x+shift for x in (a,b,c)]
                    mean = sum(data)/3
                    self.assertEqual(sum((x-mean)**2 for x in data)/3, numbers(q["answer"])[0])
                else:
                    red, white = map(int, values)
                    outcomes = list(combinations("R"*red + "W"*white, 2))
                    probs = [Fraction(sum(a == b for a,b in outcomes), len(outcomes)),
                             Fraction(sum("R" in pair for pair in outcomes), len(outcomes))]
                    self.assertEqual(probs, numbers(q["answer"]))

    def test_motion_and_circuit(self):
        for seed in range(20):
            for q in stem.generate("物理", "运动学", 10, seed):
                v, a, t = numbers(q["text"].split("\n")[0])
                if "刹车问题" in q["tags"]:
                    self.assertGreater(t, v/a)
                    self.assertEqual(numbers(q["answer"]), [v**2/(2*a), v**2/(2*a*t)])
                else:
                    self.assertEqual(numbers(q["answer"]), [(v*t+a*t*t/2)/t])
            for q in stem.generate("物理", "电路", 10, seed):
                if q["kind"] == "实验题":
                    i, u, j, v = numbers(q["text"])
                    e, r = numbers(q["answer"])
                    self.assertEqual(e-i*r, u)
                    self.assertEqual(e-j*r, v)

    def test_concentration_and_titration(self):
        for seed in range(20):
            for q in stem.generate("化学", "化学实验", 10, seed):
                if "酸碱中和滴定" in q["tags"]:
                    c, v, first, second, bad = numbers(q["text"])
                    self.assertGreater(bad, second)
                    self.assertEqual(numbers(q["answer"]), [c*(first+second)/(2*v)])
                    self.assertRegex(q["answer"], r"^0\.1[0-9]{3} ")
                else:
                    v, c, mass = numbers(q["text"])
                    self.assertEqual(numbers(q["answer"]), [v*c*mass/1000])

    def test_dna(self):
        for seed in range(20):
            for q in stem.generate("生物", "DNA复制", 10, seed):
                if "半保留复制" in q["tags"]:
                    start, n = map(int,numbers(q["text"]))
                    yes, fraction = numbers(q["answer"])
                    self.assertEqual(yes, 2*start)
                    self.assertEqual(yes/fraction, start*2**n)
                else:
                    size, adenine, n = map(int,numbers(q["text"]))
                    g, added = numbers(q["answer"])
                    self.assertEqual(g+adenine, size)
                    self.assertEqual(added, sum(g*2**i for i in range(n)))


if __name__ == "__main__":
    unittest.main()
