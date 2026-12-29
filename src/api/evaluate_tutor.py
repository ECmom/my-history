from src.api.evaluation_cases import evaluation_cases

# 평가 기준 확인
for case in evaluation_cases:

    print("===== AI 튜터 평가 기준 =====")
    print("문항번호:", case["id"])
    print("질문:", case["question"])
    print("필수 키워드:", case["required_terms"])
    print("필수 참고 자료:", case["required_sources"])
    print("평가 항목 수:", len(case["required_terms"]))
    # 답변 자동 평가 함수
def evaluate_answer(answer, required_terms):

    matched = []
    missing = []

    for term in required_terms:

        if term in answer:
            matched.append(term)
        else:
            missing.append(term)

    score = len(matched) / len(required_terms) * 100

    return matched, missing, round(score, 2)


# 실제 GPT 답변 일부
answer = """
1232년 최우가 몽골 저항을 위해 수도를 강화도로 옮김.
1259년 몽골과 강화 체결.
1270년 고려 정부가 개경 환도를 결정하자
삼별초가 강화도, 진도, 제주도에서 항쟁.
1273년 여몽 연합군에 의해 삼별초 진압.
"""

# 자동 평가 실행
case = evaluation_cases[0]

matched, missing, score = evaluate_answer(
    answer,
    case["required_terms"]
)

print("\n===== AI 답변 자동 평가 =====")
print("포함된 키워드:", matched)
print("누락된 키워드:", missing)
print("키워드 포함률:", score, "%")
# 문항별 연도와 사건 검증
def check_events(text, events):

    correct = 0

    for year, event in events.items():

        found = False

        for sentence in text.split("."):

            if year + "년" in sentence and event in sentence:
                found = True
                break

        if found:
            print(year, event, "함께 등장")
            correct += 1
        else:
            print(year, event, "확인 필요")

    accuracy = correct / len(events) * 100

    print("전체 평가 항목:", len(events))
    print("일치 항목:", correct)
    print("연도·사건 일치율:", round(accuracy, 2), "%")

    return round(accuracy, 2)
# 정상 답변 평가
print("\n===== 정상 답변 검증 =====")
check_events(answer, case["events"])

# 오류 답변 평가
wrong_answer = """
1259년 최우가 강화도로 수도를 옮겼다.
1232년 몽골과 강화 체결.
1270년 개경 환도.
1273년 삼별초 진압.
"""

print("\n===== 오류 답변 검증 =====")
check_events(wrong_answer, case["events"])

matched, missing, score = evaluate_answer(
    wrong_answer,
    case["required_terms"]
)

print("키워드 포함률:", score, "%")
# 참고 자료 검색 평가 함수
def evaluate_sources(sources, required_sources):

    matched = []

    for source in required_sources:
        if source in sources:
            matched.append(source)

    recall = len(matched) / len(required_sources) * 100

    print("필수 참고 자료:", required_sources)
    print("실제 참고 자료:", sources)
    print("일치 자료:", matched)
    print("참고 자료 재현율:", round(recall, 2), "%")

    return round(recall, 2)


# 개선 전 검색 결과
before_sources = [
    "원고려기사",
    "참치",
    "김취려"
]

# 개선 후 검색 결과
after_sources = [
    "삼별초",
    "고려와 몽골의 강화",
    "저고여 피살사건"
]

print("\n===== 개선 전 검색 평가 =====")

evaluate_sources(
    before_sources,
    case["required_sources"]
)

print("\n===== 개선 후 검색 평가 =====")

evaluate_sources(
    after_sources,
    case["required_sources"]
)
def run_evaluation(cases):
    import json
    from src.api.llm_api import ask_llm

    results = []
    for case in cases:
        print("\n실제 평가 문항", case["id"])
        result = ask_llm(case["question"], case["keyword"], choice="2")
        if not result or not result["answer"].strip():
            raise RuntimeError("답변이 없어 평가를 중지합니다.")
        answer = result["answer"]
        if answer == "OpenAI 인증키를 확인하세요.":
            raise RuntimeError(answer)

        sources = [item["title"] for item in result["sources"][:3]]
        _, missing, score = evaluate_answer(answer, case["required_terms"])
        print("키워드 포함률:", score, "%")

        results.append({
            "id": case["id"],
            "question": case["question"],
            "answer": answer,
            "sources": sources,
            "missing": missing,
            "keyword_pct": score,
            "event_pct": check_events(answer, case["events"]),
            "recall_at_3_pct": evaluate_sources(sources, case["required_sources"])
        })

        with open("tutor_gpt_results.json", "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--gpt"]:
        run_evaluation(evaluation_cases)
