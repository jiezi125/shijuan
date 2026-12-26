"""语文和英语离线练习的内容完整性与组题边界。"""
import re
import unittest

if __package__:
    from . import practice_lang as bank
    from .school import KINDS
else:
    import practice_lang as bank
    from school import KINDS


class LanguagePracticeTests(unittest.TestCase):
    def test_catalog_and_complete_exercises(self):
        self.assertEqual(list(bank.TOPICS), ["语文", "英语"])
        seen = set()
        for subject, topics in bank.TOPICS.items():
            self.assertGreaterEqual(len(topics), 5)
            for topic in topics:
                with self.subTest(subject=subject, topic=topic):
                    limit = bank.LIMITS[subject, topic]
                    self.assertGreaterEqual(limit, 5)
                    rows = bank.generate(subject, topic, limit, 123)
                    self.assertEqual(len(rows), limit)
                    for q in rows:
                        self.assertNotIn(q["text"], seen)
                        seen.add(q["text"])
                        self.assertIn(q["kind"], KINDS)
                        self.assertIn(q["difficulty"], range(1, 6))
                        self.assertGreater(q["max_score"], 0)
                        self.assertTrue(0 < q["blank"] <= 22)
                        self.assertEqual(q["tags"][0], topic)
                        self.assertGreaterEqual(len(q["tags"]), 2)
                        self.assertTrue(q["answer"].strip())
                        self.assertRegex(q["solution"], "[一-龥]")
                        if q["kind"] == "单选题":
                            options = q["text"].splitlines()[-4:]
                            self.assertEqual([row[:3] for row in options],
                                             ["A. ", "B. ", "C. ", "D. "])
                            self.assertIn(q["answer"], options)
                            self.assertEqual(len({row[3:] for row in options}), 4)

    def test_english_group_answers(self):
        for topic in ("完形填空", "语法填空"):
            for q in bank.generate("英语", topic, bank.LIMITS["英语", topic], 5):
                self.assertEqual(q["text"].count("____"), 3)
                self.assertEqual(q["max_score"], 3 if topic == "完形填空" else 4.5)
                answers = q["answer"].split("   ")
                explanations = q["solution"].splitlines()
                self.assertEqual((len(answers), len(explanations)), (3, 3))
                for i in range(3):
                    label = f"({i+1}) "
                    self.assertIn(label + "____", q["text"])
                    self.assertTrue(answers[i].startswith(label))
                    self.assertTrue(explanations[i].startswith(label))
                    if topic == "完形填空":
                        line = q["text"].splitlines()[i-3]
                        self.assertTrue(line.startswith(label))
                        options = line[len(label):].split("    ")
                        self.assertEqual(len(options), 4)
                        self.assertIn(answers[i][len(label):], options)

    def test_writing_models(self):
        for subject, topic in [("语文", "写作"), ("英语", "应用文写作")]:
            for q in bank.generate(subject, topic, bank.LIMITS[subject, topic], 1):
                self.assertEqual(q["kind"], "写作题")
                self.assertIn(f"自评共{q['max_score']}分", q["solution"])
                self.assertGreaterEqual(q["blank"], 10)
                if subject == "语文":
                    for point in ("参考立意", "①", "②", "回应"):
                        self.assertIn(point, q["answer"])
                else:
                    self.assertIn("Dear ", q["answer"])
                    self.assertTrue(q["answer"].endswith("Li Hua"))
                    self.assertTrue(70 <= len(re.findall("[A-Za-z]+", q["answer"])) <= 90)

    def test_reproducible_without_mutating_bank(self):
        for subject, topic in bank.LIMITS:
            for seed in (0, 7, 125):
                result = bank.generate(subject, topic, 3, seed)
                self.assertEqual(len({q["text"] for q in result}), 3)
                self.assertEqual(result, bank.generate(subject, topic, 3, seed))
                result[0]["tags"].append("自定义")
                self.assertNotIn("自定义", bank.generate(subject, topic, 3, seed)[0]["tags"])

    def test_invalid_subject_topic_and_count(self):
        for key in [("英语", "文言文阅读"), ("语文", "语法填空"), ("数学", "写作")]:
            with self.assertRaises(ValueError):
                bank.generate(*key, 1, 42)
        for key, limit in bank.LIMITS.items():
            for invalid in (0, -1, limit+1, True, 1.5, "2"):
                with self.assertRaises(ValueError):
                    bank.generate(*key, invalid, 42)


if __name__ == "__main__":
    unittest.main()
