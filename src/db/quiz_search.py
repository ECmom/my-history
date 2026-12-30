# 25-1. 지문과 보기에서 역사 자료 제목을 찾기
from src.api.quiz_explain import get_client


def compact(text):
    return "".join((text or "").split()).replace("·", "")


def find_titles(text, titles):
    text = compact(text)
    matches = []
    for title in titles:
        word = compact(title)
        if len(word) >= 3 and word in text:
            matches.append(title)
    return matches


if __name__ == "__main__":
    db = get_client()
    titles = []
    start = 0
    while True:
        rows = (db.table("history_items").select("title")
                .order("title").range(start, start + 499).execute().data)
        if not rows:
            break
        titles.extend(row["title"] for row in rows)
        start += len(rows)

    questions = (db.table("quiz_questions").select("*")
                 .eq("exam_round", 81).eq("exam_level", "심화")
                 .order("question_no").execute().data)

    hits = 0
    total = 0
    for q in questions:
        if q["choice_type"] != "text":
            continue
        total += 1
        stem = find_titles(q["question_text"], titles)
        answer = find_titles(q[f"choice_{q['answer']}"], titles)
        if stem or answer:
            hits += 1
        print(q["question_no"], q["era"], "지문", stem, "정답 보기", answer)

    print("조회한 자료 수:", len(titles))
    print("지문 또는 정답 보기에 제목이 있는 문항:", hits, "/", total)
    print("제목을 못 찾은 문항:", total - hits)
