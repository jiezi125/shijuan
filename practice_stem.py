"""拾卷数理化生专题题库。题干、答案、推导来自同一组约束参数，完全离线。"""
from fractions import Fraction
from math import comb
from random import Random

from school import scores


def _q(tag, kind, level, stem, answer, steps):
    return dict(tags=[tag], kind=kind, difficulty=level,
                text=stem, answer=str(answer), solution="\n".join(steps))


def _choose(r, tag, stem, options, steps, level=2):
    # 用打乱之前的首项作为答案。去重时只看题干，不把选项顺序当作变式。
    if len(set(map(str, options))) != 4:
        raise ValueError("选项重复")
    correct = options[0]
    r.shuffle(options)
    choices = [f"{label}. {item}" for label, item in zip("ABCD", options)]
    return _q(tag, "单选题", level, stem+"（　　）\n"+"\n".join(choices),
              choices[options.index(correct)], steps)


def _decimal(n, d=1):
    """仅用于分母只含 2 和 5 且结果很短的十进制量。"""
    return f"{n/d:.8f}".rstrip("0").rstrip(".")


def _function(r, mode):
    h, k = r.randint(2, 11), r.randint(1, 10)
    if not mode:
        return _choose(r, "定义域", f"函数 f(x)=√(x+{k})/(x−{h}) 的定义域为",
                       [f"[−{k}, {h})∪({h}, +∞)", f"[−{k}, +∞)", f"({h}, +∞)", f"(−{k}, {h})∪({h}, +∞)"],
                       [f"根号下 x+{k}≥0，故 x≥−{k}。", f"分母不能为零，需剔除 x={h}，但要保留左端点。"])
    a, b = r.sample(range(1, 7), 2)
    far = max(a, b)
    end = h-a if a > b else h+b
    high = k+far**2
    return _q("二次函数最值", "解答题", 3,
              f"已知 f(x)=x²−{2*h}x+{h*h+k}，x∈[{h-a}, {h+b}]。求 f(x) 的值域，并写出取得最大值时的 x。",
              f"[{k}, {high}]，x={end}。",
              [f"配方得 f(x)=(x−{h})²+{k}。对称轴在给定区间内，故最小值为 {k}。",
               f"左右端点到对称轴的距离分别是 {a} 和 {b}，离轴更远的 x={end} 处函数值最大。",
               f"最大值为 {far}²+{k}={high}。函数在区间上连续，值域为 [{k}, {high}]。"])


def _series(r, mode):
    a, d, n = r.randint(1, 9), r.randint(2, 5), r.randint(5, 9)
    if not mode:
        return _q("等差数列", "填空题", 2,
                  f"等差数列的第 2 项为 {a+d}，第 5 项为 {a+4*d}，则前 {n} 项和为________。",
                  n*(2*a+(n-1)*d)//2,
                  [f"由第 5 项与第 2 项的差为 3d，得 d=({a+4*d}−{a+d})/3={d}，首项为 {a}。",
                   f"第 {n} 项为 {a}+{n-1}×{d}={a+(n-1)*d}。",
                   f"前 {n} 项和为 {n}×({a}+{a+(n-1)*d})/2={n*(2*a+(n-1)*d)//2}。"])
    d = r.choice([2, 3])
    return _q("等比数列", "解答题", 3,
              f"等比数列各项均为正，首项为 {a}，第三项为 {a*d*d}。求公比及第 {n} 项，并计算前 {n} 项和。",
              f"公比为 {d}，第 {n} 项为 {a*d**(n-1)}，前 {n} 项和为 {a*(d**n-1)//(d-1)}。",
              [f"由第三项与首项之比得 q²={d*d}，各项为正，故 q={d}。",
               f"第 {n} 项是首项乘公比的 {n-1} 次方，即 {a}×{d**(n-1)}={a*d**(n-1)}。",
               f"将前 {n} 项和乘 q 再减去原和，得到首项的 (q^{n}−1) 倍。",
               f"因此前 {n} 项和为 {a}×({d**n}−1)/({d}−1)={a*(d**n-1)//(d-1)}。"])


def _trig(r, mode):
    if not mode:
        a, w = r.randint(2, 7), r.randint(2, 8)
        phase = r.choice([3, 4, 6])
        return _choose(r, "三角函数周期", f"函数 y={a}sin({w}x+π/{phase}) 的最小正周期为",
                       [f"2π/{w}", f"π/{w}", f"{2*w}π", "2π"],
                       ["振幅和初相不影响周期。正弦函数的自变量每增加 2π，图象重复一次。",
                        f"设最小正周期为 T，则 {w}T=2π，得 T=2π/{w}。"])
    a, b, c = r.choice([(3,4,5), (5,12,13), (8,15,17), (7,24,25), (20,21,29)])
    if r.randrange(2):
        a, b = b, a
    second = r.randrange(2)
    signed = -b if second else b
    return _q("二倍角公式", "填空题", 3,
              f"已知 α 为第{'二' if second else '一'}象限角，sin α={a}/{c}，则 sin 2α=________。",
              Fraction(2*a*signed, c*c),
              [f"同角关系给出 cos²α=1−({a}/{c})²={b*b}/{c*c}。",
               f"结合象限，cos α={signed}/{c}。代入 sin 2α=2sin α cos α，得 {Fraction(2*a*signed,c*c)}。"])


def _probability(r, mode):
    a, b = r.randint(2, 9), r.randint(2, 10)
    if not mode:
        total = comb(a+b,2)
        return _q("古典概型", "解答题", 3,
                  f"袋中有 {a} 个红球和 {b} 个白球，除颜色外完全相同。随机不放回地取出两球，求两球同色和至少有一个红球的概率。",
                  f"同色 {Fraction(comb(a,2)+comb(b,2), total)}，至少一个红球 {Fraction(total-comb(b,2),total)}。",
                  [f"给球编号，任意两球的组合等可能，共 {a+b}×{a+b-1}/2={total} 种。",
                   f"同色可分为两红或两白，分别有 {comb(a,2)} 和 {comb(b,2)} 种，概率为 {Fraction(comb(a,2)+comb(b,2), total)}。",
                   f"至少有一个红球的对立事件是两白，概率取 1−{comb(b,2)}/{total}={Fraction(total-comb(b,2),total)}。"])
    m = a+2*b
    return _choose(r, "方差", f"一组数据为 {m-b}、{m}、{m+b}。把每个数都加上 {a} 后，新数据的方差为",
                   [Fraction(2*b*b,3), b*b, 2*b*b, Fraction(2*b*b,9)],
                   [f"新平均数为 {m+a}，三个数与新平均数的差仍为 −{b}、0、{b}。",
                    f"方差是离均差平方的平均数，故为 ({b}²+0+{b}²)/3={Fraction(2*b*b,3)}。"])


def _derivative(r, mode):
    a, b = r.randint(2, 7), r.randint(1, 9)
    if not mode:
        x = r.randint(1, 6)
        slope, point = 2*x+a, x*x+a*x+b
        return _q("切线方程", "填空题", 2,
                  f"曲线 y=x²+{a}x+{b} 在横坐标为 {x} 处的切线方程为________。",
                  f"y−{point}={slope}(x−{x})",
                  [f"求导得 y′=2x+{a}，切线斜率为 {slope}。",
                   f"把 x={x} 代入原式得切点 ({x}, {point})。写成点斜式即 y−{point}={slope}(x−{x})。"])
    return _q("单调性与极值", "解答题", 3,
              f"设 f(x)=x³−{3*a*a}x+{b}。求 f(x) 的单调区间和极值。",
              f"递增区间 (−∞, −{a}) 和 ({a}, +∞)，递减区间 (−{a}, {a})。极大值 {b+2*a**3}，极小值 {b-2*a**3}。",
              [f"f′(x)=3(x−{a})(x+{a})，令 f′(x)=0 得 x=±{a}。",
               f"当 x<−{a} 或 x>{a} 时导数为正，函数递增。在两根之间导数为负，函数递减。",
               f"x=−{a} 处由增转减，极大值为 f(−{a})={b+2*a**3}。x={a} 处由减转增，极小值为 f({a})={b-2*a**3}。"])


def _kinematics(r, mode):
    v, a, t = r.randint(2, 12), r.randint(2, 6), r.randint(2, 6)
    if not mode:
        return _choose(r, "匀变速直线运动",
                       f"一物体以 {v} m/s 的初速度做匀加速直线运动，加速度为 {a} m/s²。前 {t} s 的平均速度为",
                       [f"{_decimal(2*v+a*t,2)} m/s", f"{v+a*t} m/s", f"{v} m/s", f"{_decimal(v,2)} m/s"],
                       [f"末速度 v=v₀+at={v+a*t} m/s。",
                        f"匀变速直线运动的平均速度为初、末速度的算术平均值，即 {_decimal(2*v+a*t,2)} m/s。"])
    v = a*t
    return _q("刹车问题", "计算题", 3,
              f"汽车以 {v} m/s 行驶，刹车后沿直线匀减速，加速度大小为 {a} m/s²，停下后不再运动。求从开始刹车起 {t+2} s 内的位移大小及平均速率。",
              f"{_decimal(v*t,2)} m，{Fraction(v*t,2*(t+2))} m/s。",
              [f"取初速度方向为正，令 v₀−at=0（a 表示加速度大小），得停车时间 {t} s。",
               f"最后 2 s 车静止，所以位移大小等于刹车距离 {v}×{t}/2={_decimal(v*t,2)} m。",
               f"平均速率等于总路程除以完整的 {t+2} s，得 {Fraction(v*t,2*(t+2))} m/s。"])


def _newton(r, mode):
    m, a, f = r.randint(2, 8), r.randint(1, 4), r.randint(1, 5)
    if not mode:
        return _q("受力分析", "填空题", 2,
                  f"质量为 {m} kg 的物块在水平地面上向右滑动，水平方向只受到向右的拉力 {m*a+f} N 和大小为 {f} N 的滑动摩擦力。加速度大小为________ m/s²。",
                  a, ["物块向右滑动，滑动摩擦力向左。竖直方向支持力与重力平衡。",
                      f"合力向右，大小为 {m*a+f}−{f}={m*a} N。由 F合=ma，得 a={a} m/s²。"])
    return _q("整体法与隔离法", "计算题", 3,
              f"光滑水平桌面上，质量分别为 {m} kg、{f} kg 的甲、乙两物块用不可伸长的水平轻绳连着，绳已绷紧。对甲施加沿绳远离乙的水平恒力 {(m+f)*a} N。求两物块的共同加速度大小和绳的拉力大小。",
              f"{a} m/s²，{f*a} N。",
              [f"绳不可伸长，两物块加速度相同。对整体，绳的拉力是内力，水平合外力为 {(m+f)*a} N。",
               f"a=F/(m甲+m乙)={(m+f)*a}/({m}+{f})={a} m/s²。",
               f"单独看乙，唯一的水平力是绳的拉力，故 T=m乙a={f*a} N。"])


def _energy(r, mode):
    m, v, n = r.randint(2, 8), r.randint(2, 8), r.randint(2, 6)
    if not mode:
        return _q("动能定理", "填空题", 2,
                  f"质量为 {m} kg 的物块沿直线运动，速率从 {v} m/s 增至 {v+n} m/s。这段时间合外力做功为________ J。",
                  _decimal(m*((v+n)**2-v*v),2),
                  ["合外力做功等于物体动能的变化量。",
                   f"W=ΔEₖ={m}×({v+n}²−{v}²)/2={_decimal(m*((v+n)**2-v*v),2)} J。"])
    return _q("能量守恒", "计算题", 3,
              f"质量为 {m} kg 的小物块从距水平面 {n} m 高处由静止沿光滑轨道下滑，经平滑连接处滑上粗糙水平面，动摩擦因数为 0.{v}。取 g=10 m/s²，忽略空气阻力。求到达水平面时的动能和在水平面上滑行的最大距离。",
              f"{m*10*n} J，{Fraction(10*n,v)} m。",
              [f"下滑过程支持力不做功，减少的重力势能全转化为动能，即 mgh={m*10*n} J。",
               f"在水平面上滑动摩擦力为 μmg={v*m} N，方向与运动相反。",
               f"由动能定理，−{v*m}s=0−{m*10*n}，得 s={Fraction(10*n,v)} m。"])


def _circuit(r, mode):
    a, b = r.sample(range(2, 11), 2)
    i = r.randint(1, 4)
    if not mode:
        return _choose(r, "串联电路",
                       f"{a} Ω 与 {b} Ω 的两个定值电阻串联接在电压为 {(a+b)*i} V 的电源两端，电源内阻忽略不计。{a} Ω 电阻两端的电压为",
                       [f"{a*i} V", f"{b*i} V", f"{(a+b)*i} V", f"{i} V"],
                       [f"串联电路电流相等，I=U/(R₁+R₂)={i} A。", f"由欧姆定律得 U₁=IR₁={i}×{a}={a*i} V。"])
    # U=E−Ir。取较小电流以拟合课堂伏安法数据。
    e = r.randint(20, 38)
    resistance = r.randint(1, 3)
    low, high = sorted(r.sample(range(1, 6), 2))
    u, v = e-low*resistance, e-high*resistance
    return _q("测电源电动势和内阻", "实验题", 3,
              f"测定某电源的电动势和内阻时，得到两组干路电流和路端电压读数，分别为 ({_decimal(low,10)} A, {_decimal(u,10)} V) 和 ({_decimal(high,10)} A, {_decimal(v,10)} V)。忽略电表影响，电源内阻恒定。求电动势和内阻，并解释电流增加时路端电压如何变化。",
              f"E={_decimal(e,10)} V，r={resistance} Ω，路端电压降低。",
              ["由闭合电路欧姆定律，U=E−Ir。将两次读数对应的方程相减，消去 E。",
               f"r=(U₁−U₂)/(I₂−I₁)={_decimal(u-v,10)}/{_decimal(high-low,10)}={resistance} Ω。",
               f"代回得 E=U₁+I₁r={_decimal(e,10)} V。电流越大，内电压 Ir 越大，路端电压越小。"])


def _electric_field(r, mode):
    e, d, q = r.randint(2, 9), r.randint(2, 8), r.randint(2, 7)
    if not mode:
        return _q("电场强度", "填空题", 2,
                  f"匀强电场水平向右，场强为 {100*e} N/C。电荷量为 −{q} μC 的点电荷所受电场力大小为________ mN，方向向________。",
                  f"{_decimal(e*q,10)}，左。",
                  [f"电场力大小 F=|q|E={q}×10⁻⁶×{100*e} N={_decimal(e*q,10)} mN。",
                   "负电荷所受电场力与电场方向相反，故向左。"])
    return _q("电势差与电场力做功", "计算题", 3,
              f"在场强大小为 {100*e} V/m 的匀强电场中，从 A 沿电场方向移动 {d} cm 到 B。求 UAB=φA−φB，以及将 −{q} μC 的点电荷从 A 移到 B 时电场力做的功。",
              f"{e*d} V，−{e*d*q} μJ。",
              [f"沿电场方向电势降低。两点距离为 {_decimal(d,100)} m，故 UAB=Ed={e*d} V。",
               f"由 W=qUAB 得 W=−{q}×{e*d} μJ=−{e*d*q} μJ。负电荷逆着电场力方向移动，负号符合预期。"])


def _amount(r, mode):
    n = r.randint(1, 15)
    if not mode:
        formula, mass, count = r.choice([("CO₂", 44, 2), ("H₂O", 18, 1), ("O₂", 32, 2), ("SO₃", 80, 3)])
        return _q("摩尔质量", "填空题", 1,
                  f"{_decimal(mass*n,10)} g 纯净的 {formula} 中含氧原子的物质的量是________ mol。已知 {formula} 的摩尔质量为 {mass} g/mol。",
                  _decimal(n*count,10),
                  [f"由 n=m/M 得 {formula} 的物质的量为 {_decimal(n,10)} mol。",
                   f"一个 {formula} 分子含 {count} 个氧原子，因此氧原子的物质的量为 {_decimal(n*count,10)} mol。"])
    formula, mass = r.choice([("N₂",28), ("O₂",32), ("CO₂",44), ("H₂",2)])
    return _choose(r, "气体摩尔体积",
                   f"标准状况下 {_decimal(n*224,100)} L {formula} 的质量约为多少？取气体摩尔体积 22.4 L/mol，{formula} 的摩尔质量为 {mass} g/mol。",
                   [f"{_decimal(n*mass*k,100)} g" for k in (10, 1, 100, 20)],
                   [f"由 n=V/Vₘ={_decimal(n*224,100)}/22.4={_decimal(n,10)} mol。",
                    f"由 m=nM 得质量约为 {_decimal(n,10)}×{mass} g={_decimal(n*mass,10)} g。"])


def _redox(r, mode):
    n = r.randint(1, 18)
    if not mode:
        return _q("电子转移", "填空题", 2,
                  f"按反应 Zn + Cu²⁺ = Zn²⁺ + Cu，若生成 {_decimal(64*n,100)} g Cu，则反应中转移电子的物质的量为________ mol。取 M(Cu)=64 g/mol。",
                  _decimal(2*n,100),
                  [f"生成铜 {_decimal(64*n,100)}/64={_decimal(n,100)} mol。",
                   "铜元素由 +2 价降至 0 价，每得到 1 mol Cu 消耗 2 mol 电子。",
                   f"转移电子的物质的量为 {_decimal(2*n,100)} mol，不能将得、失电子量相加。"])
    return _q("氧化剂与还原剂", "解答题", 3,
              f"反应 Fe + Fe³⁺ → Fe²⁺ 未配平。写出配平后的离子方程式并指出氧化剂。若有 {_decimal(n,100)} mol 铁单质按此反应完全转化，求消耗的氧化剂及生成的 Fe²⁺ 的物质的量。",
              f"Fe + 2Fe³⁺ = 3Fe²⁺。氧化剂为 Fe³⁺，消耗 {_decimal(2*n,100)} mol，生成 Fe²⁺ {_decimal(3*n,100)} mol。",
              ["铁单质由 0 价升到 +2 价，每个铁原子失去 2 个电子。Fe³⁺ 得 1 个电子被还原，是氧化剂。",
               "得失电子数相等，故两种反应物的化学计量数之比为 1∶2。由铁原子守恒，产物的化学计量数为 3。",
               f"因此消耗的 Fe³⁺ 和生成的 Fe²⁺ 分别为铁单质的物质的量的 2 倍和 3 倍，即 {_decimal(2*n,100)} mol 和 {_decimal(3*n,100)} mol。"])


def _solution(r, mode):
    n, v = r.randint(1, 8), r.choice([10,20,25,50])
    if not mode:
        volume = r.choice([100,250,500])
        return _q("溶液稀释", "填空题", 2,
                  f"量取 {v} mL {_decimal(n,10)} mol/L 的 NaCl 溶液，用水稀释至 {volume} mL，所得溶液中 Cl⁻ 的物质的量浓度为________ mol/L。",
                  _decimal(n*v,10*volume),
                  [f"稀释前后 NaCl 的物质的量不变，由 c₁V₁=c₂V₂ 得 c₂={_decimal(n,10)}×{v}/{volume}={_decimal(n*v,10*volume)} mol/L。",
                   "NaCl 完全电离，每 1 mol NaCl 产生 1 mol Cl⁻，故 Cl⁻ 浓度等于稀释后 NaCl 的浓度。"])
    w = n*2
    final = r.choice([2, 4, 5])
    return _q("溶质质量分数", "计算题", 2,
              f"向 {v} g 质量分数为 {w}% 的葡萄糖水溶液中加入 {(final-1)*v} g 水。无损耗，求溶质的质量和稀释后溶质的质量分数。",
              f"{_decimal(v*w,100)} g，{_decimal(w,final)}%。",
              [f"加水前后葡萄糖质量不变，为 {v}×{w}%={_decimal(v*w,100)} g。",
               f"稀释后溶液质量为 {v} g+{(final-1)*v} g={final*v} g。",
               f"用溶质质量除以溶液总质量再换算为百分数，得 {_decimal(w,final)}%。"])


def _equilibrium(r, mode):
    a, b = r.randint(1, 6), r.randint(1, 6)
    if not mode:
        c = r.randint(1, 6)
        k = Fraction(c*c, a*b)
        return _q("平衡常数", "填空题", 2,
                  f"在某温度下，反应 H₂(g) + I₂(g) ⇌ 2HI(g) 达到平衡。H₂、I₂、HI 的平衡浓度依次为 {_decimal(a,10)}、{_decimal(b,10)}、{_decimal(c,10)} mol/L，则 Kc=________。",
                  k, ["把生成物的平衡浓度幂之积除以反应物的平衡浓度幂之积，幂次等于对应化学计量数。",
                      f"Kc=c²(HI)/[c(H₂)c(I₂)]={_decimal(c,10)}²/({_decimal(a,10)}×{_decimal(b,10)})={k}。"])
    return _q("转化率与平衡移动", "解答题", 3,
              f"在 1 L 恒温密闭容器中只充入 {_decimal(a+b,10)} mol H₂、{_decimal(2*a+b,10)} mol I₂，发生 H₂(g) + I₂(g) ⇌ 2HI(g)。平衡时 HI 为 {_decimal(2*a,10)} mol。求 H₂ 的转化率。保持温度不变，把容器体积减半，平衡是否移动？按理想气体处理，各物质始终为气态。",
              f"H₂ 转化率为 {Fraction(a,a+b)}，平衡不移动。",
              [f"由计量关系，生成 {_decimal(2*a,10)} mol HI 消耗 H₂ {_decimal(a,10)} mol。",
               f"H₂ 转化率为消耗量与起始量之比，即 {_decimal(a,10)}/{_decimal(a+b,10)}={Fraction(a,a+b)}。",
               "体积减半的瞬间各物质浓度都变为原来的 2 倍，浓度商 Qc 的分子、分母均变为原来的 4 倍。温度不变，Kc 不变，故 Qc 仍等于 Kc。"])


def _chem_lab(r, mode):
    if not mode:
        n, v = r.randint(1, 8), r.choice([100,250,500])
        mass = _decimal(40*n*v,10000)
        return _q("配制一定浓度溶液", "实验题", 3,
                  f"实验室需用无水 NaOH 固体配制 {v} mL {_decimal(n,10)} mol/L 的溶液。按纯品计算应称取多少克？若转移后未洗涤仍有溶液残留的烧杯就定容，所得浓度如何变化？M(NaOH)=40 g/mol，忽略吸湿及与空气的反应。",
                  f"{mass} g，浓度偏低。",
                  [f"容量瓶的容积为 {_decimal(v,1000)} L，按 m=cVM 计算得 {_decimal(n,10)}×{_decimal(v,1000)}×40={mass} g。",
                   "烧杯中残留的溶液含有溶质，未洗涤会使进入容量瓶的溶质减少。定容后总体积不变，由 c=n/V 知浓度偏低。"])
    v = r.randint(200, 250)
    return _q("酸碱中和滴定", "实验题", 3,
              f"用 0.1000 mol/L 的 NaOH 标准溶液滴定同一瓶盐酸，每次取盐酸 20.00 mL。三次消耗 NaOH 溶液的体积依次为 {(v-0.2)/10:.2f}、{(v+0.2)/10:.2f}、{(v+12)/10:.2f} mL。第三次已确认滴过终点。求盐酸浓度（保留四位有效数字），解释若计入第三次数据会造成何种偏差。",
              f"{v/2000:.4f} mol/L，结果偏高。",
              [f"第三次已确认过量，应剔除。其余两次相差 0.04 mL，平均为 {v/10:.2f} mL。",
               f"恰好中和时 HCl 与 NaOH 的物质的量相等。c(HCl)=0.1000×{v/10:.2f}/20.00={v/2000:.4f} mol/L。",
               "计入第三次会使平均消耗的 NaOH 体积过大，从而高估盐酸的浓度。"])


def _metabolism(r, mode):
    a, b, t = r.randint(3, 12), r.randint(1, 5), r.randint(2, 6)
    if not mode:
        return _q("光合作用", "实验题", 3,
                  f"测得一片叶在恒温、适宜光照下每小时净吸收 CO₂ {a} mg，在同温度黑暗中每小时释放 CO₂ {b} mg。假定呼吸速率恒定且只考虑光合作用与有氧呼吸。照光 {t} h 时，光合作用共固定多少 CO₂？解释设置黑暗处理的目的。",
                  f"{(a+b)*t} mg。黑暗处理用于测量呼吸速率。",
                  ["黑暗中光合作用停止，CO₂ 的释放速率可反映呼吸速率。",
                   f"在光下，净吸收速率等于总固定速率减去呼吸释放速率，故总固定速率为 {a}+{b}={a+b} mg/h。",
                   f"照光 {t} h，共固定 {(a+b)*t} mg CO₂。"])
    return _q("细胞呼吸", "填空题", 3,
              f"某组织细胞仅以葡萄糖为呼吸底物，只有有氧呼吸和产生乳酸的无氧呼吸。消耗葡萄糖 {a+b} mmol、O₂ {6*a} mmol，且两种呼吸均按教材总反应式完成。则生成乳酸________ mmol。",
              2*b, [f"有氧呼吸消耗葡萄糖与 O₂ 的物质的量之比为 1∶6，故有氧呼吸消耗葡萄糖 {a} mmol。",
                    f"无氧呼吸消耗葡萄糖 {a+b}−{a}={b} mmol。每 1 mol 葡萄糖生成 2 mol 乳酸，因此生成 {2*b} mmol 乳酸。"])


def _genetics(r, mode):
    n = r.randint(4, 24)
    if not mode:
        return _choose(r, "分离定律",
                       f"某植物花色由一对等位基因控制，红花 A 对白花 a 完全显性。Aa 自交，后代存活率相同。在红花后代中随机抽取 {3*n} 株，预计杂合子有多少株？",
                       [f"{k} 株" for k in (2*n, n, 3*n, 0)],
                       ["Aa 自交产生 AA、Aa、aa 的理论比例为 1∶2∶1。只在红花后代中抽样，应排除 aa。",
                        f"红花中杂合子的比例为 2/3，预计为 {3*n}×2/3={2*n} 株。"])
    return _q("自由组合定律", "解答题", 3,
              f"某植物两对等位基因独立遗传，A、B 分别对 a、b 完全显性。AaBb 与 Aabb 杂交，后代存活率相同。求后代两种性状均显性的概率，以及 {8*n} 株后代中表现为两种性状均隐性的预期株数。",
              f"3/8，{n} 株。",
              ["A 位点由 Aa×Aa 得显性概率 3/4，隐性概率 1/4。B 位点由 Bb×bb 得显、隐性概率各 1/2。",
               f"两对基因独立遗传，因此双显性概率为 (3/4)×(1/2)=3/8。双隐性概率为 (1/4)×(1/2)=1/8，预期 {8*n}/8={n} 株。"])


def _ecology(r, mode):
    s, a = r.randint(3, 18), r.randint(10, 20)
    if not mode:
        return _q("能量流动", "填空题", 2,
                  f"某草地生态系统一年内第一营养级同化量为 {100*s} MJ，第二营养级同化量为 {s*a} MJ。两者之间的能量传递效率为________%。",
                  a, ["能量传递效率等于后一营养级同化量与前一营养级同化量的比值乘 100%。",
                      f"代入同一时段数据得 {s*a}/{100*s}×100%={a}%。"])
    return _q("同化量与呼吸消耗", "解答题", 2,
              f"某草食动物种群在一段时间内摄入食物所含能量为 {s*10+a*4} kJ，排出粪便中的能量为 {s*10} kJ，呼吸消耗 {a*3} kJ。计算这段时间内的同化量和用于生长、发育、繁殖的能量，并说明粪便中的能量为何不能计入同化量。",
              f"同化量为 {a*4} kJ，用于生长、发育、繁殖的能量为 {a} kJ。粪便中的能量未被该种群同化。",
              [f"摄入的食物中，未被消化吸收的部分随粪便排出。故同化量为 {s*10+a*4}−{s*10}={a*4} kJ。",
               f"同化量扣除呼吸消耗后，用于生长、发育、繁殖的能量为 {a*4}−{a*3}={a} kJ。"])


def _dna(r, mode):
    n = r.randint(2, 7)
    if not mode:
        x = r.randint(1, 9)
        return _q("半保留复制", "填空题", 2,
                  f"起始时有 {x} 个双链 DNA 分子，所有链都含重氮标记。此后每轮所有 DNA 均复制一次，新链均不带标记，忽略变异和链断裂。第 {n} 轮完成后，含标记的 DNA 分子有________个，占全部 DNA 分子的________。",
                  f"{2*x}，{Fraction(2,2**n)}。",
                  [f"半保留复制使每条原始链始终保留。第一轮后，原来的 {2*x} 条标记链分别进入不同 DNA 分子。",
                   f"第 {n} 轮后 DNA 总数为 {x}×{2**n}={x*2**n}，含标记分子的比例为 {2*x}/{x*2**n}={Fraction(2,2**n)}。"])
    size, a = r.randint(5, 12)*100, r.randint(1, 4)*100
    return _q("碱基互补配对", "解答题", 3,
              f"一个双链 DNA 有 {size} 个碱基对，其中腺嘌呤共 {a} 个。每轮所有分子均准确复制一次。求原 DNA 中鸟嘌呤的个数和前 {n} 轮复制共需的游离鸟嘌呤脱氧核苷酸个数。",
              f"{size-a} 个，{(size-a)*(2**n-1)} 个。",
              [f"每个 A 与一个 T 配对，故 G—C 碱基对数为 {size}−{a}={size-a}，每对含一个 G。",
               f"第 {n} 轮结束有 {2**n} 个 DNA 分子。扣除起始分子已含的 G，新增 G 数为 {size-a}×({2**n}−1)={(size-a)*(2**n-1)}。"])


def _homeostasis(r, mode):
    if not mode:
        low, rise = r.randint(40, 55), r.randint(14, 25)
        return _q("血糖调节", "解答题", 2,
                  f"某健康人餐前、餐后半小时和餐后两小时的血糖浓度依次为 {_decimal(low,10)}、{_decimal(low+rise,10)}、{_decimal(low+1,10)} mmol/L。计算餐后半小时到两小时期间血糖浓度的下降量。餐后血糖升高时，哪类胰岛细胞分泌的哪种激素增加？从两个方面说明该激素如何促使血糖回落。",
                  f"下降 {_decimal(rise-1,10)} mmol/L。胰岛 B 细胞分泌的胰岛素增加。可举促进组织细胞摄取并利用葡萄糖、促进肝糖原合成等。",
                  [f"将餐后半小时与餐后两小时的数据相减，得 {_decimal(low+rise,10)}−{_decimal(low+1,10)}={_decimal(rise-1,10)} mmol/L。",
                   f"餐后半小时血糖比餐前升高 {_decimal(rise,10)} mmol/L。血糖升高可刺激胰岛 B 细胞分泌胰岛素。",
                   "胰岛素促进肌肉等组织摄取、利用葡萄糖，促进糖原合成，减少血液中的葡萄糖。血糖回落后，对胰岛 B 细胞的刺激减弱。"])
    initial, delta = r.randint(280, 298), r.randint(3, 9)
    other = r.choice([i for i in range(2, 10) if i != delta])
    who = "甲" if delta > other else "乙"
    return _q("水盐平衡", "解答题", 2,
              f"甲、乙两人在运动前的血浆渗透压指标均为 {initial} mOsm/kg。运动后甲、乙的读数分别为 {initial+delta} 和 {initial+other} mOsm/kg。若两人对渗透压的调节反应相同，其他因素相同，推测谁的抗利尿激素释放增幅更大。解释其调节过程及尿量和尿液浓度的变化趋势。",
              f"{who}的抗利尿激素释放增幅更大。尿量减少，尿液浓度升高。",
              [f"两人的读数分别上升 {delta} 和 {other} mOsm/kg，{who}的变化更大，渗透压感受器受到的刺激更强。",
               "细胞外液渗透压升高，刺激下丘脑的渗透压感受器。由下丘脑合成、经垂体释放的抗利尿激素增多。",
               "肾小管和集合管对水的重吸收增强，排水量减少，尿液浓度升高，有利于细胞外液渗透压恢复。"])


_BANK = {
    "数学": {"函数": _function, "数列": _series, "三角函数": _trig, "概率统计": _probability, "导数": _derivative},
    "物理": {"运动学": _kinematics, "牛顿运动定律": _newton, "功和能": _energy, "电路": _circuit, "电场": _electric_field},
    "化学": {"物质的量": _amount, "氧化还原反应": _redox, "溶液": _solution, "化学平衡": _equilibrium, "化学实验": _chem_lab},
    "生物": {"细胞代谢": _metabolism, "遗传规律": _genetics, "生态系统": _ecology, "DNA复制": _dna, "稳态与调节": _homeostasis},
}
TOPICS = {subject: list(bank) for subject, bank in _BANK.items()}


def generate(subject, topic, count, seed):
    """同一批题交替抽取两种题型，以题干判重。"""
    if subject not in _BANK or topic not in _BANK[subject]:
        raise ValueError("该学科暂未收录这个专题。")
    if type(count) is not int or not 1 <= count <= 10:
        raise ValueError("每个专题请选择 1 至 10 题。")
    rng = Random(seed)
    first = rng.randrange(2)
    factory = _BANK[subject][topic]
    points = scores(subject)
    rows, seen = [], set()
    for i in range(count):
        for _ in range(100):
            item = factory(rng, (i+first) % 2)
            stem = item["text"].split("\nA. ")[0]
            if stem not in seen:
                item["tags"].insert(0, topic)
                item["max_score"] = points[item["kind"]]
                rows.append(item)
                seen.add(stem)
                break
        else:
            raise ValueError("本次变式数量不足，请减少题量。")
    return rows
