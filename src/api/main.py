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


@app.post("/ask")
def ask_llm(req: AskRequest):

    # RAG 기반 AI 튜터 실행
    result = ask_history(
        req.question,
        req.keyword,
        req.choice
    )

    # 참고자료가 없는 경우
    if result is None:
        return {
            "answer": "관련 참고자료가 없습니다. 다른 키워드로 검색해주세요.",
            "sources": []
        }

    # AI 답변과 참고자료 반환
    return {
        "answer": result["answer"],
        "sources": [
            item["title"]
            for item in result["sources"]
        ]
    }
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
