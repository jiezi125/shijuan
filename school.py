"""六科共用的题型、建议分值和答题空间。单题校对值优先。"""
SUBJECTS = ('语文', '数学', '英语', '物理', '化学', '生物')
# 顺序同时用于题库、组卷预览和导出。各省和学校分值不一，默认值仅供校对。
SPACE = {
    '单选题': .55, '多选题': .8, '填空题': 1.35, '默写题': 2.5,
    '完形填空': 1.5, '语法填空': 2, '阅读题': 5, '翻译题': 4, '简答题': 4,
    '实验题': 6, '计算题': 8, '解答题': 8, '写作题': 14, '其他': 2,
}
KINDS = tuple(SPACE)
_DEFAULTS = dict(zip(KINDS, (5, 6, 5, 2, 1, 1.5, 4, 4, 4, 8, 10, 12, 15, 5)))
_SCORES = {
    '语文': {'单选题': 3, '填空题': 2, '写作题': 60},
    '英语': {'单选题': 2.5, '填空题': 1.5, '阅读题': 2.5},
    '物理': {'单选题': 4}, '化学': {'单选题': 3}, '生物': {'单选题': 2},
}
GUIDE = {
    '语文': '阅读题先定位原文，再从文本证据归纳得分点。翻译落实关键词和句式。作文给出审题、立意、提纲与示例，允许有依据的不同答案。',
    '数学': '交代定义域、等号条件与分类讨论，验根并检查是否漏解。每一步写明所用定理或转化。',
    '英语': '保留英文原句和选项，用中文解释上下文线索、语法和干扰项。写作用英文示范，核对题目的体裁、要点、语域和词数要求。',
    '物理': '先明确研究对象、过程和正方向，再列规律和适用条件。说明图像与受力，代入数据后检查单位和结果是否合理。',
    '化学': '写清反应条件、物质状态和可观察现象，核对原子、电荷与电子守恒。实验题区分操作、证据和结论。',
    '生物': '用教材术语串起条件、机制与结论。遗传题说明假设与概率，探究题分清自变量、因变量、对照和结论适用范围。',
}
CAUSES = {
    '语文': ['定位偏差', '概括不全', '翻译漏词', '审题偏题'],
    '数学': ['计算失误', '分类遗漏', '条件漏验', '思路受阻'],
    '英语': ['词义误判', '长难句理解', '时态语态', '写作要点遗漏'],
    '物理': ['过程划分', '受力分析', '单位换算', '方向判断'],
    '化学': ['方程式配平', '反应条件', '守恒关系', '实验现象'],
    '生物': ['术语不准', '因果颠倒', '对照缺失', '概率计算'],
}


def scores(subject):
    return {**_DEFAULTS, **_SCORES.get(subject, {})}


def single_subject(subjects):
    """同科可以跨卷、跨专题。旧版无学科标记的独立导出仍可使用。"""
    unique = set(subjects)
    if not unique:
        raise ValueError('请先加入题目')
    if len(unique) != 1:
        raise ValueError('每本练习册只能包含一个学科，请分科导出。')
    return unique.pop()


def sort_key(q):
    kind = q.get('kind')
    return (KINDS.index(kind) if kind in KINDS else len(KINDS), q.get('difficulty') or 3)


def catalog():
    import curriculum
    import practice
    return {
        subject: dict(tags=list(curriculum.TOPICS[subject]), practice=practice.limits(subject),
                      scores=scores(subject), causes=CAUSES[subject])
        for subject in SUBJECTS
    }
