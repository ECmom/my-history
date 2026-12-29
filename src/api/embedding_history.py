from openai import OpenAI
from src.db.supabase_db import get_client
import tiktoken

client = OpenAI()
db = get_client()

model = "text-embedding-3-small"
encoder = tiktoken.encoding_for_model(model)

total_count = 0
total_tokens = 0
last_id = None

while True:

    # 임베딩이 없는 자료 조회
    query = (
        db.table("history_items")
        .select("id, title, summary, content")
        .is_("embedding", "null")
        .order("id")
        .limit(10)
    )

    if last_id is not None:
        query = query.gt("id", last_id)

    items = query.execute().data

    if not items:
        break

    texts = []
    records = []

    for item in items:

        text = "\n".join([
            item["title"] or "",
            item["summary"] or "",
            item["content"] or ""
        ]).strip()

        if not text:
            print("빈 자료 제외:", item["id"])
            continue

        # 최대 8000토큰까지 사용
        tokens = encoder.encode_ordinary(text)

        texts.append(tokens[:8000])
        records.append(item)

    if texts:

        # 여러 자료를 한 번에 임베딩
        response = client.embeddings.create(
            model=model,
            input=texts
        )

        total_tokens += response.usage.total_tokens

        for data in response.data:

            item = records[data.index]

            saved = (
                db.table("history_items")
                .update({"embedding": data.embedding})
                .eq("id", item["id"])
                .is_("embedding", "null")
                .execute()
            )

            if not saved.data:
                raise RuntimeError("DB 저장 실패")

            total_count += 1

            print(total_count, "건 저장:", item["title"])

        print("누적 토큰:", total_tokens)
        print("------------------------")

    last_id = items[-1]["id"]

print("===== 임베딩 작업 종료 =====")
print("이번 실행 저장 건수:", total_count)
print("총 사용 토큰:", total_tokens)
