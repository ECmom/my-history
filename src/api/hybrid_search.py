import re

from src.api.title_search import find_ids, get_titles
from src.db.supabase_db import get_client, search_history


def hybrid_search(question, keyword=""):

    from src.api.vector_search import search_vector

    # 1. 현재 질문 추출
    current = question.split("현재 질문:", 1)[-1].strip()

    if not current:
        return []

    if "현재 질문:" in question:
        current = current.splitlines()[0]

    # 2. 제목 검색
    ids = find_ids(current, get_titles())

    titles = []

    if ids:
        titles = (
            get_client()
            .table("history_items")
            .select("id,era,title,summary,content,source_url")
            .in_("id", ids)
            .execute()
            .data
        )

    # 3. 키워드 검색
    words = search_history(keyword) if keyword else []

    # 4. 벡터 유사도 검색
    vectors = search_vector(
        (keyword + " " + current).strip()
    )

    # 5. 검색 결과 통합 및 중복 제거
    candidates = {}

    for item in titles + vectors + words:
        key = (item["title"], item.get("summary") or "")
        candidates.setdefault(key, item)

    # 6. 핵심 키워드 분리
    terms = re.split(r"(?:와|과)\s+", keyword) if keyword else []

    # 7. 관련성 평가
    def score(item):

        text = item["title"] + " " + (item.get("summary") or "")

        hits = sum(term in text for term in terms)

        return (
            item.get("id") in ids,
            hits,
            item["title"] == keyword
        )

    # 8. 검색 결과 재정렬
    ranked = sorted(
        candidates.values(),
        key=score,
        reverse=True
    )

    print("검색 순위:", [item["title"] for item in ranked])

    # 9. 상위 3건 반환
    return ranked[:3]
