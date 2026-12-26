"""拾卷语文、英语短练。每个题组独立携带材料，方便按考点抽取和重排。"""
import random
from copy import deepcopy


def _item(kind, tag, level, score, space, text, answer, solution):
    return dict(kind=kind, tags=[tag], difficulty=level, max_score=score,
                blank=space, text=text, answer=answer, solution=solution)


def _choice(tag, level, text, options, correct, solution, score=3):
    choices = [f"{letter}. {value}" for letter, value in zip("ABCD", options)]
    return _item("单选题", tag, level, score, .7, "\n".join([text, *choices]),
                 choices["ABCD".index(correct)], solution)


def _poem(tag, level, title, lines, task, answer, solution):
    return _item("简答题", tag, level, 6, 5,
                 f"阅读下面这首诗，完成题目。\n{title}\n{lines}\n{task}",
                 answer, solution)


_CHINESE = {
    "现代文阅读": [
        _item("阅读题", "细节描写", 2, 4, 4,
              "父亲一向说，去县城上学有什么稀奇。发车时，他只朝我扬了扬下巴。"
              "车绕过街角，我从后窗望去，父亲还举着那只替我拎了半天行李的手，五指慢慢地张开，又合上。\n"
              "结尾为什么特写父亲的手？结合前文简要分析。",
              "手上仿佛还留着行李的重量，动作写出父亲的牵挂与不舍。它与先前的轻描淡写形成反差，表现父爱的含蓄。",
              "先联系“拎了半天”理解手的动作，再对照“有什么稀奇”“只朝我扬了扬下巴”。"
              "写出动作中的情感得2分，说明与前文的反差及人物性格得2分。"),
        _item("阅读题", "论证评价", 3, 4, 4,
              "图书馆延长了周末的开放时间。这个月，周末进馆人次比上月增长三成。"
              "馆刊据此断言，延长开放时间已经使本市居民养成了阅读习惯。\n"
              "这段论证存在哪两处不足？",
              "进馆人次增加不能直接证明居民养成了阅读习惯。前后两个月的差异也可能由考试季等因素造成。",
              "先看指标。人次包含重复来访，也没有记录持续阅读行为（2分）。"
              "再看因果。仅有前后对比，尚未排除其他因素（2分）。"),
        _item("阅读题", "线索与结构", 3, 6, 5,
              "小时候，巷口一响起磨刀石的沙沙声，我就知道爷爷回来了。搬家那天，爷爷把石头垫在箱底，说不占地方。"
              "十年后，我在新家的厨房给女儿磨剪刀。她从房里跑出来，说，爸爸，你回来了。\n"
              "“沙沙声”在文中起什么作用？请从结构和情感两方面作答。",
              "声音引出童年记忆，借磨刀石贯穿搬家前后，结尾以女儿的话呼应开头。熟悉的声音连接三代人，寄托对家和亲情的眷恋。",
              "定位开头的听声识人（2分），追踪石头随家迁移和结尾的呼应（2分），"
              "再从“我”由孩子成为父亲这一变化提炼代际传承（2分）。"),
        _choice("信息筛选", 2,
                "为了减少对夜行动物的干扰，公园在步道安装了感应灯。夜间有人经过时，附近几盏灯会依次调亮，"
                "行人离开后又恢复低亮度。试用期间，公园尚未统计动物活动的变化。\n"
                "根据材料，下列说法正确的一项是",
                ["步道照明整夜关闭", "感应灯只在动物靠近时调亮", "行人离开后，灯光会变暗", "试用结果已证实动物数量增加"],
                "C", "“恢复低亮度”说明灯光变暗，仍有照明。触发条件是行人经过。末句明确说明动物活动的变化还有待统计。"),
        _item("阅读题", "材料比较", 4, 6, 5,
              "材料一  社区把老厂房改成了展馆，保留了冲压机和车间布局。参观者可以沿着原来的生产线走一遍。\n"
              "材料二  老工人希望每台机器旁都放一副耳机，让孩子们听听当年师傅怎样带徒弟，工友们又怎样给机器起外号。\n"
              "两则材料保护工业记忆的侧重点有何不同？结合材料提出一项兼顾两者的展览设计。",
              "材料一侧重保存实物和空间，材料二侧重记录劳动者的经验与情感。可在原生产线设置分站导览，观众走到各台机器前就能听到相关工人的口述。",
              "分别抓住“冲压机和车间布局”与“带徒弟”“起外号”，各2分。设计要把具体设备与相应口述内容联系起来，得2分。"),
    ],
    "文言文阅读": [
        _item("翻译题", "文言实词", 2, 4, 3,
              "阅读《荀子·劝学》中的句子，翻译成现代汉语。\n假舟楫者，非能水也，而绝江河。",
              "借助船只的人，并不善于游泳，却能横渡江河。",
              "“假”是借助，“水”用作动词，指游泳，“绝”是横渡。三个词各1分，译出“而”的转折关系得1分。"),
        _item("翻译题", "宾语前置", 3, 4, 3,
              "把《论语·学而》中的句子翻译成现代汉语。\n不患人之不己知，患不知人也。",
              "不担心别人不了解自己，担心的是自己不了解别人。",
              "“患”是担心（1分）。“不己知”中代词宾语前置，按“不知己”翻译（2分）。后半句补出主语“自己”（1分）。"),
        _choice("文言虚词", 3,
                "《师说》中有“择师而教之”。下列句子中“而”与此处用法最接近的一项是",
                ["人不知而不愠", "温故而知新，可以为师矣", "青，取之于蓝，而青于蓝", "学而不思则罔"],
                "B", "“择师”在前，“教之”在后，两项动作顺承。温习旧知进而获得新的理解，关系最接近。其余三项的“而”都表示转折。"),
        _item("翻译题", "词类活用", 3, 4, 3,
              "把《烛之武退秦师》中的句子翻译成现代汉语。\n越国以鄙远，君知其难也。\n"
              "注  烛之武正劝说秦伯，秦、郑之间隔着晋国。",
              "越过晋国，把远方的郑国当作秦国的边邑，您知道这件事很难做到。",
              "利用注释补出晋国。“鄙”有“以……为边邑”之意，“远”指远方的郑国，“其”指上文这件事。四处各1分。"),
        _item("简答题", "人物评价", 4, 4, 4,
              "读《史记·廉颇蔺相如列传》节选，概括蔺相如避让廉颇的两个理由。\n"
              "相如曰：“夫以秦王之威，而相如廷叱之，辱其群臣，相如虽驽，独畏廉将军哉？"
              "顾吾念之，强秦之所以不敢加兵于赵者，徒以吾两人在也。今两虎共斗，其势不俱生。"
              "吾所以为此者，以先国家之急而后私仇也。”",
              "将相同心能威慑强秦，双方争斗会削弱赵国。他把国家的危急放在个人恩怨之前。",
              "反问“独畏廉将军哉”排除胆怯。再从“两人在”“不俱生”提炼利害判断（2分），从末句提炼取舍原则（2分）。"),
    ],
    "古诗词鉴赏": [
        _poem("以动衬静", 2, "鸟鸣涧  王维",
              "人闲桂花落，夜静春山空。\n月出惊山鸟，时鸣春涧中。",
              "山鸟的啼鸣为什么能突出春山的幽静？",
              "月光的变化竟能惊动山鸟，可见四周极静。鸟鸣时断时续，更衬出鸣声间歇时山涧的空寂。",
              "抓“惊”写月出与鸟的反应（2分），抓“时”说明鸣声间歇（2分），点明以声衬静的效果（2分）。"),
        _poem("虚实结合", 3, "夜雨寄北  李商隐",
              "君问归期未有期，巴山夜雨涨秋池。\n何当共剪西窗烛，却话巴山夜雨时。",
              "前后两处“巴山夜雨”在时间和情感上有何不同？",
              "前一处写眼前的秋夜雨景，流露归期未定的惆怅。后一处设想重逢时回忆今夜，寄托对团聚的期盼。",
              "先由“未有期”确定眼前处境（2分），再由“何当”“却话”辨明未来回望现在（2分）。写出惆怅与期待交织得2分。"),
        _poem("炼字", 2, "泊船瓜洲  王安石",
              "京口瓜洲一水间，钟山只隔数重山。\n春风又绿江南岸，明月何时照我还？",
              "“绿”字有怎样的表达效果？结合尾句作答。",
              "“绿”写春风吹绿江岸，将无形的风化为可见的色彩，写出草木复苏的动态。春又归来，勾起诗人对归期的追问。",
              "先把“绿”解释为“使……变绿”（2分），再写由风到色、由静到动的画面（2分），联系“又”“还”分析思乡之情（2分）。"),
        _poem("表现手法", 3, "秋思  张籍",
              "洛阳城里见秋风，欲作家书意万重。\n复恐匆匆说不尽，行人临发又开封。",
              "诗人用什么具体动作表现“意万重”？请分析其中的心理。",
              "送信人临行时，诗人又拆开封好的家书。他唯恐匆忙间遗漏了要说的话，反复斟酌的动作显出思念之深。",
              "先找“又开封”并交代临行时机（2分）。再用“复恐”“说不尽”说明顾虑（2分），归结到以细节写思亲之情（2分）。"),
        _poem("视角转换", 4, "邯郸冬至夜思家  白居易",
              "邯郸驿里逢冬至，抱膝灯前影伴身。\n想得家中夜深坐，还应说着远行人。",
              "诗题为“思家”，后两句却写家人谈论自己。这样写有何妙处？",
              "诗人从独坐驿站转到想象家人深夜围坐谈论远行的自己。从对方落笔，写彼此牵挂，使思家之情更加含蓄深切。",
              "抓“影伴身”还原独处场景（2分），据“想得”“还应”辨出想象（2分），说明借家人思念自己来传达思家的效果（2分）。"),
    ],
    "语言文字运用": [
        _choice("成语运用", 2,
                "修复师接过破损的古画，连呼吸也放轻了。他用细笔一点点补色，整个过程____，唯恐碰坏纸面。填入横线最恰当的一项是",
                ["小心翼翼", "大刀阔斧", "游手好闲", "不以为然"], "A",
                "抓“呼吸也放轻了”和“唯恐”，可见他十分谨慎。“大刀阔斧”形容做事果断而有气魄，后两项也与专注的状态不合。"),
        _item("简答题", "辨析并修改病句", 2, 3, 2,
              "下面的句子有一处语病，请指出病因并修改。\n通过连续三周的观测，使同学们掌握了记录云量的方法。",
              "缺少主语。可改为“通过连续三周的观测，同学们掌握了记录云量的方法。”",
              "“通过……”和“使……”同时出现，主语缺失（1分）。删去“使”，由“同学们”作主语（2分）。删去“通过”也可。"),
        _item("简答题", "压缩语段", 3, 4, 3,
              "请给下面的校园新闻拟一则不超过18字的标题，突出行动主体、做法与目的。\n"
              "入夏以来，校园节水社逐楼统计了各处水龙头的滴漏情况。昨日，社员们将漏点和报修方式标在平面图上，"
              "制成校园节水地图，方便师生报修。",
              "示例  节水社绘制校园节水地图方便报修",
              "找主体“节水社”、核心行动“绘制校园节水地图”和目的“方便报修”，各1分。去掉调查过程等次要信息，核对字数，得1分。"),
        _item("填空题", "语句补写", 3, 4, 3,
              "在两处横线上补写恰当的语句，每处不超过12字。\n"
              "同一条街，行人和司机眼中的尺度常常不同。行人走得慢，①____，连门牌上的花纹也看得分明。"
              "司机经过时速度快，视线又主要朝前，②____。因此，街边标识应兼顾两种观察方式。",
              "示例  ①有时间细看沿街景物  ②很难注意到这些细节",
              "①承接“慢”，又要引出看清花纹的例子（2分）。②与①形成对照，说明车速快时容易忽略细节（2分）。语意连贯且符合字数即可。"),
        _choice("表达得体", 3,
                "校报编辑写信邀请退休教师回校接受采访，以下表述最得体的一项是",
                ["请您务必按时前来，不得缺席。", "欢迎您前来拜访我们。", "承蒙您接受我的大驾光临。", "若您方便，恳请您回校与我们聊聊当年的校园生活。"],
                "D", "邀请长辈要留出选择余地并说清来意。第一项是命令，第二项的“拜访”用于自己访问别人更合适，第三项把敬辞“大驾”用于自己。"),
    ],
}


def _outline(tag, level, material, argument, outline, caution):
    return _item("写作题", tag, level, 10, 10,
                 f"材料  {material}\n写一份150至200字的议论文提纲，提出中心论点，列出两个分论点，并写出一处回应不同看法的思路。",
                 f"参考立意  {argument}\n提纲要点  {outline}\n回应  {caution}",
                 "先圈出材料里的矛盾，再把判断写成完整句。分别说明理由和实现条件，最后检验观点有没有例外。"
                 "自评共10分，切合材料且观点明确3分，两个分论点各2分，有针对性的回应2分，表达与字数1分。其他合理立意也可。")


_CHINESE["写作"] = [
    _outline("审题立意", 3,
             "导航总给出最快路线。一位快递员却给新同事画了一张慢路图，标着放学时该绕开的校门和雨天容易打滑的路口。",
             "衡量一条好路线，需要把时间、安全与对他人的影响一起考虑。",
             "①最快路线节约个人时间，却可能把拥堵成本留给别人。②一线经验能把具体时段和天气带来的风险补进路线选择。",
             "时间紧迫时效率也关系服务质量，可以先排除危险路段，再从安全方案中选最快的。"),
    _outline("辩证分析", 4,
             "校史馆征集老照片。有人主张只保留清晰的原片，有人提出，一张模糊的合影可能恰好拍到了那座早已拆除的教学楼。",
             "评价记录的价值，既要看图像质量，也要看它保存了什么难以替代的信息。",
             "①画面清晰便于辨认和核实。②稀缺的历史细节可能使一张模糊照片值得保存。",
             "存储和核实都有成本，可给罕见照片附上来源和待核事项，分级保存。"),
    _outline("论据选择", 3,
             "班级讨论中，有人总是第一个举手，也有人习惯把上一位同学的话复述准确，再提出自己的意见。",
             "高质量的讨论离不开主动倾听。",
             "①复述能让双方及时发现误解。②理解前一个观点之后再追问，可以把不同意见变成可检验的具体问题。",
             "快速回应能活跃讨论，若双方意思已清晰，简短确认即可，无需重复所有话语。"),
    _outline("概念辨析", 4,
             "一位修表师说，学徒拆坏一只旧表并不可怕。真正使他担心的是，学徒拆完十只表，还说不清每次从哪一步开始出错。",
             "把失败变成经验，需要追溯原因并设计下一次尝试。",
             "①重复次数只能说明投入，定位失误才能缩小问题范围。②调整操作后再验证，才能判断原因是否找对。",
             "探索时并非每次都能找到答案，记录已排除的可能性也能推动下一步。"),
    _outline("思辨表达", 4,
             "一条校园小径上长出了野花。园丁把步道中央的草剪平，却留下了路边的一小片花。有人赞成，也有人担心妨碍通行。",
             "公共空间的管理应先保障基本使用，再为自然生长保留余地。",
             "①步道首先要让不同使用者安全通行。②在通行范围之外保留花草，可以丰富校园生态和日常体验。",
             "花草会持续生长，应设定定期检查和修剪的条件。"),
]


def _grammar(tag, level, passage, answers, reasons):
    return _item("语法填空", tag, level, 4.5, 2,
                 "阅读短文。每空填入一个适当的单词或括号内单词的正确形式，每空1.5分。\n" + passage,
                 "   ".join(f"({i}) {a}" for i, a in enumerate(answers, 1)),
                 "\n".join(f"({i}) {r}" for i, r in enumerate(reasons, 1)))


def _cloze(tag, level, passage, choices, key, reasons):
    options, answers = [], []
    for i, (row, letter) in enumerate(zip(choices, key), 1):
        options.append(f"({i}) " + "    ".join(f"{l}. {word}" for l, word in zip("ABCD", row)))
        answers.append(f"({i}) {letter}. {row['ABCD'.index(letter)]}")
    return _item("完形填空", tag, level, 3, 1.5,
                 "选出能使短文语意连贯的最佳选项，每空1分。\n" + passage + "\n" + "\n".join(options),
                 "   ".join(answers),
                 "\n".join(f"({i}) {r}" for i, r in enumerate(reasons, 1)))


def _letter(tag, level, task, model, hints):
    return _item("写作题", tag, level, 15, 11,
                 f"假定你是李华。{task}用英语写一封80词左右的邮件，注意称呼、结尾和署名。",
                 "参考范文\n" + model + "\nBest wishes,\nLi Hua",
                 hints + "\n自评共15分，两个内容要点各3分，语言准确且得体5分，衔接自然、格式及篇幅合适4分。")


_ENGLISH = {
    "阅读理解": [
        _choice("推理判断", 3,
                "At the start of a piano lesson, Eva put a glass of water on the piano. She never drank from it. "
                "Instead, whenever her young student finished a difficult passage, she would point to the surface. "
                "By the end of the lesson, the water hardly moved, though the music was just as loud. "
                "The boy smiled and lifted his hands gently from the keys.\n"
                "Why did Eva put the glass on the piano?",
                ["To remind the boy to take breaks.", "To help him notice unnecessary movement.",
                 "To make the last passage quieter.", "To test the temperature of the room."],
                "B", "先排除喝水用途。音乐音量没变，水面却更平静，最后又强调轻抬双手，可推断她在借水面变化提示学生留意动作。", 2.5),
        _choice("细节理解", 2,
                "Workshop notice\nThe map room opens at nine. Book restoration begins at ten and requires a ticket. "
                "The guided walk leaves the front desk at eleven. In wet weather the walk is replaced by a talk in the map room at the same time. "
                "Only the restoration workshop requires advance booking.\n"
                "What can an unregistered visitor do at eleven on a rainy day?",
                ["Attend the map room talk.", "Join the guided walk outdoors.",
                 "Restore a book without a ticket.", "Collect a free lunch at the desk."],
                "A", "先定位 eleven，再看 In wet weather 后面的替代安排。讲座与步行活动同一时间，只有书籍修复需要预约。", 2.5),
        _choice("词义猜测", 3,
                "Each report used to travel from the coach to the captain, then to a class monitor and finally to the players. "
                "Last month the team streamlined the process. Now the coach posts a single update on a shared board, and everyone can read it at once.\n"
                "What does “streamlined” most nearly mean?",
                ["Recorded in detail.", "Kept secret.", "Made simpler.", "Put off."],
                "C", "比较过去的多层传话和现在的一次发布。环节减少，信息到达更快，因此语境义是简化流程。", 2.5),
        _choice("主旨大意", 3,
                "At first, the class drew a tree every Friday from the same window. For weeks the pictures looked nearly identical. "
                "Then someone laid all the drawings on the floor in order. A thin band of shade had moved across the playground, "
                "and the gaps between branches had gradually filled with green. The class had been recording changes too slow to see in a single lesson.\n"
                "Which title best fits the passage?",
                ["How to Pick a Classroom Window", "Why Trees Need More Shade",
                 "A Competition for Young Artists", "Small Changes Seen over Time"],
                "D", "首句交代连续记录，中间的 then 引出对照发现，末句明确单节课难以察觉的变化。标题应覆盖观察的过程和发现。", 2.5),
        _choice("作者态度", 4,
                "The new library robot returns books to the correct shelf faster than any of us. I am glad to let it handle that job. "
                "Yet when a child asks for a story like the one her grandfather told her, I still want a librarian nearby to listen, ask questions and suggest a book.\n"
                "What is the writer's view of the robot?",
                ["It should take over every task.", "It is useful but has limits.",
                 "It is too slow to be practical.", "Its effects are entirely unknown."],
                "B", "glad 表明作者认可机器的效率。Yet 转入需要理解具体需求的场景，作者仍看重馆员的作用。合并两处态度，选B。", 2.5),
    ],
    "语法填空": [
        _grammar("非谓语动词", 2,
                 "Last Saturday, I (1) ____ (visit) a clock museum. A guide showed me how (2) ____ (repair) a broken clock. "
                 "I spent the afternoon (3) ____ (watch) her work.",
                 ["visited", "to repair", "watching"],
                 ["Last Saturday 指过去，谓语用一般过去时。", "how 后接动词不定式，表示怎样修理。", "spend time doing sth. 表示花时间做某事。"]),
        _grammar("被动语态", 3,
                 "The bridge (1) ____ (build) in 1980. It is still one of the (2) ____ (busy) crossings in town. "
                 "A photo of it hangs (3) ____ the wall of our classroom.",
                 ["was built", "busiest", "on"],
                 ["桥是被建造的，且有明确的过去时间，主语为单数，用 was built。", "one of the 后接形容词最高级修饰复数名词，busy 变为 busiest。", "照片挂在墙面上，搭配为 on the wall。"]),
        _grammar("定语从句", 3,
                 "Our guide, (1) ____ grew up here, knows every path. She spoke (2) ____ (slow) so that we could follow her story. "
                 "At noon she offered each of us (3) ____ apple.",
                 ["who", "slowly", "an"],
                 ["逗号之间为非限制性定语从句，先行词指人，关系词作主语，用 who。", "副词修饰动词 spoke。", "apple 是单数可数名词，以元音音素开头，泛指一个，用 an。"]),
        _grammar("主谓一致", 3,
                 "Every September, each of our (1) ____ (class) (2) ____ (choose) a local artist to invite to school. "
                 "Both teachers and students look forward to (3) ____ (meet) the artists.",
                 ["classes", "chooses", "meeting"],
                 ["each of 后接可数名词复数，class 加 es。", "主语中心词 each 是单数，且活动每年举行，用一般现在时单数第三人称。", "look forward to 中的 to 是介词，后接动名词。"]),
        _grammar("时态", 4,
                 "Since last spring, our club leader (1) ____ (collect) exactly 350 books. "
                 "Yesterday we gave fifty of (2) ____ (they) to a village school. "
                 "We hope to reach twice (3) ____ many readers next year as we did this year.",
                 ["has collected", "them", "as"],
                 ["Since last spring 指从去年春天到现在，强调累计结果。leader 是单数，用 has collected。", "介词 of 后用代词宾格。", "倍数表达为 twice as many ... as ...。"]),
    ],
    "完形填空": [
        _cloze("上下文照应", 2,
               "The first time I read to my little brother, I tried to finish each page as fast as possible. "
               "He kept asking me to (1) ____. I finally put the book down and asked why. "
               "“You turn the pages before I can see the (2) ____,” he said, pointing at a tiny bird in the corner. "
               "Now I (3) ____ after each page until he nods.",
               [("shout", "slow down", "go outside", "stand up"), ("prices", "titles", "pictures", "numbers"),
                ("pause", "leave", "sing", "complain")],
               "BCA", ["前句读得太快，弟弟希望放慢速度。", "他指着画面角落的小鸟，指的是插图。", "until he nods 表明现在会停下来等他。"]),
        _cloze("情感变化", 3,
               "On the morning of the race, my ankle still hurt. I felt (1) ____ as I returned my number to the coach. "
               "She handed me a camera and asked me to photograph the team. At the finish line I caught the exact moment our last runner "
               "crossed it. When the photo appeared on the school wall, I felt (2) ____. "
               "Even from the sidelines, I had found a way to (3) ____.",
               [("relieved", "delighted", "disappointed", "curious"), ("proud", "guilty", "frightened", "homesick"),
                ("compete", "escape", "hide", "contribute")],
               "CAD", ["脚伤使主人公被迫放弃比赛，失落符合后文转折。", "作品被展示，主人公为此自豪。", "虽未参赛，他仍用拍照为团队作出贡献。"]),
        _cloze("因果关系", 3,
               "The donation box at our gate stayed empty for a week. Its label simply said “Help our school.” "
               "A neighbor asked what we actually (1) ____. That evening we changed the sign to “Please bring clean, used backpacks.” "
               "By Friday the box was (2) ____. A (3) ____ request had made it easier to help.",
               [("needed", "promised", "lost", "sold"), ("missing", "locked", "broken", "full"),
                ("secret", "specific", "polite", "repeated")],
               "ADB", ["新标牌回答了学校需要什么。", "由最后一句可知修改奏效，与首句 empty 对照，选 full。", "标牌从宽泛的求助变成了具体物品要求，关键变化是具体程度。"]),
        _cloze("逻辑推断", 4,
               "Our teacher gave us ten minutes to build a paper bridge. I rushed to fold my sheet while Mia spent the first minute watching "
               "the paper bend. I thought she was (1) ____ time. Yet her bridge held twelve coins and mine held only two. "
               "When she explained how the folds (2) ____ the weight, I understood. "
               "Her quiet minute had been part of the (3) ____.",
               [("saving", "wasting", "measuring", "recording"), ("counted", "forgot", "supported", "removed"),
                ("design", "prize", "accident", "delay")],
               "BCA", ["I rushed 与 Mia 的观察对比，Yet 提示先前误判。", "桥能承受硬币的重量，选 supported。", "观察帮助她决定如何折纸，属于设计过程。"]),
        _cloze("词汇复现", 3,
               "Our town's old bakery was closing. I wanted to keep something more than a photo of its owner. "
               "With her permission, I (1) ____ the sound of her mixing dough. Later, I played the recording for my father. "
               "He closed his eyes and (2) ____ the kitchen where he had spent his childhood. "
               "A few seconds of (3) ____ had taken him back forty years.",
               [("imagined", "copied", "ignored", "recorded"), ("remembered", "cleaned", "rented", "painted"),
                ("silence", "sound", "light", "exercise")],
               "DAB", ["后文 recording 指向录音这一动作。", "闭眼听录音，想起童年厨房。", "回到过去的触发因素是前文反复提到的声音。"]),
    ],
    "应用文写作": [
        _letter("邀请信", 3, "请给交换生Sam写信，邀请他参加周六上午的校园观鸟活动。说明集合安排，并介绍他可以参与的任务。",
                "Dear Sam,\nWould you like to join our bird walk this Saturday? We will meet at the school gate at eight in the morning and walk to the pond together. "
                "As you enjoy taking photos, could you help us photograph the birds we find? We will use your pictures to make a guide for new students. "
                "You can borrow a camera from the club if you need one. I hope you can make it!\n",
                "开头点明邀请。写清周六上午的时间和集合点，再把任务与收信人的兴趣联系起来，用 could you 礼貌询问。"),
        _letter("建议信", 3, "你的英国朋友Ella听英语新闻时常跟不上。给她两条具体建议，并解释每条建议的理由。",
                "Dear Ella,\nI know how frustrating it can be to miss half a news story. Try reading the headline first. "
                "It gives you a topic to focus on and helps you predict what you might hear. Then listen to a short section twice before checking the transcript. "
                "On the first try, catch the main idea. On the second, listen for names and numbers. This way, you can practise one skill at a time without feeling rushed.\n",
                "先回应对方的烦恼，再把每条建议和对应理由写在一起。阅读标题帮助预测，分两次听能减轻同时处理多项信息的压力。"),
        _letter("道歉信", 3, "你原定周五与外教Mr Brown讨论社团海报，却因比赛改期无法赴约。说明情况并致歉，提出补救安排。",
                "Dear Mr Brown,\nI am sorry that I cannot meet you this Friday to discuss our club poster. "
                "The school debate has been moved to Friday afternoon, and I have to speak for our team. I know you have set aside time for me, and I apologize for the inconvenience. "
                "Could we meet on Monday after class instead? I can also email you the draft tonight so that you can leave comments whenever you have time.\n",
                "交代原约定和冲突原因，明确道歉。提出具体备选时间，征求对方意见，并说明如何先推进海报工作。"),
        _letter("咨询信", 3, "你想参加国际青少年摄影展。请给负责人Ms Green写信，询问作品主题限制和提交方式。",
                "Dear Ms Green,\nI am a high school student interested in your international youth photography exhibition. "
                "I would like to submit a photo of my grandfather repairing a bicycle in our yard. Could you tell me whether the exhibition has a specific theme or accepts pictures of everyday life? "
                "I would also like to know how to send my entry. Should I upload it to a website or attach it to an email? Thank you for your time.\n",
                "介绍身份和来意。问题一围绕主题，问题二围绕提交渠道。注意 whether 和 how 引导的间接问句使用陈述语序。"),
        _letter("感谢信", 3, "交换生Anna帮你准备英文演讲。写信感谢她，说明一处具体帮助以及它给你带来的变化。",
                "Dear Anna,\nThank you for helping me prepare for my English speech. When you first listened to me, you noticed that I ran out of breath near the end of each paragraph. "
                "You showed me how to mark short pauses in my script and encouraged me to practise with a timer. Yesterday I spoke clearly and even had time to look at the audience. "
                "I felt much more confident on stage, and I owe that change to you.\n",
                "开头说明致谢目的。把帮助写成可以观察的动作，再用演讲时的变化说明效果，结尾呼应感谢。"),
    ],
    "词汇运用": [
        _choice("熟词生义", 2, "The school will cover the cost of our train tickets. What does “cover” mean here?",
                ["Hide.", "Report on.", "Pay for.", "Travel across."], "C",
                "宾语为 the cost，cover the cost 表示承担费用。其余几项分别用于遮盖、新闻报道和走过一段距离等语境。"),
        _choice("动词短语", 2,
                "The outdoor concert was ____ until Sunday because of heavy rain.",
                ["put off", "put out", "put away", "put on"], "A",
                "until Sunday 和天气原因表明活动延期。put off 表示推迟，put out 可表示扑灭，put away 表示收好，put on 可表示上演。"),
        _choice("近义词辨析", 3, "The teacher gave us a minute to ____ the two diagrams and list their differences.",
                ["compose", "compare", "complete", "compete"], "B",
                "list their differences 要求找出差异，因此先比较两张图。compose 表示创作，complete 表示完成，compete 表示竞争。"),
        _choice("固定搭配", 3, "Our team had to take the changing weather ____ account when planning the hike.",
                ["after", "under", "through", "into"], "D",
                "句意是计划徒步时要考虑天气变化。take ... into account 表示把某事考虑在内，中间可放名词短语。"),
        _choice("语境选词", 3, "The two reports gave opposite dates, so we checked the original diary to find out which one was ____.",
                ["accurate", "generous", "patient", "expensive"], "A",
                "两份报告日期矛盾，查原始日记是为了核对哪一份准确。accurate 可用于描述信息或数据的准确性。"),
    ],
}

_BANK = {"语文": _CHINESE, "英语": _ENGLISH}
TOPICS = {subject: list(bank) for subject, bank in _BANK.items()}
LIMITS = {(subject, topic): len(rows)
          for subject, bank in _BANK.items() for topic, rows in bank.items()}


def generate(subject, topic, count, seed):
    """每次从指定专题内不放回抽取。多空题按一篇计数，保留完整上下文。"""
    rows = _BANK.get(subject, {}).get(topic)
    if not rows:
        raise ValueError("请选择该学科已有的离线专题")
    if type(count) is not int or not 1 <= count <= len(rows):
        raise ValueError(f"{subject}「{topic}」每次可抽取 1 至 {len(rows)} 道不同的练习")
    result = deepcopy(random.Random(seed).sample(rows, count))
    for item in result:
        item["tags"].insert(0, topic)
    return result
