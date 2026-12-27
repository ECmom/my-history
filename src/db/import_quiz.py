import os
import re
import json
import urllib.request
from dotenv import load_dotenv
from supabase import create_client
from pypdf import PdfReader
import sqlite3
from pathlib import Path

# .env 환경변수 불러오기
load_dotenv()

# Supabase 연결 정보
url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

# Supabase 클라이언트 생성
client = create_client(url, key)

# 기출문제 테이블 조회
result = client.table("quiz_questions").select("*").limit(1).execute()

print("Supabase 연결 성공!")
print(result.data)

# 81회 심화 정답표 경로
pdf_path = r"D:\자동화시스템\git\한국사문제지\81회 심화_정답표.pdf"

# PDF 읽기
reader = PdfReader(pdf_path)

# 첫 페이지의 텍스트 추출
text = reader.pages[0].extract_text()

# 결과 출력
#print(text[:300])
matches = re.findall(
    r'([0-9]+)\s*([①②③④⑤])\s*([123])',
    text
)
# 동그라미 숫자를 일반 숫자로 변환
answer_map = {
    "①": 1,
    "②": 2,
    "③": 3,
    "④": 4,
    "⑤": 5
}

# 정답을 저장할 빈 딕셔너리 생성
answers = {}

# 문항번호, 정답, 배점을 반복해서 저장
for number, answer, score in matches:
    answers[int(number)] = {
        "answer": answer_map[answer],
        "score": int(score)
    }

# 전체 배점 계산
total_score = sum(item["score"] for item in answers.values())

# 결과 출력
print("전체 문항 수:", len(answers))
print("전체 배점:", total_score)
print("1번 문제:", answers[1])
print("50번 문제:", answers[50])
# 81회 심화 문제지 경로
question_path = r"D:\자동화시스템\git\한국사문제지\81회 한국사_문제지(심화).pdf"

# 문제지 PDF 읽기
question_reader = PdfReader(question_path)

# 전체 페이지 수 확인
print("문제지 전체 페이지 수:", len(question_reader.pages))

# 첫 번째 페이지의 텍스트 추출
question_text = question_reader.pages[0].extract_text()

# 전체 문항번호를 저장할 리스트
question_numbers = []

# 문항번호를 찾아내는 함수
def collect_number(text, cm, tm, font, size):
    if re.fullmatch(r'[0-9]{1,2}\.', text.strip()):
        number = int(text.strip()[:-1])
        question_numbers.append(number)

# 전체 페이지 반복해서 읽기
for page in question_reader.pages:
    page.extract_text(visitor_text=collect_number)

# 문항번호 오름차순 정렬
question_numbers.sort()

# 결과 출력
print("추출된 문항번호:", question_numbers)
print("전체 문제 수:", len(question_numbers))

# 1번부터 50번까지 정상 추출 여부 확인
if question_numbers == list(range(1, 51)):
    print("문항번호 추출 성공!")
else:
    print("문항번호 확인 필요")
# 전체 기출문제를 저장할 딕셔너리
questions = {}

# PDF 전체 페이지 반복
for page in question_reader.pages:
    parts = []

    # 글자와 좌표 수집
    def collect_text(text, cm, tm, font, size):
        x, y = tm[4], tm[5]
        line = " ".join(text.split())

        if line and y > 55:
            parts.append((x, y, line))

    page.extract_text(visitor_text=collect_text)

    # 왼쪽과 오른쪽 영역 구분
    for left, right in [(0, 365), (365, 729)]:
        column = []
        starts = []

        # 문항번호와 일반 글자 구분
        for x, y, line in parts:
            if left <= x < right:
                if re.fullmatch(r"\d{1,2}\.", line):
                    starts.append((y + 10, int(line[:-1])))
                else:
                    column.append((y, x, line))

        # 위에서 아래로 정렬
        column.sort(key=lambda row: (-row[0], row[1]))
        bottom = 55

        # 문항별 내용 분리
        for top, number in sorted(starts):
            lines = []

            for y, x, line in column:
                if bottom < y <= top:
                    lines.append(line)

            questions[number] = "\n".join(lines)
            bottom = top

# 전체 추출 결과 확인
print("분리된 문항 수:", len(questions))
print("번호와 정답표 일치:", questions.keys() == answers.keys())

# 50번 문제 확인
print("===== 50번 문제 =====")
print(questions.get(50, "50번 추출 실패"))
print("정답:", answers[50]["answer"])
print("배점:", answers[50]["score"])
# 문제와 정답을 합쳐서 저장할 리스트
quiz_list = []

# 문항번호 일치 여부 확인
if questions.keys() != answers.keys():
    raise ValueError("문제와 정답의 문항번호가 일치하지 않습니다.")

# 문항번호 순서대로 반복
for number in sorted(questions.keys()):

    # 하나의 문제 정보 만들기
    quiz = {
        "exam_year": 2026,
        "exam_round": 81,
        "exam_level": "심화",
        "question_no": number,
        "question_text": questions[number],
        "answer": answers[number]["answer"],
        "score": answers[number]["score"]
    }

    # 리스트에 추가
    quiz_list.append(quiz)

# 결과 확인
print("===== 문제와 정답 통합 결과 =====")
print("전체 문항 수:", len(quiz_list))
print("첫 번째 문항:", quiz_list[0]["question_no"])
print("첫 번째 정답:", quiz_list[0]["answer"])
print("마지막 문항:", quiz_list[-1]["question_no"])
print("마지막 정답:", quiz_list[-1]["answer"])
# 문제와 보기를 분리하는 함수
def split_choices(question_text):

    # 보기 번호 추출
    markers = re.findall(r'[①②③④⑤]', question_text)

    # 보기 번호가 정상적인지 확인
    if markers != ["①", "②", "③", "④", "⑤"]:
        return None

    # 보기 번호를 기준으로 문자열 분리
    parts = re.split(r'[①②③④⑤]', question_text)

    # 문제와 보기의 공백 제거
    parts = [" ".join(part.split()) for part in parts]

    # 빈 보기가 존재하는지 확인
    if not all(parts):
        return None

    # 문제와 보기를 딕셔너리로 반환
    return {
        "question_text": parts[0],
        "choice_1": parts[1],
        "choice_2": parts[2],
        "choice_3": parts[3],
        "choice_4": parts[4],
        "choice_5": parts[5]
    }
# 한국사 학습 DB에서 관련 자료 검색
def search_history(keyword):

    # 프로젝트 최상위 폴더 찾기
    base_dir = Path(__file__).resolve().parents[2]

    # 데이터베이스 경로 설정
    db_path = base_dir / "history.db"

    # 데이터베이스 연결
    conn = sqlite3.connect(
        db_path.as_uri() + "?mode=ro",
        uri=True
    )

    try:
        cursor = conn.cursor()

        # 학습 자료 검색
        sql = """
        SELECT era, title, summary
        FROM history_items
        WHERE title LIKE ?
           OR summary LIKE ?
        """

        cursor.execute(
            sql,
            (f"%{keyword}%", f"%{keyword}%")
        )

        results = cursor.fetchall()

        return results

    finally:
        conn.close()
# Ollama를 활용한 한국사 기출문제 자동 분류
def classify_quiz(quiz):

    # 정답에 해당하는 보기 가져오기
    correct = quiz["choice_" + str(quiz["answer"])]

        # AI에게 전달할 개선된 프롬프트
    prompt = f"""
너는 한국사능력검정시험 기출문제 분석 전문가야.
문제의 지문과 정답에 근거하여 역사적 시대와 주제를 분류해.

[시대 분류 기준]
1. 선사·고조선: 구석기, 신석기, 청동기, 철기, 고조선,
   부여, 고구려 초기, 옥저, 동예, 삼한
2. 삼국: 고구려, 백제, 신라, 가야, 삼국 통일 과정
3. 통일신라·발해: 통일신라, 발해, 남북국 시대
4. 고려: 고려 건국부터 고려 멸망까지
5. 조선: 조선 건국부터 흥선대원군 집권기까지
6. 근대: 개항부터 대한제국, 일제강점기, 광복까지
7. 현대: 광복 이후부터 현재까지

[주제 분류 기준]
정치: 왕, 전쟁, 외교, 통치 제도, 정치 사건
경제: 토지 제도, 조세, 상업, 무역, 농업
사회: 신분 제도, 생활 모습, 풍습, 사회 운동
문화: 종교, 사상, 예술, 건축, 교육, 과학 기술

[반드시 지켜야 할 규칙]
- 시대는 지정된 7개 명칭 중 하나만 사용해.
- 주제는 정치, 경제, 사회, 문화 중 하나만 사용해.
- 키워드는 구체적인 인물, 사건, 제도, 유물 명칭을 사용해.
- 왕, 나라, 시대처럼 포괄적인 단어는 키워드로 사용하지 마.
- 문제에 등장하는 역사적 단서를 종합해서 판단해.
- 판단할 근거가 부족하면 해당 항목에 확인필요라고 작성해.
[올바른 분류 예시]

예시 1
문제: 고인돌과 비파형 동검이 사용된 시대의 특징은?
정답: 계급이 발생하고 군장이 등장하였다.
시대: 선사·고조선
주제: 사회
키워드: 청동기 시대

예시 2
문제: 고구려의 수도를 평양으로 옮긴 왕은?
정답: 장수왕
시대: 삼국
주제: 정치
키워드: 장수왕

예시 3
문제: 신문왕이 관리에게 지급한 토지는?
정답: 관료전
시대: 통일신라·발해
주제: 경제
키워드: 관료전

예시 4
문제: 몽골의 침입을 극복하기 위해 제작한 문화유산은?
정답: 팔만대장경
시대: 고려
주제: 문화
키워드: 팔만대장경

예시 5
문제: 공납의 폐단을 개선하기 위해 시행한 제도는?
정답: 대동법
시대: 조선
주제: 경제
키워드: 대동법

예시 6
문제: 1919년에 일어난 전국적인 독립운동은?
정답: 3·1 운동
시대: 근대
주제: 정치
키워드: 3·1 운동

예시 7
문제: 1960년 이승만 대통령의 하야를 이끌어낸 사건은?
정답: 4·19 혁명
시대: 현대
주제: 정치
키워드: 4·19 혁명

위 예시의 분류 방식을 참고하여 아래 문제를 독립적으로 분석해.
예시의 정답이나 키워드를 그대로 복사하지 마.

[문제]
{quiz["question_text"]}

[정답]
{correct}

[출력 형식]
다른 설명 없이 반드시 JSON 형식으로만 응답해.

{{
    "era": "시대",
    "topic": "주제",
    "keyword": "핵심 키워드",
    "reason": "판단 근거 한 문장"
}}
"""

    # Ollama에 전달할 데이터
    data = {
        "model": "gemma2:2b",
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0
        }
    }

    # Ollama API 주소
    url = "http://127.0.0.1:11434/api/generate"

    # API 요청 생성
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    # AI 응답 받기
    with urllib.request.urlopen(req, timeout=90) as response:
        result = json.load(response)

    # JSON 문자열을 딕셔너리로 변환
    classification = json.loads(result["response"])

    # 분류 명칭 통일
    if classification.get("era") == "선사":
        classification["era"] = "선사·고조선"

    return classification

# 보기 분리 결과를 관리하는 함수
def main():

    success_list = []
    check_list = []

    for quiz in quiz_list:

        result = split_choices(quiz["question_text"])

        # 분리되지 않은 문제는 별도로 관리
        if result is None:
            check_list.append(quiz["question_no"])
            continue

        # 기존 문제 정보를 복사하여 보기 추가
        new_quiz = quiz.copy()
        new_quiz.update(result)

        success_list.append(new_quiz)

    # 전체 결과 출력
    print("===== 보기 분리 결과 =====")
    print("전체 문항 수:", len(quiz_list))
    print("분리 성공:", len(success_list))
    print("확인 필요:", check_list)

    # 첫 번째 성공 문항 확인
    if success_list:
        first = success_list[0]

        print("===== 첫 번째 문항 확인 =====")
        print("문항번호:", first["question_no"])
        print("보기1:", first["choice_1"])
        print("보기2:", first["choice_2"])
        print("보기3:", first["choice_3"])
        print("보기4:", first["choice_4"])
        print("보기5:", first["choice_5"])
        print("정답:", first["answer"])
        print("배점:", first["score"])
                # AI 자동 분류 실행
        print("===== AI 자동 분류 시작 =====")

        for quiz in success_list[:5]:

            print("문항번호:", quiz["question_no"])

            ai_result = classify_quiz(quiz)

            print("시대:", ai_result.get("era"))
            print("주제:", ai_result.get("topic"))
            print("키워드:", ai_result.get("keyword"))
            print("판단 근거:", ai_result.get("reason"))
            print("--------------------------")

        print("===== AI 자동 분류 완료 =====")

    return success_list, check_list


# 프로그램 실행
if __name__ == "__main__":

    print("===== 한국사 DB 검색 시작 =====")

    # 검색할 키워드 설정
    keyword = ""

    # 검색 함수 호출
    results = search_history(keyword)

    # 검색 결과 개수 출력
    print("검색어:", keyword)
    print("검색 결과:", len(results), "건")

    # 검색 결과 출력
    for row in results:
        print("--------------------------")
        print("시대:", row[0])
        print("제목:", row[1])
        print("내용:", row[2])

    print("===== 한국사 DB 검색 완료 =====")

    # AI 자동 분류는 잠시 중단
    # success_list, check_list = main()