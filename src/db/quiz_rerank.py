"""25-4. 같은 시대 후보를 점수순으로 정렬하는 실습. DB 조회만 합니다."""
from collections import Counter
from src.db.quiz_search import compact, find_titles, get_client
from src.db.quiz_search_era import clues, era_groups


def score_document(doc, stem, answer, keys):
    title, summary, body, groups = doc
    name = compact(title)
    score = 0
    reasons = []
    # 실험용 가중치입니다. 정답 보기는 기출 복습용으로만 사용합니다.
    if len(name) >= 3 and name in compact(answer):
        score += 8
        reasons.append("정답 보기의 제목 +8")
    if len(name) >= 3 and name in compact(stem):
        score += 6
        reasons.append("지문의 제목 +6")
    for word in sorted(keys & (summary | body)):
        if word in summary:
            score += 3
            reasons.append(word + "(요약) +3")
        else:
            score += 1
            reasons.append(word + "(본문) +1")
    return score, reasons


def compare():
    db = get_client()
    questions = (db.table("quiz_questions").select("*")
                 .eq("exam_round", 81).eq("exam_level", "심화")
                 .eq("choice_type", "text").order("question_no").execute().data)
    eras = {q["question_no"]: q["era"] for q in questions}
    inputs = {}
    for q in questions:
        inputs[q["question_no"]] = (q["question_text"], q[f"choice_{q['answer']}"])

    terms = {n: clues(stem) | clues(answer) for n, (stem, answer) in inputs.items()}
    all_terms = set().union(*terms.values())
    docs = []
    frequency = Counter()
    while True:
        start = len(docs)
        rows = (db.table("history_items").select("title,summary,content,era")
                .order("id").range(start, start + 249).execute().data)
        if not rows:
            break
        for row in rows:
            summary = clues(row["summary"]) & all_terms
            body = clues(row["content"]) & all_terms
            frequency.update(summary | body)
            docs.append((row["title"], summary, body, era_groups(row["era"])))
        print("자료 읽는 중", len(docs), flush=True)

    titles = [doc[0] for doc in docs]
    matched = changed = single = tied = 0
    for n, (stem, answer) in inputs.items():
        hits = find_titles(stem, titles) + find_titles(answer, titles)
        # 여러 자료에서 흔하게 나오는 말은 제외합니다.
        keys = {word for word in terms[n] if 0 < frequency[word] <= 30}
        candidates = []
        for index, (title, summary, body, groups) in enumerate(docs):
            for stage, words in [(1, summary), (2, summary | body)]:
                common = keys & words
                # 서로 다른 단서 두 개 또는 긴 단서 한 개
                if len(common) >= 2 or any(len(w) >= 4 for w in common):
                    candidates.append((stage, -len(common), title, sorted(common), index))
                    break
        # 추가 후보에서 흔한 서술 표현을 제외한 결과도 비교합니다.
        endings = ("하여", "하며", "하고", "하게", "하기", "되어", "되지", "우며", "으로", "에게", "적인", "들", "게", "고", "적인데")
        kept = []
        for stage, _, title, words, index in candidates:
            useful = [w for w in words if not w.endswith(endings)]
            if len(useful) >= 2 or any(len(w) >= 4 for w in useful):
                kept.append((stage, title, useful, index))
        # 동일 제목이라도 각각의 자료에 기록된 시대를 확인합니다.
        indices = {i for i, doc in enumerate(docs) if doc[0] in hits}
        indices.update(item[3] for item in kept)
        same, unknown, other = [], [], []
        ranked = []
        useful_keys = {word for word in keys if not word.endswith(endings)}
        for i in sorted(indices):
            title, _, _, groups = docs[i]
            if not groups or not era_groups(eras[n]):
                unknown.append(title)
            elif groups & era_groups(eras[n]):
                same.append(title)
                score, reasons = score_document(docs[i], stem, answer, useful_keys)
                ranked.append((score, title, reasons))
            else:
                other.append(title)
        if same:
            matched += 1
            ranked.sort(key=lambda item: item[0], reverse=True)
            if len(ranked) == 1:
                single += 1
            elif ranked[0][0] == ranked[1][0]:
                tied += 1
            if ranked[0][1] != same[0]:
                changed += 1
            print(f"\n{n}번 {eras[n]} | 기존 첫 자료: {same[0]}")
            for score, title, reasons in ranked[:3]:
                print(f"  {score}점 {title} | {', '.join(reasons)}")
    print("\n===== 리랭킹 결과 =====")
    print("같은 시대 후보가 있는 문항:", matched, "/", len(inputs))
    print("후보가 하나뿐인 문항:", single)
    print("후보가 둘 이상인 문항:", matched - single)
    print("최고 점수가 동점인 문항:", tied)
    print("첫 자료가 변경된 문항:", changed)
    print("후보가 없는 문항:", len(inputs) - matched)
    print("점수는 검색 순서를 정하는 실험값이며 정확도가 아닙니다.")


if __name__ == "__main__":
    compare()
