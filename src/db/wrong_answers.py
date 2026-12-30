from src.db.supabase_db import get_client


# 오답 저장 및 틀린 횟수 증가
def save_wrong_answer(session_id, exam_round, exam_level,
                      quiz_mode, question_no,
                      selected_answer, correct_answer):

    client = get_client()

    # 기존 오답 조회
    existing = (
        client.table("quiz_wrong_answers")
        .select("id, wrong_count")
        .eq("session_id", session_id)
        .eq("exam_round", exam_round)
        .eq("exam_level", exam_level)
        .eq("quiz_mode", quiz_mode)
        .eq("question_no", question_no)
        .execute()
    )

    # 이미 틀린 문제라면 횟수 증가
    if existing.data:

        item = existing.data[0]

        result = (
            client.table("quiz_wrong_answers")
            .update({
                "wrong_count": item["wrong_count"] + 1,
                "selected_answer": selected_answer,
                "correct_answer": correct_answer,
                "is_resolved": False
            })
            .eq("id", item["id"])
            .eq("session_id", session_id)
            .execute()
        )

    # 처음 틀린 문제라면 신규 저장
    else:

        record = {
            "session_id": session_id,
            "exam_round": exam_round,
            "exam_level": exam_level,
            "quiz_mode": quiz_mode,
            "question_no": question_no,
            "selected_answer": selected_answer,
            "correct_answer": correct_answer
        }

        result = (
            client.table("quiz_wrong_answers")
            .insert(record)
            .execute()
        )

    return result.data
# 내 오답 조회 함수
def get_wrong_answers(session_id):

    client = get_client()

    result = (
        client.table("quiz_wrong_answers")
        .select("*")
        .eq("session_id", session_id)
        .eq("is_resolved", False)
        .order("created_at", desc=True)
        .execute()
    )

    return result.data

# 복습 완료 처리 함수
def resolve_wrong_answer(session_id, wrong_id):

    client = get_client()

    result = (
        client.table("quiz_wrong_answers")
        .update({"is_resolved": True})
        .eq("session_id", session_id)
        .eq("id", wrong_id)
        .execute()
    )

    return result.data


# 오답 삭제 함수
def delete_wrong_answer(session_id, wrong_id):

    client = get_client()

    result = (
        client.table("quiz_wrong_answers")
        .delete()
        .eq("session_id", session_id)
        .eq("id", wrong_id)
        .execute()
    )

    return result.data
