from openai import OpenAI
from src.db.supabase_db import get_client

client = OpenAI()
db = get_client()


def search_vector(question):

    # 질문을 벡터로 변환
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=question
    )

    embedding = response.data[0].embedding

    # Supabase 유사도 검색 함수 호출
    result = db.rpc(
        "match_history",
        {
            "query_embedding": embedding,
            "match_count": 10
        }
    ).execute()

    return result.data


if __name__ == "__main__":

    question = "신라와 고구려 신라는 고구려를 배신하고 명나라를 섬긴건가?"

    print("질문:", question)
    print("===== 벡터 유사도 검색 시작 =====")

    results = search_vector(question)

    for item in results:
        print("시대:", item["era"])
        print("제목:", item["title"])
        print("설명:", item["summary"])
        print("유사도:", round(item["similarity"], 4))
        print("----------------------")

    print("===== 검색 완료 =====")
    