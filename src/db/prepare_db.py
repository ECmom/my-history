from contextlib import closing
from src.db.database import init_db, get_connection
from src.db.seed_history import seed_database
from src.db.seed_quiz import seed_quizzes
from src.db.study_cards import add_cards


def prepare_database():

    print("===== DB 초기화 시작 =====")

    init_db()
    seed_database()
    seed_quizzes()

    with closing(get_connection()) as conn:
        add_cards(conn, save=True)

    print("===== DB 초기화 완료 =====")


if __name__ == "__main__":
    prepare_database()