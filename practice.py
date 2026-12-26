"""从离线题库按学科分发，可指定一个或多个专题。"""
import random
import practice_lang
import practice_stem
import tutor
from school import KINDS

BANKS = {s: module for module in (practice_lang, practice_stem) for s in module.TOPICS}
CONICS = ('圆锥曲线', *tutor.CURVES, '离心率', '弦长', '韦达定理', '定点定值')


def limits(subject):
    bank = BANKS[subject]
    result = {t: getattr(bank, 'LIMITS', {}).get((subject, t), 10) for t in bank.TOPICS[subject]}
    if subject == '数学':
        result.update(dict.fromkeys(CONICS, 100))
    return result


def generate(subject, topics, count, seed):
    if subject not in BANKS:
        raise ValueError('请选择语文、数学、英语、物理、化学或生物。')
    if isinstance(topics, str):
        topics = [topics]
    if not isinstance(topics, list) or not topics or not all(isinstance(t, str) and t.strip() for t in topics):
        raise ValueError('请选择练习专题。')
    topics = list(dict.fromkeys(t.strip() for t in topics))
    bank = BANKS[subject]
    caps = limits(subject)
    # 旧版自定义圆锥曲线细分专题仍由原生成器校验和处理。
    if subject == '数学' and len(topics) == 1 and topics[0] not in bank.TOPICS[subject]:
        return tutor.practice(topics[0], count, seed)
    if any(t not in caps for t in topics):
        raise ValueError('本学科暂未收录该专题，可在题库筛选原题，或从原题生成变式。')
    if sum(t in CONICS for t in topics) > 1:
        raise ValueError('圆锥曲线及其细分专题请选择一项，避免重复抽题。')
    limit = min(100, sum(caps[t] for t in topics))
    if type(count) is not int or not len(topics) <= count <= limit:
        raise ValueError(f'请选择 {len(topics)} 至 {limit} 题，每个专题至少一题。')
    sizes = dict.fromkeys(topics, 0)
    left = count
    while left:
        for t in topics:
            if left and sizes[t] < caps[t]:
                sizes[t] += 1
                left -= 1
    rng = random.Random(seed)
    rows = []
    for t, n in sizes.items():
        key = rng.getrandbits(64)
        if subject == '数学' and t in CONICS:
            rows.extend(tutor.practice(t, n, key))
        else:
            rows.extend(bank.generate(subject, t, n, key))
    if len(rows) != count or len({q['text'] for q in rows}) != count:
        raise ValueError('可用题目不足，请减少题量或调整专题。')
    return sorted(rows, key=lambda q: (KINDS.index(q['kind']), q['difficulty']))
