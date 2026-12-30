from src.db.supabase_db import get_client
import sqlite3
import json
import urllib.request
import os
import urllib.parse
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles



from fastapi import Query



# FastAPI 앱 생성 (반드시 @app.post 등보다 위에 있어야 합니다)
app = FastAPI(title="모두의 한국사 API")

from src.db.database import DB_PATH, BASE_DIR, get_connection
from src.model.schemas import StudyNoteCreate as NoteRequest, AskRequest, ExamScheduleRequest
from src.api.llm_api import ask_llm as ask_history
from contextlib import closing
import re

# 원본 시험지는 로컬에서 준비된 경우에만 제공한다.
PAGES = BASE_DIR / "quiz_data" / "paper_pages"

@app.get("/paper-data")
def get_paper_data():
    papers = json.loads((BASE_DIR / "quiz_data" / "papers.json").read_text(encoding="utf-8"))
    return {code: rows for code, rows in papers.items()
            if all((PAGES / f"{code}-{page:02}.jpg").is_file() for page in range(1, 13))}


@app.get("/paper-page/{filename}")
def get_paper_page(filename: str):
    from fastapi import HTTPException
    if not re.fullmatch(r"[0-9]{2}[ab]-(0[1-9]|1[0-2])\.jpg", filename) or not (PAGES / filename).is_file():
        raise HTTPException(status_code=404)
    return FileResponse(PAGES / filename)


@app.get("/study-trends")
def study_trends():
    return FileResponse(BASE_DIR / "src" / "db" / "study_trends.json")


@app.get("/items")
def get_items(era: str = Query(default="")):
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    try:
        rows = cur.execute(
            "SELECT * FROM history_items WHERE (? = '' OR era = ?) ORDER BY id",
            (era, era)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@app.get("/notes")
def get_notes(item_id: int):
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    try:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL,
                note_content TEXT NOT NULL
            )
            """
        )
        rows = cur.execute(
            "SELECT id,item_id,note_content FROM notes WHERE item_id = ? UNION ALL SELECT id,item_id,note_content FROM study_notes WHERE item_id = ? ORDER BY id DESC", (item_id,item_id)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@app.post("/notes")
def create_note(req: NoteRequest):
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    try:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL,
                note_content TEXT NOT NULL
            )
            """
        )
        cur.execute(
            "INSERT INTO notes (item_id, note_content) VALUES (?, ?)",
            (req.item_id, req.note_content),
        )
        conn.commit()
        return {"status": "ok"}
    finally:
        conn.close()

@app.get("/")
def root():
    return FileResponse(BASE_DIR / "src" / "app" / "index.html")


from uuid import uuid4
from fastapi import Request
from starlette.middleware.sessions import SessionMiddleware
from src.db.chat_store import save_chat

# 브라우저에는 서명한 세션 ID만 저장합니다.
app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ["SESSION_SECRET"],
    session_cookie="history_session",
    max_age=None,
    same_site="lax",
    https_only=os.getenv("RENDER") == "true"
)


@app.post("/ask")
def ask_llm(req: AskRequest, request: Request):
    if "session_id" not in request.session:
        request.session["session_id"] = str(uuid4())

     # 현재 질문
    question = req.question

    # 연속 질문 여부 확인
    follow_words = ("그럼", "그러면", "그가", "그는",
                    "그들의", "그것은", "그 이후", "이어서")

    if question.strip().startswith(follow_words):

        # 동일 세션의 직전 대화 조회
        history = get_chat_history(
            request.session["session_id"],
            limit=1
        )

        if history:
            previous = history[0]

            question = f"""
이전 질문: {previous["question"]}

현재 질문: {req.question}

이전 질문은 현재 질문의 대상을 파악하는 데만 활용해.
현재 질문에 답변해.
"""

    # AI 튜터 실행
    # DB 기반 Few-shot 예시 불러오기
    from src.db.chat_store import get_few_shot_examples

    examples = ""

    try:
        good_answers = get_few_shot_examples(
            request.session["session_id"]
        )

        for item in good_answers:
            examples += f"질문: {item['question']}\n"
            examples += f"모범 답변: {item['answer']}\n\n"

        print("Few-shot 적용 건수:", len(good_answers))

    except Exception as error:
        print("Few-shot 조회 실패:", type(error).__name__)

    # AI 튜터 실행
    result = ask_history(
        question,
        req.keyword,
        req.choice,
        examples
    )   
    
    if result is None:
        return {
            "answer": "관련 참고자료가 없습니다. 다른 키워드로 검색해주세요.",
            "sources": [],
            "saved": False
        }

    answer = result["answer"]
    sources = [item["title"] for item in result["sources"]]
    if req.choice == "2":
        provider = "OpenAI"
        model = os.getenv("OPENAI_MODEL") or "gpt-4.1-mini"
    else:
        provider = "Ollama"
        model = "gemma2:2b"

    saved = False
    if answer and answer.strip() and answer != "OpenAI 인증키를 확인하세요.":
        try:
            rows = save_chat(
                session_id=request.session["session_id"],
                question=req.question,
                answer=answer,
                keyword=req.keyword,
                provider=provider,
                model=model,
                evidence=", ".join(sources)
            )
            saved = bool(rows)
        except Exception as error:
            print("대화 저장 실패", type(error).__name__)

    return {"answer": answer, "sources": sources, "saved": saved}


# 발급받은 국립중앙도서관 API 키 (환경변수 또는 직접 입력)
NL_API_KEY = os.getenv("NL_API_KEY", "")


@app.get("/library")
def search_library(query: str = Query(..., min_length=1)):
    """국립중앙도서관 OpenAPI 연동 (키가 없으면 안내용 샘플/검색 링크 반환)"""
    encoded_q = urllib.parse.quote(query)

    # 아직 API 키가 없을 때 테스트용 응답
    if not NL_API_KEY:
        return {
            "source": "국립중앙도서관 (키 미설정 - 안내 모드)",
            "query": query,
            "items": [
                {
                    "title": f"'{query}' 관련 도서 검색 결과 보기",
                    "author": "국립중앙도서관",
                    "pub_year": "-",
                    "url": f"https://www.nl.go.kr/NL/contents/search.do?kwd={encoded_q}",
                }
            ],
        }

    # 실제 OpenAPI 호출
    api_url = (
        f"https://www.nl.go.kr/NL/search/openApi/search.do"
        f"?key={NL_API_KEY}&apiType=json&srchTarget=total&kwd={encoded_q}&pageSize=5"
    )
    try:
        with urllib.request.urlopen(api_url, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        raw_items = data.get("result", [])
        items = [
            {
                "title": r.get("titleInfo", "").replace("<b>", "").replace("</b>", ""),
                "author": r.get("authorInfo", "저자 미상"),
                "pub_year": r.get("pubYearInfo", ""),
                "url": r.get("detailLink", f"https://www.nl.go.kr/NL/contents/search.do?kwd={encoded_q}"),
            }
            for r in raw_items
        ]
        return {"source": "국립중앙도서관 OpenAPI", "query": query, "items": items}
    except Exception as e:
        return {"source": "국립중앙도서관 (오류)", "query": query, "items": [], "error": str(e)}


@app.get("/papers")
def search_papers(query: str = Query(..., min_length=1)):
    """논문 검색 연동 (RISS 등 API 키 연결 전 기본 구조)"""
    encoded_q = urllib.parse.quote(query)
    return {
        "source": "RISS 학술연구정보서비스 (연동 준비)",
        "query": query,
        "items": [
            {
                "title": f"'{query}' 관련 학술논문 검색 결과 보기",
                "author": "RISS",
                "pub_year": "-",
                "url": f"https://www.riss.kr/search/Search.do?query={encoded_q}",
            }
        ],
    }
# 시대별 출제 비율 조회
@app.get("/quiz-statistics")
def get_quiz_statistics():

    client = get_client()

    # Supabase 기출문제 조회
    result = (
        client.table("quiz_questions")
        .select("era")
        .eq("exam_round", 81)
        .eq("exam_level", "심화")
        .execute()
    )

    # 시대별 문항 수 초기화
    statistics = {
        "선사·고조선": 0,
        "삼국": 0,
        "통일신라·발해": 0,
        "고려": 0,
        "조선": 0,
        "근대": 0,
        "현대": 0
    }

    # 시대별 문항 수 계산
    for item in result.data:
        era = item["era"]

        if era in statistics:
            statistics[era] += 1

    return statistics
# AI 모델별 성능 비교 데이터 조회
@app.get("/model-comparison")
def get_model_comparison():

    file_path = BASE_DIR / "quiz_data" / "81_모델비교.json"

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return data
# AI 튜터 평가 결과 조회
@app.get("/tutor-evaluation")
def get_tutor_evaluation():
    with (BASE_DIR / "tutor_summary.json").open(encoding="utf-8") as f:
        return json.load(f)



@app.get("/quiz")
def get_quiz(exam_round: int = 79, exam_level: str = "기본"):
        # 81회 심화는 Supabase에서 조회
    if exam_round == 81 and exam_level == "심화":

        client = get_client()

        result = (
            client.table("quiz_questions")
            .select("*")
            .eq("exam_round", exam_round)
            .eq("exam_level", exam_level)
            .order("question_no")
            .execute()
        )

        return result.data
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    try:
        rows = cur.execute(
            """
            SELECT * FROM quiz_questions
            WHERE exam_round = ? AND exam_level = ?
            ORDER BY question_no ASC
            """,
            (exam_round, exam_level),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close() 
def init_exam_schedules_table(cur):
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS exam_schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_round TEXT NOT NULL,
            apply_period TEXT NOT NULL,
            exam_date TEXT NOT NULL,
            result_date TEXT NOT NULL,
            grade TEXT NOT NULL
        )
        """
    )


@app.get("/exam-schedules")
def get_exam_schedules():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    try:
        init_exam_schedules_table(cur)
        rows = cur.execute(
            "SELECT * FROM exam_schedules ORDER BY id ASC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@app.post("/exam-schedules")
def create_exam_schedule(req: ExamScheduleRequest):
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    try:
        init_exam_schedules_table(cur)
        cur.execute(
            """
            INSERT INTO exam_schedules (exam_round, apply_period, exam_date, result_date, grade)
            VALUES (?, ?, ?, ?, ?)
            """,
            (req.exam_round, req.apply_period, req.exam_date, req.result_date, req.grade),
        )
        conn.commit()
        return {"status": "ok"}
    finally:
        conn.close()


@app.put("/exam-schedules/{schedule_id}")
def update_exam_schedule(schedule_id: int, req: ExamScheduleRequest):
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    try:
        init_exam_schedules_table(cur)
        cur.execute(
            """
            UPDATE exam_schedules
            SET exam_round = ?, apply_period = ?, exam_date = ?, result_date = ?, grade = ?
            WHERE id = ?
            """,
            (req.exam_round, req.apply_period, req.exam_date, req.result_date, req.grade, schedule_id),
        )
        conn.commit()
        return {"status": "ok"}
    finally:
        conn.close()


@app.delete("/exam-schedules/{schedule_id}")
def delete_exam_schedule(schedule_id: int):
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    try:
        init_exam_schedules_table(cur)
        cur.execute("DELETE FROM exam_schedules WHERE id = ?", (schedule_id,))
        conn.commit()
        return {"status": "ok"}
    finally:
        conn.close()     
 # 기출문제 보기 이미지 연결
app.mount(
    "/choices",
    StaticFiles(directory=BASE_DIR / "quiz_data" / "choices"),
    name="choices"
)          
from fastapi import Response, HTTPException
from src.db.chat_store import get_chat_history


# 현재 사용자의 대화 기록 조회
@app.get("/chat-history")
def chat_history(request: Request, response: Response):

    response.headers["Cache-Control"] = "no-store"

    session_id = request.session.get("session_id")

    if not session_id:
        return []

    try:
        return get_chat_history(session_id)

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="대화 기록 조회 실패"
        )
from uuid import UUID
from pydantic import BaseModel, StrictBool
from src.db.chat_store import update_helpful


class HelpfulRequest(BaseModel):
    helpful: StrictBool


@app.patch("/chat-history/{chat_id}/helpful")
def set_helpful(chat_id: UUID,
                body: HelpfulRequest,
                request: Request):

    session_id = request.session.get("session_id")

    if not session_id:
        raise HTTPException(401, "세션이 없습니다.")

    try:
        rows = update_helpful(
            session_id,
            str(chat_id),
            body.helpful
        )

    except Exception:
        raise HTTPException(503, "선택 저장에 실패했습니다.")

    if not rows:
        raise HTTPException(404, "대화를 찾을 수 없습니다.")

    return {"helpful": rows[0]["helpful"]}    