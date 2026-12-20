"""不依赖外部模型的菜谱问答和食品安全提示。"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FoodContext:
    id: str
    name: str
    category: str
    ingredients: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class LocalAnswer:
    answer: str
    related_recipes: list[FoodContext]
    sources: list[tuple[str, str]]
    is_allergy_notice: bool = False


_ALLERGY = (
    "FDA 食物过敏指南",
    "https://www.fda.gov/food/nutrition-food-labeling-and-critical-foods/food-allergies",
)
_EMERGENCY = (
    "NHS 严重过敏反应应对",
    "https://www.nhs.uk/conditions/anaphylaxis/",
)
_SYMPTOMS = ("CDC 食物中毒症状", "https://www.cdc.gov/food-safety/signs-symptoms/index.html")
_STORAGE = ("USDA 剩菜保存指南", "https://ask.fsis.usda.gov/article/How-do-I-handle-leftovers-safely")
_COOKING = (
    "FoodSafety.gov 安全中心温度",
    "https://www.foodsafety.gov/food-safety-charts/safe-minimum-internal-temperatures",
)
_PREPARATION = (
    "国家卫生健康委食品安全科普",
    "https://www.nhc.gov.cn/xcs/c100122/202605/2e40aaa19357414f973b7b04c22187b2.shtml",
)
_SPOILED_FOOD = (
    "怀化市市场监管局家庭聚餐食品安全提示",
    "https://www.huaihua.gov.cn/amr/c110027/202112/05fce3a613374835ba7d2bbaa82b1391.shtml",
)
_POTATO_SAFETY = (
    "中山市市场监管局常见食品安全提示",
    "https://www.zs.gov.cn/zjj/spypaqxxgk/aqxf/xfzs/content/post_2392798.html",
)
_HIGHER_RISK = ("CDC 食源性疾病高风险人群", "https://www.cdc.gov/food-safety/risk-factors/")
_PREGNANCY = (
    "CDC 孕期食品安全",
    "https://www.cdc.gov/food-safety/foods/pregnant-women.html",
)
_BABY = (
    "CDC 婴幼儿应避免的食物",
    "https://www.cdc.gov/infant-toddler-nutrition/foods-and-drinks/foods-and-drinks-to-avoid-or-limit.html",
)

_BREATHING = (
    "呼吸困难", "不能呼吸", "喘不过气", "喘不上气", "呼吸不上来", "喉咙发紧", "喉咙紧",
    "喉咙肿", "喉头水肿", "喉咙堵", "舌头肿", "嘴唇肿", "吞咽困难",
    "晕倒", "失去意识", "休克", "窒息", "噎住",
)
_SEVERE_ILLNESS = (
    "血便", "便血", "拉血", "吐血", "腹泻带血", "高烧", "高热",
    "喝水都吐", "喝水也吐", "喝水就吐", "一直吐", "吐个不停", "频繁呕吐", "脱水",
)
_SYMPTOM_WORDS = (
    "疑似中毒", "吃坏肚子", "吃完不舒服", "吃了不舒服", "腹泻", "拉肚子", "呕吐",
    "肚子疼", "肚子痛", "腹痛", "恶心", "起疹", "皮疹", "荨麻疹", "嘴麻", "嘴痒",
)
_SPOILAGE = (
    "发霉", "长霉", "霉斑", "变质", "发臭", "异味", "馊了", "发酸了", "黏糊",
    "发黏", "胀包", "鼓包", "罐头鼓", "过期",
)
_KEEPING = (
    "剩菜", "剩饭", "隔夜", "常温", "室温", "没冷藏", "没放冰箱",
    "忘了放冰箱", "放了一夜", "放了一天", "过夜", "冰箱", "冷藏", "冷冻", "解冻", "复热",
)
_RAW = (
    "还没熟", "没熟", "不熟", "未熟", "半生", "夹生", "没煮透", "没炒透",
    "生吃", "生鸡", "生肉", "生猪", "生蛋", "生鸡蛋", "生海鲜", "生鱼片",
    "刺身", "溏心蛋", "流心蛋", "溏心", "带血丝", "带血水",
)
_PREGNANT = ("孕妇", "怀孕", "孕期", "孕早期", "孕晚期")
_INFANT = ("宝宝", "婴儿", "婴幼儿", "辅食", "个月大", "个月的孩子", "不满一岁")
_AT_RISK = (
    "小孩", "儿童", "幼儿", "老人", "老年", "免疫力低", "免疫低下",
    "免疫功能低下", "免疫抑制", "化疗", "器官移植",
)
_MEDICAL = (
    "糖尿病", "肾病", "肾功能", "透析", "痛风", "高尿酸", "高血压",
    "血糖高", "用药", "服药", "术后", "乳糖不耐受", "乳糜泻",
)
_NEGATION = re.compile(r"(?:没有出现|没出现|未出现|没有|并未|并无|不再|没|未|无)$")


def _mentions(question: str, phrases: tuple[str, ...]) -> bool:
    """检查关键词，跳过紧邻的否定，如“没有呼吸困难”。"""
    return any(
        not _NEGATION.search(question[:match.start()])
        for phrase in phrases
        for match in re.finditer(re.escape(phrase), question)
    )


def _notice(
    answer: str, *sources: tuple[str, str], is_allergy_notice: bool = False
) -> LocalAnswer:
    return LocalAnswer(answer, [], list(sources), is_allergy_notice=is_allergy_notice)


def safety_answer(question: str) -> LocalAnswer | None:
    """明显的食品安全或健康相关问句使用固定提示，优先于一般搭配。"""
    question = re.sub(r"\s+", "", question)
    if _mentions(question, _BREATHING):
        return _notice(
            "如果现在有呼吸困难、喉咙或舌头肿胀、晕厥，或被食物噎住，请立即停止进食并拨打当地急救电话。"
            "若怀疑严重过敏且有医生为你开具的肾上腺素自动注射器，按个人急救方案使用。不要等在线回复。",
            _EMERGENCY,
        )
    if _mentions(question, _SEVERE_ILLNESS):
        return _notice(
            "如果现在有血便、高烧、反复呕吐导致喝不下水，或出现明显脱水，请尽快就医。"
            "先别继续吃可疑食物，可记下吃了什么、进食时间和症状开始的时间，方便就诊。",
            _SYMPTOMS,
        )
    if _mentions(question, ("过敏", "过敏原", "交叉接触", "把花生挑掉")):
        return _notice(
            "有已知或疑似食物过敏时，先别吃含有该食材或配料不明的菜，也别靠尝一口判断。"
            "核对酱料、油和包装配料，留意共用餐具或锅具带来的交叉接触。"
            "如果已经出现症状，停止进食并联系医生。出现呼吸困难、喉舌肿胀或晕厥时立即呼叫急救。",
            _ALLERGY, _EMERGENCY,
            is_allergy_notice=True,
        )
    if _mentions(question, _SYMPTOM_WORDS):
        return _notice(
            "先别继续吃可疑食物。仅凭吃了什么和简单症状，无法判断原因。"
            "如果症状持续、加重，或出现血便、高烧、喝不下水、尿量明显减少，请尽快就医。"
            "孕期出现发热或不适，也应尽快联系医生。",
            _SYMPTOMS,
        )
    if _mentions(question, ("土豆", "马铃薯", "洋芋")) and _mentions(question, ("发芽", "长芽", "发绿", "变绿")):
        return _notice("发现土豆发芽或变绿，先别吃。不能凭尝味判断安全，也别指望加热能消除风险。", _POTATO_SAFETY)
    if _mentions(question, _SPOILAGE):
        return _notice(
            "如果这份菜已经发霉、发黏、有异常气味，或易腐食品超过包装标注的食用期限，先别吃。"
            "不要试吃，也不要靠重新加热来补救。如果只是看到包装日期，说明食品种类、日期标注和保存情况，我可以帮你核对。",
            _SPOILED_FOOD,
        )
    if _mentions(question, _KEEPING) and _mentions(
        question, ("能吃", "不能吃", "能不能", "可以吃", "多久", "还行", "安全", "怎么放", "保存", "加热", "复热", "隔夜")
    ):
        if _mentions(question, ("隔夜", "过夜", "放了一夜", "放了一天")) and _mentions(
            question, ("常温", "室温", "没冷藏", "没放冰箱", "忘了放冰箱")
        ):
            return _notice(
                "如果是已经煮熟的饭菜，在室温放了一夜就应丢弃，别试吃或重新加热后再吃。"
                "易腐剩菜一般应在 2 小时内冷藏，环境高于约 32°C 时应在 1 小时内冷藏。",
                _STORAGE,
            )
        return _notice(
            "要判断能不能吃，需要知道食物种类、放了多久、温度和是否及时冷藏。"
            "对易腐剩菜，常温超过 2 小时应丢弃，高于约 32°C 时限为 1 小时。"
            "及时冷藏在约 4°C 或更低的熟剩菜一般在 3–4 天内用完。"
            "保存时间或温度拿不准时，先别吃。",
            _STORAGE,
        )
    if _mentions(question, _INFANT):
        return _notice(
            "给婴幼儿选食物要看月龄、食材、质地和做法。先告诉我孩子多大、这道菜怎么做。"
            "未满 12 个月不要喂蜂蜜。若已有过敏史或特殊喂养需求，可以向儿科医生核实。",
            _BABY,
        )
    if _mentions(question, _PREGNANT + _AT_RISK):
        source = _PREGNANCY if _mentions(question, _PREGNANT) else _HIGHER_RISK
        return _notice(
            "如果是孕期、幼儿、老年人或免疫功能较弱的人，优先选彻底煮熟、保存得当的食物，"
            "避开生或半熟的肉、蛋和海鲜，以及未经过巴氏杀菌的乳制品。"
            "告诉我具体食材、怎么做以及给谁吃，我可以帮你核对常见注意事项。",
            source, _COOKING,
        )
    if _mentions(question, _RAW):
        if _mentions(question, ("豆角", "四季豆", "菜豆", "鲜黄花菜")):
            return _notice("这类食材夹生时先别吃，四季豆和鲜黄花菜应烧熟煮透。", _PREPARATION)
        return _notice(
            "如果肉、蛋或海鲜还没熟，先别吃，继续加热到适合这类食材的安全状态。"
            "肉类可以用食物温度计核对中心温度，外表颜色不能替代测温。"
            "你问的是什么食材，现在是生的还是已经加热过？",
            _COOKING,
        )
    if _mentions(question, _MEDICAL):
        return _notice(
            "这种情况是否适合吃这道菜，要看医生给你的饮食要求、配料和实际份量。"
            "可以告诉我菜名和你要控制的成分，我可以帮你核对菜谱里写了什么。"
            "涉及病情、用药或摄入量时，按医生或临床营养师的建议安排。",
        )
    return None


_FOOD_ALIASES = {
    "西红柿": "番茄", "洋芋": "土豆", "马铃薯": "土豆", "花椰菜": "菜花",
    "鸡蛋清": "鸡蛋", "蛋白": "鸡蛋", "蛋清": "鸡蛋", "蛋黄": "鸡蛋",
    "鸡胸肉": "鸡肉", "鸡翅": "鸡肉", "鸡腿": "鸡肉",
    "虾仁": "虾", "大虾": "虾", "鲜虾": "虾",
    "黄豆": "大豆",
}
_MEATS = ("猪肉", "五花肉", "排骨", "培根", "牛肉", "羊肉", "鸡肉", "鸭肉")
_FOOD_GROUPS = {
    "猪肉": ("猪肉", "五花肉", "排骨", "培根", "火腿", "里脊"),
    "肉": _MEATS + ("鲈鱼", "虾", "鱿鱼", "螃蟹", "鱼肉"),
    "海鲜": ("鱼", "虾", "蟹", "鱿鱼", "贝", "蚝油", "鱼露"),
    "乳制品": ("奶", "奶油", "奶酪", "乳清", "黄油", "酸奶"),
    "大豆": ("大豆", "豆浆", "豆腐", "豆干", "酱油", "生抽", "老抽", "豆瓣酱"),
    "辣椒": ("辣椒", "小米辣", "辣椒酱"),
}
_AVOID = re.compile(
    r"(?<![能可])(?:不能吃|吃不了|不想吃|不吃|不要吃|不放|不加|"
    r"别放|别吃|不要放|不要加|忌口是|忌口有|忌食|避免吃)"
)
_PAIRING = (
    "搭配", "配什么", "配点", "配菜", "一起吃", "相克", "同吃", "同食",
    "推荐", "吃什么", "做什么", "配饭", "配面",
)
_CAN_EAT = ("能吃", "能不能吃", "可以吃", "适合吃", "可不可以吃", "能食用")
_NAMED_PAIR = re.compile(
    r"(?:(?:搭配|配上)[^？?，,。！!]+?(?:合适吗|怎么样|行吗|好吗|吗|么|呢)"
    r"|(?:和|跟|与)[^？?，,。！!]+?(?:一起吃|同食|同吃|搭配))"
)
_PANTRY_FOODS = {"番茄", "鸡蛋", "土豆", "菠菜", "豆腐", "黄瓜", "米饭", "面条", "牛肉", "鸡肉"}
_SEASONINGS = {"食用油", "盐", "白糖", "生抽", "老抽", "料酒", "大蒜", "葱", "姜", "醋"}


def _normalize_food(text: str) -> str:
    for original, common in _FOOD_ALIASES.items():
        text = text.replace(original, common)
    return text


def _restrictions(question: str, foods: set[str]) -> tuple[set[str], bool]:
    """只把位于明确回避表达之后的食物当作忌口。"""
    normalized = _normalize_food(question)
    names = sorted(foods | set(_FOOD_ALIASES.values()) | set(_FOOD_GROUPS), key=lambda name: (-len(name), name))
    avoided: set[str] = set()
    for match in _AVOID.finditer(normalized):
        tail = re.split(r"[，,。！？?!；;\n]", normalized[match.end():], maxsplit=1)[0]
        if tail.strip() in {"", "吗", "么", "呢"}:
            continue
        for fragment in re.split(r"、|和|跟|以及|及|与|或|/", tail):
            fragment = re.sub(r"^(?:[\s：:]+|任何|一点|所有|含有|含)", "", fragment).strip()
            food = next((name for name in names if fragment.startswith(name)), None)
            if food is None:
                return avoided, True
            avoided.add(food)
    return avoided, False


def _contains(recipe: FoodContext, avoided: set[str]) -> bool:
    ingredients = tuple(_normalize_food(item) for item in (*recipe.ingredients, recipe.name))
    return any(
        term in ingredient
        for food in avoided
        for term in _FOOD_GROUPS.get(food, (food,))
        for ingredient in ingredients
    )


def _mentioned_foods(question: str, names: set[str]) -> list[str]:
    # 先匹配全菜名，避免把“番茄炒蛋”同时认成菜名和配料。
    alternatives = "|".join(re.escape(name) for name in sorted(names, key=lambda name: (-len(name), name)))
    return list(dict.fromkeys(re.findall(alternatives, _normalize_food(question)))) if alternatives else []


_SHRIMP_NAMES = {"虾", "龙虾", "小龙虾", "虾皮", "虾米", "虾酱", "虾粉"}
_CRAB_NAMES = {"蟹", "螃蟹", "蟹肉", "蟹黄", "蟹膏"}
_OYSTER_NAMES = {"牡蛎", "生蚝", "蚝", "海蛎", "蚝油"}
_SHELL_NAMES = _OYSTER_NAMES | {"扇贝", "干贝", "蛤蜊", "蛏子", "鲍鱼", "贻贝"}
_FISH_NAMES = {"鱼", "鱼肉", "鲈鱼", "鲤鱼", "鳕鱼", "鲑鱼", "三文鱼", "鲫鱼", "带鱼", "鱼露"}
_MILK_NAMES = {"牛奶", "乳粉", "奶粉", "全脂奶粉", "脱脂奶粉", "乳清", "乳清粉", "乳酪", "奶酪", "酸奶"}
_EGG_NAMES = {"鸡蛋", "全蛋", "蛋粉", "全蛋粉", "鸡蛋粉"}
_ALLERGEN_NAMES = {
    "花生": {"花生", "花生米", "花生仁", "碎花生", "花生碎", "花生酱", "花生油", "花生粉"},
    "虾": _SHRIMP_NAMES,
    "蟹": _CRAB_NAMES,
    "螃蟹": _CRAB_NAMES,
    "甲壳类": _SHRIMP_NAMES | _CRAB_NAMES,
    "牡蛎": _OYSTER_NAMES,
    "生蚝": _OYSTER_NAMES,
    "蚝": _OYSTER_NAMES,
    "贝类": _SHELL_NAMES,
    "海鲜": _SHRIMP_NAMES | _CRAB_NAMES | _SHELL_NAMES | _FISH_NAMES | {"鱿鱼", "章鱼"},
    "鱼": _FISH_NAMES,
    "鸡蛋": _EGG_NAMES,
    "蛋": _EGG_NAMES | {"鸭蛋", "鹅蛋", "鹌鹑蛋"},
    "牛奶": _MILK_NAMES,
    "乳制品": _MILK_NAMES,
    "大豆": {"大豆", "豆腐", "豆浆", "豆干", "黄豆酱", "大豆粉", "大豆油"},
    "小麦": {"小麦", "小麦粉", "面粉", "低筋面粉", "中筋面粉", "高筋面粉", "全麦面粉"},
    "芝麻": {"芝麻", "白芝麻", "黑芝麻", "芝麻油", "芝麻酱", "小磨香油", "芝麻香油", "纯芝麻油"},
    "坚果": {"核桃", "腰果", "杏仁", "开心果", "松子", "榛子", "巴旦木", "扁桃仁", "碧根果", "夏威夷果"},
}
_ALLERGY_NEGATION = re.compile(r"(?:不是|并非|没有|从不|未|不|非)(?:对)?\s*$")


def known_allergens(question: str, context: FoodContext) -> list[str]:
    """从明确关联到“过敏”的食材中，找出菜谱已登记的对应配料。"""
    ingredients = {ingredient: _normalize_food(ingredient) for ingredient in context.ingredients if ingredient}
    known = set(ingredients.values()) | set(_ALLERGEN_NAMES) | set().union(*_ALLERGEN_NAMES.values())
    names = "|".join(re.escape(name) for name in sorted(known, key=lambda name: (-len(name), name)))
    food_list = rf"(?:{names})(?:\s*(?:、|和|以及|及|与|跟|或|/)\s*(?:{names}))*"
    before_allergy = re.compile(
        rf"(?P<foods>{food_list})\s*(?:(?:都|也|会|容易|可能|严重|比较|很|有点)\s*)*过敏"
    )
    after_allergen = re.compile(rf"过敏原\s*(?:是|有|[：:])\s*(?P<foods>{food_list})")

    requested: set[str] = set()
    for clause in re.split(r"[，,。！？?!；;\n]", _normalize_food(question)):
        for pattern in (before_allergy, after_allergen):
            for match in pattern.finditer(clause):
                if _ALLERGY_NEGATION.search(clause[:match.start()]):
                    continue
                requested.update(_mentioned_foods(match["foods"], known))

    aliases = {alias for name in requested for alias in _ALLERGEN_NAMES.get(name, {name})}
    return [original for original, normalized in ingredients.items() if normalized in aliases]


def answer_locally(
    question: str, context: FoodContext | None, catalog: list[FoodContext]
) -> LocalAnswer:
    answer = safety_answer(question)
    if answer is not None:
        return answer

    foods = _PANTRY_FOODS | {
        _normalize_food(item)
        for recipe in [*catalog, *([context] if context else [])]
        for item in (*recipe.ingredients, recipe.name)
        if item
    }
    avoided, unclear = _restrictions(question, foods)
    if unclear:
        return _notice("你想避开哪些食材？把食材名和想搭配的菜告诉我，我再从菜谱库里帮你挑。")

    conflict = context is not None and _contains(context, avoided)
    pairing = _mentions(question, _PAIRING)
    mentions = _mentioned_foods(question, foods)
    if pairing and not avoided:
        pair = mentions or ([_normalize_food(context.name)] if context else [])
        if context and len(pair) == 1 and _normalize_food(context.name) not in pair:
            pair = [_normalize_food(context.name), *pair]
        if len(pair) == 2 and not _mentions(question, ("什么", "哪些", "哪道")):
            left, right = pair
            found = [
                dish for dish in catalog
                if set(pair).issubset(_normalize_food(item) for item in dish.ingredients)
            ][:3]
            if found:
                return LocalAnswer(
                    f"「{left}」和「{right}」在食材新鲜、处理得当且没有个人忌口时可以搭配。"
                    f"菜谱库的「{found[0].name}」就同时用了这两样。",
                    found,
                    [],
                )
            return _notice(
                f"「{left}」和「{right}」各自处理得当、也没有个人忌口时，可以作为一餐的搭配。"
                "你是想分开做两道菜，还是想用它们做一道菜？"
            )
        if _NAMED_PAIR.search(question) and not _mentions(question, ("什么", "哪些", "哪道")):
            return _notice("菜谱库里没有找到你说的完整搭配。告诉我两种食材怎么做，或者想配成什么口味，我再帮你看看。")

    if not pairing and not avoided and len(mentions) == 1 and _mentions(question, _CAN_EAT):
        name = mentions[0]
        exact_dish = any(_normalize_food(dish.name) == name for dish in catalog)
        if not exact_dish and (context is None or _normalize_food(context.name) != name):
            return _notice(
                f"「{name}」是常见食材。新鲜、处理得当且没有个人忌口时，健康成年人一般可以吃。"
                "你是担心哪种情况，比如保存、做法或吃了不舒服？"
            )

    if context and not conflict and not pairing:
        if context.ingredients:
            ingredients = "、".join(context.ingredients[:8])
            if len(context.ingredients) > 8:
                ingredients += "等"
            return LocalAnswer(
                f"菜谱里的「{context.name}」用了{ingredients}。"
                "你想确认的是某种配料能不能吃，还是这份菜的做法或保存情况？",
                [context],
                [],
            )
        return _notice(f"「{context.name}」的食材还没登记。能说一下里面放了什么、怎么做的吗？")
    if context is None and not avoided and not pairing:
        return _notice("你在问哪道菜或哪种食材？告诉我菜名，以及你是想找搭配，还是想确认食材、做法或保存情况。")

    options = [
        dish for dish in catalog
        if dish.ingredients and (context is None or dish.id != context.id) and not _contains(dish, avoided)
    ]
    if conflict and context:
        order = (context.category, "素菜", "主食", "汤", "荤菜", "家常")
        intro = f"「{context.name}」的菜名或配料里有你想避开的食材，建议换一道。"
    elif context:
        order = {
            "荤菜": ("素菜", "主食", "汤"),
            "家常": ("素菜", "主食", "汤"),
            "素菜": ("荤菜", "主食", "汤"),
            "主食": ("荤菜", "素菜", "汤"),
            "汤": ("荤菜", "素菜", "主食"),
        }.get(context.category, ("素菜", "主食", "汤"))
        intro = f"给「{context.name}」配一餐，可以选些食材不同的菜。"
        main_ingredients = {_normalize_food(item) for item in context.ingredients} - _SEASONINGS
        options.sort(key=lambda dish: (
            len(main_ingredients.intersection(map(_normalize_food, dish.ingredients))),
            len(dish.ingredients),
        ))
    else:
        order = ("家常", "素菜", "主食", "汤", "荤菜")
        intro = "想搭一顿家常饭，可以挑一道家常菜，再配一份青菜和主食。"

    if "相克" in question:
        intro = "判断两样食物能不能同吃时，先核对个人忌口、食材新鲜度和做法，不用照着网上的“食物相克”表配菜。"

    related: list[FoodContext] = []
    for category in dict.fromkeys(order):
        match = next((dish for dish in options if dish.category == category), None)
        if match is not None:
            related.append(match)
        if len(related) == 3:
            break
    if not related:
        related = options[:3]
    if related:
        names = "、".join(f"「{dish.name}」" for dish in related)
        return LocalAnswer(f"{intro}菜谱库里可以看看{names}。", related, [])
    return _notice(f"{intro}暂时没有合适的库内菜谱。你手边还有哪些食材？")
