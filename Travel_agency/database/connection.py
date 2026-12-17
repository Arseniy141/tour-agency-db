import psycopg
from config import DB_CONFIG


def get_connection():
    conn = psycopg.connect(**DB_CONFIG)
    return conn


if __name__ == "__main__":
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id_tour, tour_name, status FROM project.v_tours_full;")
                rows = cur.fetchall()
                print("Подключение успешно! Туры в базе:")
                for row in rows:
                    print(row)
    except Exception as e:
        print(f"Ошибка подключения: {e}")