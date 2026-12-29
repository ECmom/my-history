"""질문 속 자료 제목을 먼저 찾고, 맞는 제목이 없으면 벡터 검색을 사용합니다."""
import re
import time
from src.db.supabase_db import get_client

# 전체 본문 대신 번호와 제목만 서버 메모리에 10분간 보관합니다.
_cache = (0, [])
prefixes = ("조선 ", "신라 ", "고구려 ", "백제 ", "고려 ", "발해 ")


def get_titles():
    global _cache
    expires, rows = _cache
    if time.monotonic() < expires:
        return rows

    rows = []
    db = get_client()
    while True:
        start = len(rows)
        page = (db.table("history_items").select("id,title")
                .order("id").range(start, start + 499).execute().data)
        if not page:
            break
        rows.extend(page)
    _cache = (time.monotonic() + 600, rows)
    return rows


def clean(text):
    return re.sub(r"[·ㆍ.・]", "", text)


def find_ids(question, rows):
    # 연속 질문에서 안내 문구를 제외하고 현재 질문을 우선합니다.
    previous, _, current = question.partition("현재 질문:")
    parts = [current.strip().splitlines()[0], previous] if current.strip() else [question]
    for part in parts:
        text = clean(part)
        compact = ''.join(text.split())
        matches = []
        for row in rows:
            title = clean((row["title"] or "").strip())
            names = [title]
            if title.startswith(prefixes):
                names.append(title.split(" ", 1)[1])
            for name in names:
                # 짧은 일반 단어가 긴 이름에 잘못 걸리지 않도록 경계를 확인합니다.
                if len(name.replace(" ", "")) < 3 or name.isdigit() or name.replace(" ", "") not in compact:
                    continue
                pattern = r"(?<![가-힣A-Za-z0-9])" + r"\s*".join(map(re.escape, name.replace(" ", "")))
                pattern += r"(?=(?:으로|에서|에게|부터|까지|처럼|하고|이랑|이란|은|는|이|가|을|를|의|와|과|도|에|로|란)?(?:[^가-힣A-Za-z0-9]|$))"
                found = re.search(pattern, text)
                if found:
                    matches.append((found.start(), found.end(), row["id"]))
                    break
        # '신라 김유신' 안에 포함된 더 짧은 '김유신'은 제외합니다.
        hits = []
        for start, end, key in sorted(matches, key=lambda m: (m[0], -m[1])):
            if any(a <= start and end <= b and (a, b) != (start, end)
                   for a, b, _ in matches):
                continue
            hits.append(key)
        if hits:
            return hits[:3]
    return []


def search_question(question):
    try:
        ids = find_ids(question, get_titles())
        if ids:
            rows = (get_client().table("history_items")
                    .select("id,era,title,summary,content,source_url")
                    .in_("id", ids).execute().data)
            by_id = {row["id"]: row for row in rows}
            results = [by_id[i] for i in ids if i in by_id]
            if results:
                print("제목 우선 검색:", [r["title"] for r in results])
                return results
    except Exception as error:
        print("제목 검색 실패:", type(error).__name__)

    from src.api.vector_search import search_vector
    print("벡터 기반 RAG 검색")
    return search_vector(question)[:3]


