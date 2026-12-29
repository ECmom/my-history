from src.db.supabase_db import get_client


# AI 대화 기록 저장 함수
def save_chat(session_id, question, answer,
              keyword, provider, model, evidence):

    client = get_client()

    record = {
        "session_id": session_id,
        "question": question,
        "answer": answer,
        "keyword": keyword,
        "provider": provider,
        "model": model,
        "evidence": evidence
    }

    result = (
        client.table("history_chat_logs")
        .insert(record)
        .execute()
    )

    return result.data
# 사용자별 대화 기록 조회
def get_chat_history(session_id, limit=20):

    client = get_client()

    result = (
        client.table("history_chat_logs")
        .select(
            "id, question, answer, keyword, "
                        "provider, model, evidence, helpful, created_at"
        )
        .eq("session_id", session_id)
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )

    return result.data
# 좋은 답변 선택 및 해제
def update_helpful(session_id, chat_id, helpful):

    client = get_client()

    result = (
        client.table("history_chat_logs")
        .update({"helpful": helpful})
        .eq("id", chat_id)
        .eq("session_id", session_id)
        .execute()
    )

    return result.data


# 좋은 답변 최근 2건 조회
def get_few_shot_examples(session_id):

    client = get_client()

    result = (
        client.table("history_chat_logs")
        .select("question, answer")
        .eq("session_id", session_id)
        .eq("helpful", True)
        .order("created_at", desc=True)
        .limit(2)
        .execute()
    )

    return result.data