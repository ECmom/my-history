import os
from dotenv import load_dotenv
from supabase import create_client

# 환경변수 불러오기
load_dotenv()


# Supabase 연결 함수
def get_client():

    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")

    if not url or not key:
        raise ValueError("Supabase 환경변수를 확인하세요.")

    return create_client(url, key)


# 한국사 지식 데이터 조회 함수
def read_history():

    client = get_client()

    result = (
        client.table("history_items")
        .select("*")
        .limit(5)
        .execute()
    )

    return result.data

# 한국사 지식 데이터 저장 함수
def create_history(era, country, category, title,
                   summary, content, keyword,
                   source_name, source_id, source_url):

    # Supabase 연결
    client = get_client()

    # 저장할 데이터를 딕셔너리로 구성
    record = {
        "era": era,
        "country": country,
        "category": category,
        "title": title,
        "summary": summary,
        "content": content,
        "keyword": keyword,
        "source_name": source_name,
        "source_id": source_id,
        "source_url": source_url
    }

    # Supabase 테이블에 데이터 저장
    result = (
        client.table("history_items")
        .insert(record)
        .execute()
    )

    return result.data

# 한국사 지식 데이터 검색
def search_history(keyword):

    client = get_client()

    results = []

    # 제목, 설명, 내용 순서로 검색
    for column in ["title", "summary", "content"]:

        result = (
            client.table("history_items")
            .select("*")
            .ilike(column, f"%{keyword}%")
            .order("id")
            .limit(3)
            .execute()
        )

        # 중복 자료 제외
        for item in result.data:
            if item not in results:
                results.append(item)

        # 참고자료 3건 확보 시 종료
        if len(results) >= 3:
            break

    return results[:3]

# 한국사 자료 중복 확인 함수
def check_history_exists(source_name, source_id):

    # Supabase 연결
    client = get_client()

    # 출처와 고유번호가 같은 자료 검색
    result = (
        client.table("history_items")
        .select("id")
        .eq("source_name", source_name)
        .eq("source_id", source_id)
        .limit(1)
        .execute()
    )

    # 자료가 존재하면 True 반환
    if result.data:
        return True

    # 자료가 없으면 False 반환
    return False
# 실행 관리 함수
def main():

    print("===== 한국사 자료 중복 확인 시작 =====")

    source_name = "한국민족문화대백과사전"

    # 이미 저장된 자료 확인
    result1 = check_history_exists(
        source_name,
        "E0067199"
    )

    # 아직 저장하지 않은 자료 확인
    result2 = check_history_exists(
        source_name,
        "E0055013"
    )

    print("성주 세종대왕자 태실:", result1)
    print("진흥왕:", result2)

    print("===== 중복 확인 완료 =====")


# 프로그램 실행
if __name__ == "__main__":
    main()