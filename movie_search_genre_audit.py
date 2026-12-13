"""Repeatable top-five prompt checks against independent catalog criteria."""
import re
from movie_search_trial import write
from movie_search_hybrid import OUT

CASES = {
    "uneedmin": "Инээдмийн", "ineedmin kino": "Инээдмийн", "инээдмийн кино санал болгооч": "Инээдмийн",
    "funny movie": "Инээдмийн", "инээдтэй юм үзмээр байна": "Инээдмийн",
    "buudaltsaantai ineedmin kino": "Инээдмийн|shootout",
    "буудалцаантай инээдмийн кино": "Инээдмийн|shootout",
    "ineedmiin tulaant kino": "Инээдмийн|Тулаант",
    "action comedy": "Инээдмийн|Тулаант", "тулаант инээдмийн кино санал болго": "Инээдмийн|Тулаант",
    "barimtat kino": "Баримтат", "баримтат кино үзье": "Баримтат", "documentary": "Баримтат",
    "romantic comedy": "Инээдмийн|Романтик", "романтик инээдмийн кино": "Инээдмийн|Романтик",
    "aimshgiin kino": "Аймшгийн", "аймшгийн инээдмийн кино": "Инээдмийн|Аймшгийн",
    "шинжлэх ухааны зөгнөлт": "Шинжлэх ухааны", "sci-fi movie": "Шинжлэх ухааны",
    "хуухэлдэйн кино": "Хүүхэлдэйн", "гэр бүлийн хүүхэлдэйн": "Гэр бүлийн|Хүүхэлдэйн",
    "адал явдалт кино": "Адал явдалт", "түүхэн драм": "Түүхэн|Драм",
    "гэмт хэргийн триллер": "Гэмт хэрэг|Триллер", "sportiin kino": "спорт",
    "намтар кино": "Намтар", "монгол инээдмийн кино": "mongolian|Инээдмийн",
    "гадаад баримтат кино": "foreign|Баримтат", "тулаант биш инээдмийн кино": "Инээдмийн|!Тулаант",
    "аймшгийн эсвэл инээдмийн кино": "Аймшгийн/Инээдмийн",
}

def matches(movie, rule):
    tags = set(movie["genres"])
    for item in rule.split("|"):
        if item == "shootout":
            if not (set(movie["keywords"]) & {"shootout","gunfight"} or re.search("буудалц|гал нээ", movie["overview"])):
                return False
        elif item in ("mongolian", "foreign"):
            if movie["catalog_group"] != item: return False
        elif item == "спорт":
            if not tags.intersection({"Спорт","Спортын"}): return False
        elif item.startswith("!"):
            if item[1:] in tags: return False
        elif not tags.intersection(item.split("/")):
            return False
    return True

def audit(engine, stage):
    rows=[]
    for q,rule in CASES.items():
        found=engine.search(q)
        for i,m in enumerate(found,1):
            rows.append(dict(query=q,rule=rule,rank=i,title=m["title"],movie_id=m["movie_id"],
                             genres="|".join(m["genres"]),matched=int(matches(m,rule))))
    write(OUT/f"genre_audit_{stage}.csv",rows)
    print(stage,len(rows),sum(r["matched"] for r in rows))
