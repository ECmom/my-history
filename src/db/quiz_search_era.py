"""25-2. 81회 심화의 지문과 정답 보기에서 검색 후보를 비교합니다."""
import re
from collections import Counter
from src.db.quiz_search import compact, find_titles, get_client


def clues(text):
    # 조사 한 개를 떼고 세 글자 이상인 단어를 남깁니다.
    result = set()
    for word in re.findall(r"[가-힣]{3,}", text or ""):
        word = re.sub(r"(에서는|으로|에서|에게|까지|부터|에|의|을|를|은|는|이|가|과|와|로|도)$", "", word)
        if len(word) >= 3 and not word.endswith(("다", "한", "된", "떤", "시오")):
            result.add(word)
    return result


# 25-3. 회차별 분류 기준에 맞춰 시대를 묶습니다.
def era_groups(label):
    groups = set()
    for part in (label or "").split("|"):
        part = part.strip()
        if part.startswith(("선사", "고대/초기국가", "고조선")):
            groups.add("선사·고조선")
        elif part.startswith(("고대/남북국", "통일신라", "발해")):
            groups.add("통일신라·발해")
        elif part.startswith(("고대/삼국", "삼국")):
            groups.add("삼국")
        else:
            for era in ["고려", "조선", "근대", "현대"]:
                if part.startswith(era):
                    groups.add(era)
    return groups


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
    totals = [0, 0, 0]
    filtered = 0
    matched = 0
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
        first = 0 if hits else min(candidates)[0] if candidates else 3
        # 추가 후보에서 흔한 서술 표현을 제외한 결과도 비교합니다.
        endings = ("하여", "하며", "하고", "하게", "하기", "되어", "되지", "우며", "으로", "에게", "적인", "들", "게", "고", "적인데")
        kept = []
        for stage, _, title, words, index in candidates:
            useful = [w for w in words if not w.endswith(endings)]
            if len(useful) >= 2 or any(len(w) >= 4 for w in useful):
                kept.append((stage, title, useful, index))
        if hits or kept:
            filtered += 1
        # 동일 제목이라도 각각의 자료에 기록된 시대를 확인합니다.
        indices = {i for i, doc in enumerate(docs) if doc[0] in hits}
        indices.update(item[3] for item in kept)
        same, unknown, other = [], [], []
        for i in sorted(indices):
            title, _, _, groups = docs[i]
            if not groups or not era_groups(eras[n]):
                unknown.append(title)
            elif groups & era_groups(eras[n]):
                same.append(title)
            else:
                other.append(title)
        if same:
            matched += 1
        if indices:
            print(n, eras[n], "같은 시대", same[:4], "시대 미확인", unknown[:2], "다른 시대", other[:3])
        for i in range(first, 3):
            totals[i] += 1

    print("===== 검색 후보가 있는 문항 수 =====")
    for name, count in zip(["제목", "제목+요약", "제목+요약+본문"], totals):
        print(name, count, "/", len(inputs))
    print("표현 필터 적용 후", filtered, "/", len(inputs))
    print("필터 적용 후 미발견", len(inputs) - filtered)
    print("같은 시대 후보가 있는 문항", matched, "/", len(inputs))
    print("후보 발견은 정답이나 근거의 정확성을 보장하지 않습니다.")


if __name__ == "__main__":
    compare()
