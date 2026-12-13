"""Identify explicit catalog constraints in Mongolian, romanized Mongolian and English."""
import re

# Vowel length varies in informal Latin spelling. Normalize both words and patterns.
GENRES = {
    "Инээдмийн": r"[iu]nedm(?:in|i[nm]?|n)?|inedtei|hoshin|comedy|comedies|funny",
    "Баримтат": r"barimtat|documentar(?:y|ies)|docu",
    "Тулаант": r"tulant(?:ai)?|action",
    "Романтик": r"romantik|romantic|romance",
    "Аймшгийн": r"aimsh(?:g[in]*|igtai|ig)|horror",
    "Шинжлэх ухааны": r"shinjleh uhani(?: zugnult)?|sci[ -]?fi|science fiction",
    "Зөгнөлт": r"zugnult|zognolt",
    "Хүүхэлдэйн": r"huheldein|huhelden|animated|animation|cartoon",
    "Гэр бүлийн": r"ger bulin|family",
    "Адал явдалт": r"adal yavdalt|adventure",
    "Түүхэн": r"tuhen|historical",
    "Драм": r"dram|drama",
    "Гэмт хэрэг": r"gemt her(?:eg|gin)|crime",
    "Триллер": r"tril{1,2}er|thriller",
    "Спортын": r"sport(?:in)?|sports",
    "Намтар": r"namtar(?:chilsan)?|biograph(?:y|ical)|biopic",
    "Нууцлаг": r"nutslag|mystery",
    "Фантази": r"fantazi|fantasy",
    "Хөгжмийн": r"hugjmin",
    "Мюзикл": r"myuzikl|musical",
    "Дайн тулаан": r"daini|war movies?",
    "Барууны": r"baruni|western",
    "shootout": r"budalts(?:antai|an|dag|adag)|gunfight(?:s)?|shoot[ -]?out(?:s)?",
}
ALTERNATES = {"Спортын":{"Спорт"}, "Дайн тулаан":{"Дайнт"}, "Барууны":{"Өрнөдийн"}}
TOKENS = re.compile(r"(?<!\w)(?:"+"|".join(f"(?P<g{i}>{pattern})" for i,pattern in enumerate(GENRES.values()))+r")(?!\w)")
NAMES = tuple(GENRES)


def parse(romanized):
    text = re.sub(r"([aeiou])\1+", r"\1", romanized.casefold().replace("kh","h"))
    text = re.sub(r"\b(aimshig|huchirhiilel|tulan)gui\b", r"\1 bish", text)
    # Each group contains alternatives. Separate groups are all required.
    groups, excluded = [], set()
    end = 0
    for match in TOKENS.finditer(text):
        name = NAMES[int(match.lastgroup[1:])]
        gap = text[end:match.start()]
        after = text[match.end():]
        if re.search(r"\b(?:not|without|except)\s*$", gap) or re.match(r"\s+(?:bish|busad|gui)\b", after):
            excluded.add(name)
        elif groups and re.fullmatch(r"\s*(?:esvel|eshuul|or|/)\s*",gap):
            groups[-1].add(name)
        else:
            groups.append({name})
        end = match.end()
    origin = None
    if groups or excluded:
        if re.search(r"\bmongol(?:in)?\b",text): origin = "mongolian"
        elif re.search(r"\bgadad(?:in)?\b",text): origin = "foreign"
    return groups, excluded, origin


def accepts(movie, constraints):
    groups, excluded, origin = constraints
    if origin and movie["catalog_group"] != origin:
        return False
    tags = set(movie["genres"])
    for main, aliases in ALTERNATES.items():
        if tags & aliases:
            tags.add(main)
    if (set(movie["keywords"] or []) & {"shootout","gunfight"}
            or re.search("буудалц|гал нээ", movie["overview"] or "", re.I)):
        tags.add("shootout")
    return not (tags & excluded) and all(tags & group for group in groups)
