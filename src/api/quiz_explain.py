from src.db.supabase_db import get_client


# 기출문제 조회
def get_question(exam_round, exam_level, question_no):

    client = get_client()

    result = (
        client.table("quiz_questions")
        .select("*")
        .eq("exam_round", exam_round)
        .eq("exam_level", exam_level)
        .eq("question_no", question_no)
        .execute()
    )

    if result.data:
        return result.data[0]

    return None


# 핵심 단서 추출 함수
def extract_keywords(text):

    keywords = [
        "조개더미", "농경", "정착",
        "빗살무늬 토기", "동굴", "막집",
        "뗀석기", "간석기", "고인돌"
    ]

    result = []

    for word in keywords:
        if word in text:
            result.append(word)

    return result


# 역사 참고 자료 검색 함수
def search_evidence(column, keywords):

    client = get_client()

    query = (
        client.table("history_items")
        .select("title, summary, content")
    )

    for word in keywords:
        query = query.ilike(column, f"%{word}%")

    result = query.limit(5).execute()

    return result.data

# AI 참고 자료 구성 함수
def build_context(results):

    context = ""

    for item in results:

        title = item["title"]
        summary = item["summary"] or ""
        content = item["content"] or ""

        context += f"제목: {title}\n"
        context += f"설명: {summary}\n"
        context += f"본문: {content[:500]}\n"
        context += "--------------------\n"

    return context
# 근거 자료 검색 테스트
if __name__ == "__main__":

    question = get_question(81, "심화", 1)

    if question:

        answer = question["answer"]
        selected = 3

        correct_text = question[f"choice_{answer}"]
        wrong_text = question[f"choice_{selected}"]

        correct_keywords = extract_keywords(correct_text)
        wrong_keywords = extract_keywords(wrong_text)

        # 띄어쓰기 통일
        correct_keywords = [
            word.replace(" ", "")
            for word in correct_keywords
        ]

        print("===== 문제 근거 검색 =====")

        result = search_evidence(
            "summary", ["농경", "정주"]
        )

        for item in result:
            print(item["title"])

        print("===== 정답 근거 검색 =====")

        if correct_keywords:
            result = search_evidence(
                "title", correct_keywords
            )

            for item in result:
                print(item["title"])

        print("===== 오답 근거 검색 =====")

        if wrong_keywords:
            result = search_evidence(
                "content", wrong_keywords
            )

            for item in result:
                print(item["title"])
                print("===== AI 참고 자료 구성 =====")

        question_data = search_evidence(
            "summary", ["농경", "정주"]
        )

        correct_data = search_evidence(
            "title", correct_keywords
        ) if correct_keywords else []

        wrong_data = search_evidence(
            "content", wrong_keywords
        ) if wrong_keywords else []

        context = build_context(
            question_data + correct_data + wrong_data
        )

        print(context)
        # Python에서 정답과 오답 고정
        print("===== 기출문제 정답 확인 =====")

        print("■ 공식 정답")
        print(f"{answer}번: {correct_text}")

        print("■ 내가 선택한 오답")
        print(f"{selected}번: {wrong_text}")

        # AI 전용 해설 프롬프트
        prompt = f"""
너는 한국사 전문 선생님이다.

[문제의 핵심 근거]
{build_context(question_data)}

[정답의 역사적 근거]
{build_context(correct_data)}

[오답의 역사적 근거]
{build_context(wrong_data)}

[기출문제]
{question["question_text"]}

[정답 내용]
{correct_text}

[학생이 선택한 오답 내용]
{wrong_text}

[작성 규칙]
1. 정답과 오답 번호를 출력하지 마라.
2. 정답을 새로 판단하지 마라.
3. 제공된 역사적 근거만 활용하라.
4. 두 보기의 시대적 차이를 설명하라.
5. 관련 없는 내용을 추가하지 마라.
6. 각 항목은 두 문장 이내로 작성하라.
7. 근거가 부족하면 부족하다고 밝혀라.

[답변 형식]

■ 출제 의도

■ 정답의 역사적 근거

■ 선택한 보기가 틀린 이유

■ 핵심 암기사항
"""

        import json
        import urllib.request

        print("===== AI 근거 해설 생성 시작 =====")

        data = {
            "model": "gemma2:2b",
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.1
            }
        }

        url = "http://127.0.0.1:11434/api/generate"

        req = urllib.request.Request(
            url,
            data=json.dumps(data).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )

        with urllib.request.urlopen(req, timeout=180) as response:
            result = json.load(response)

        print("===== AI 근거 해설 =====")
        print(result["response"])
        # GPT 해설 비교 실험
        from src.api.llm_api import ask_gpt

        print("===== GPT 근거 해설 생성 시작 =====")

        gpt_answer = ask_gpt(prompt)

        print("===== GPT 근거 해설 =====")
        print(gpt_answer)