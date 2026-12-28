import json
import urllib.request
import urllib.error

from src.db.supabase_db import search_history
import os
from openai import OpenAI


# OpenAI GPT 답변 생성 함수
def ask_gpt(prompt, json_mode=False):
    # 환경변수에서 인증키 불러오기
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        return "OpenAI 인증키를 확인하세요."

    # OpenAI 연결
    client = OpenAI(api_key=api_key)

    # 사용할 모델 설정
    model = os.getenv("OPENAI_MODEL") or "gpt-4.1-mini"

    # GPT에 질문 전달
    response = client.responses.create(
        model=model,
        input=prompt,
        text={
            "format": {
                "type": "json_object" if json_mode else "text"
            }
        },
        max_output_tokens=800,
        store=False
    )
    # 답변 반환
    return response.output_text

# Supabase 기반 RAG 답변 생성 함수
def ask_llm(question, keyword, choice=None):

     # 1. Retrieval - 참고 자료 검색
    if keyword:
        print("키워드 기반 RAG 검색")
        results = search_history(keyword)

    else:
        from src.api.vector_search import search_vector

        print("벡터 기반 RAG 검색")
        results = search_vector(question)[:3]

    print("검색 결과:", len(results), "건")

    if not results:
        print("관련 자료가 없습니다.")
        return None

    # 2. Augmentation - 참고 자료 구성
    context = ""

    for item in results[:3]:

        content = item.get("content") or ""

        context += f"시대: {item.get('era')}\n"
        context += f"제목: {item.get('title')}\n"
        context += f"설명: {item.get('summary')}\n"
        context += f"본문: {content[:2000]}\n\n"

    # AI에게 전달할 프롬프트
    prompt = f"""
너는 한국사능력검정시험 전문 AI 튜터야.

[최우선 규칙]
반드시 아래 참고 자료에 근거하여 답변해.
자료에 없는 역사적 사실을 만들어내지 마.

[역사적 사실 검증 규칙]
1. 연도와 사건을 정확하게 연결해.
2. 인물과 국가를 혼동하지 마.
3. 영토의 일부를 차지한 것과 국가 전체를 정복한 것을 구분해.
4. 상류와 하류, 동서남북을 정확하게 구분해.
5. 답변하기 전에 참고 자료와 일치하는지 확인해.
6. 근거가 부족하면 '참고 자료가 부족합니다'라고 답해.
7. 출발지와 도착지, 이전 장소와 이후 장소를 구분해.
8. 사건의 원인, 전개 과정, 결과를 정확히 구분해.
9. 참고 자료에 등장하는 사건의 핵심 인물과 역할을 빠뜨리지 마.
10. 항쟁이나 전쟁은 주요 인물, 연도, 장소를 중심으로 설명해.
11. 역사적 의의는 참고 자료에서 확인할 수 있는 범위로 설명해.
12. 핵심 개념, 시험 대비 포인트, 키워드 사이에 모순이 없는지 점검해.

[답변 작성 규칙]
1. 초보자가 이해하기 쉬운 한국어를 사용해.
2. 전체 답변은 500자 이내로 작성해.
3. 같은 내용을 반복하지 마.
4. 핵심 키워드는 중복 없이 최대 5개만 작성해.
5. 아래의 답변 형식을 반드시 지켜.

[답변 형식]

■ 핵심 개념
두 문장 이내로 설명해.

■ 주요 업적 및 역사적 사실
중요한 사건을 연도순으로 최대 5개 설명해.

■ 시험 대비 포인트
시험에서 주의할 내용을 두 문장 이내로 설명해.

■ 핵심 키워드
최대 5개를 쉼표로 구분하여 작성해.

[올바른 역사적 사실 분석 예시]

예시 1
참고 자료:
가국은 100년에 강의 상류를 차지하고
나국은 강의 하류를 차지하였다.
103년에 가국이 나국의 하류 지역을 빼앗았다.

올바른 답변:
- 100년: 가국은 상류, 나국은 하류 차지
- 103년: 가국은 하류까지 차지

잘못된 답변:
- 100년에 가국이 하류를 차지하였다.

예시 2
참고 자료:
가국은 200년에 다국과 동맹을 체결하였다.
201년에 나국을 공격하여 일부 영토를 차지하였다.

올바른 답변:
- 200년: 다국과 동맹 체결
- 201년: 나국의 일부 영토 확보

잘못된 답변:
- 200년에 나국을 정복하였다.

위 예시는 가상의 국가를 이용한 분석 방법이다.
예시의 내용은 실제 답변에 포함하지 마라.
아래 참고 자료만 이용하여 답변하라.

[참고 자료]
{context}

[학생의 질문]
{question}
"""

    # 3. Generation - LLM 답변 생성
    if choice is None:
        print("===== AI 모델 선택 =====")
        print("1. Ollama (로컬 AI)")
        print("2. OpenAI GPT")

        choice = input("모델 번호를 선택하세요: ").strip()    

    if choice == "2":
        print("GPT가 답변을 생성하고 있습니다.")

        answer = ask_gpt(prompt)

        return {
            "answer": answer,
            "sources": results[:3]
        }

    if choice != "1":
        print("1번 또는 2번을 선택하세요.")
        return None

    print("Ollama 모델을 실행합니다.")    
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

    print("AI가 답변을 생성하고 있습니다.")

    with urllib.request.urlopen(req, timeout=120) as response:
        result = json.load(response)

    # 답변과 참고 자료 반환
    return {
        "answer": result["response"],
        "sources": results[:3]
    }


# 실행 관리 함수
def main():

    print("===== 모두의 한국사 AI 튜터 =====")

    question = input("한국사 질문을 입력하세요: ").strip()
    keyword = input("검색할 핵심 키워드를 입력하세요: ").strip()    
    print("학생 질문:", question)

    try:
        result = ask_llm(question, keyword)

        if result is None:
            return

        print("\n===== AI 선생님의 답변 =====")
        print(result["answer"])

        print("\n===== 참고 자료 =====")

        for item in result["sources"]:
            print("출처:", item.get("source_name"))
            print("제목:", item.get("title"))
            print("원문:", item.get("source_url"))

    except urllib.error.URLError as e:
        print("Ollama 연결 오류:", e.reason)

    except TimeoutError:
        print("AI 응답 시간이 초과되었습니다.")


# 프로그램 실행
if __name__ == "__main__":
    main()
