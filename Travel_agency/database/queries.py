import psycopg
import hashlib
import hmac
import secrets
from psycopg import errors
from database.connection import get_connection


def execute_procedure(proc_name: str, params: tuple):
    """Вызывает хранимую процедуру PostgreSQL (CALL project.proc_name(...))."""
    placeholders = ", ".join(["%s"] * len(params))
    query = f"CALL project.{proc_name}({placeholders})"
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            conn.commit()

def add_country(country_name: str):
    """Добавляет новую страну в project.countries."""
    name = country_name.strip()
    if not name:
        raise ValueError("Название страны не может быть пустым.")
    if len(name) > 50:
        raise ValueError("Название страны не должно превышать 50 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                # Проверка на дубликат без учета регистра
                cur.execute(
                    "SELECT 1 FROM project.countries WHERE LOWER(country_name) = LOWER(%s);",
                    (name,),
                )
                if cur.fetchone():
                    raise ValueError(f"Страна «{name}» уже есть в справочнике.")

                cur.execute(
                    "INSERT INTO project.countries (country_name) VALUES (%s);",
                    (name,),
                )
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def update_country(id_country: int, country_name: str):
    """Обновляет название страны по ID."""
    name = country_name.strip()
    if not name:
        raise ValueError("Название страны не может быть пустым.")
    if len(name) > 50:
        raise ValueError("Название страны не должно превышать 50 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT 1 FROM project.countries
                    WHERE LOWER(country_name) = LOWER(%s) AND id_country <> %s;
                    """,
                    (name, id_country),
                )
                if cur.fetchone():
                    raise ValueError(f"Страна «{name}» уже существует в справочнике.")

                cur.execute(
                    "UPDATE project.countries SET country_name = %s WHERE id_country = %s;",
                    (name, id_country),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Страна с ID = {id_country} не найдена.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def delete_country(id_country: int):
    """Удаляет страну по ID. При наличии связанных регионов вернет ошибку."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM project.countries WHERE id_country = %s;",
                    (id_country,),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Страна с ID = {id_country} не найдена.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e

# Словарь нестандартных SELECT-запросов для отображения названий вместо ID
CUSTOM_SELECT_QUERIES = {
    "regions": """
        SELECT r.id_region, r.region_name, c.country_name
        FROM project.regions r
        JOIN project.countries c ON r.id_country = c.id_country
    """,
    "directions": """
        SELECT d.id_direction, d.direction_name, r.region_name, d.stars,
               d.address, d.phone, d.email, d.contact_person, d.description
        FROM project.directions d
        JOIN project.regions r ON d.id_region = r.id_region
    """,
    "operators": """
        SELECT o.id_operator, o.operator_name, r.region_name, o.address,
               o.phone, o.email, o.web, o.contact_person
        FROM project.operators o
        JOIN project.regions r ON o.id_region = r.id_region
    """,
    "managers": """
        SELECT m.id_manager, p.full_name, tf.firm_name, m.work_phone, m.work_email
        FROM project.managers m
        JOIN project.persons p ON m.id_person = p.id_person
        JOIN project.tour_firms tf ON m.id_tour_firm = tf.id_tour_firm
    """,
    "audit_log": "SELECT id_log, event_time, db_user, table_name, operation, details FROM project.audit_log",
}


def fetch_table_data(table_name: str, order_by: str = None, direction: str = "ASC"):
    """Возвращает (список_колонок, список_строк) для указанной таблицы или представления."""
    if table_name in CUSTOM_SELECT_QUERIES:
        query = CUSTOM_SELECT_QUERIES[table_name]
    else:
        query = f"SELECT * FROM project.{table_name}"

    if not order_by and table_name == "audit_log":
        order_by, direction = "event_time", "DESC"

    if order_by:
        query += f" ORDER BY {order_by} {direction}"

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query)
            columns = [desc[0] for desc in cur.description]
            rows = cur.fetchall()
            return columns, rows


def get_countries_list():
    """Возвращает список кортежей (id_country, country_name) для выпадающего списка."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_country, country_name FROM project.countries ORDER BY country_name;")
            return cur.fetchall()


def add_region(region_name: str, id_country: int):
    """Добавляет регион через хранимую процедуру project.pr_add_region."""
    name = region_name.strip()
    if not name:
        raise ValueError("Название региона не может быть пустым.")
    if len(name) > 50:
        raise ValueError("Название региона не должно превышать 50 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("CALL project.pr_add_region(%s, %s);", (name, id_country))
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def update_region(id_region: int, region_name: str, id_country: int):
    """Обновляет название региона и его страну."""
    name = region_name.strip()
    if not name:
        raise ValueError("Название региона не может быть пустым.")
    if len(name) > 50:
        raise ValueError("Название региона не должно превышать 50 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE project.regions
                    SET region_name = %s, id_country = %s
                    WHERE id_region = %s;
                    """,
                    (name, id_country, id_region),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Регион с ID = {id_region} не найден.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def delete_region(id_region: int):
    """Удаляет регион по ID. При наличии связанных отелей или туроператоров вернет ошибку."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM project.regions WHERE id_region = %s;",
                    (id_region,),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Регион с ID = {id_region} не найден.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e

def get_regions_list():
    """Возвращает список кортежей (id_region, region_name) для выпадающего списка."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_region, region_name FROM project.regions ORDER BY region_name;")
            return cur.fetchall()


def add_direction(
    direction_name: str,
    address: str,
    phone: str,
    description: str,
    email: str,
    contact_person: str,
    stars: int,
    id_region: int,
):
    """Добавляет направление через хранимую процедуру project.pr_add_direction."""
    name = direction_name.strip()
    if not name:
        raise ValueError("Название направления/отеля не может быть пустым.")
    if len(name) > 100:
        raise ValueError("Название направления не должно превышать 100 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "CALL project.pr_add_direction(%s, %s, %s, %s, %s, %s, %s, %s);",
                    (
                        name,
                        address.strip() or None,
                        phone.strip() or None,
                        description.strip() or None,
                        email.strip() or None,
                        contact_person.strip() or None,
                        stars,
                        id_region,
                    ),
                )
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def update_direction(
    id_direction: int,
    direction_name: str,
    address: str,
    phone: str,
    description: str,
    email: str,
    contact_person: str,
    stars: int,
    id_region: int,
):
    """Обновляет данные направления по ID."""
    name = direction_name.strip()
    if not name:
        raise ValueError("Название направления/отеля не может быть пустым.")
    if len(name) > 100:
        raise ValueError("Название направления не должно превышать 100 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE project.directions
                    SET direction_name = %s,
                        address = %s,
                        phone = %s,
                        description = %s,
                        email = %s,
                        contact_person = %s,
                        stars = %s,
                        id_region = %s
                    WHERE id_direction = %s;
                    """,
                    (
                        name,
                        address.strip() or None,
                        phone.strip() or None,
                        description.strip() or None,
                        email.strip() or None,
                        contact_person.strip() or None,
                        stars,
                        id_region,
                        id_direction,
                    ),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Направление с ID = {id_direction} не найдено.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def delete_direction(id_direction: int):
    """Удаляет направление по ID. При наличии связанных туров вернет ошибку."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM project.directions WHERE id_direction = %s;",
                    (id_direction,),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Направление с ID = {id_direction} не найдено.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e

def add_operator(
    operator_name: str,
    address: str,
    phone: str,
    email: str,
    web: str,
    contact_person: str,
    id_region: int,
):
    """Добавляет туроператора через хранимую процедуру project.pr_add_operator."""
    name = operator_name.strip()
    if not name:
        raise ValueError("Название туроператора не может быть пустым.")
    if len(name) > 100:
        raise ValueError("Название туроператора не должно превышать 100 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "CALL project.pr_add_operator(%s, %s, %s, %s, %s, %s, %s);",
                    (
                        name,
                        address.strip() or None,
                        phone.strip() or None,
                        email.strip() or None,
                        web.strip() or None,
                        contact_person.strip() or None,
                        id_region,
                    ),
                )
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def update_operator(
    id_operator: int,
    operator_name: str,
    address: str,
    phone: str,
    email: str,
    web: str,
    contact_person: str,
    id_region: int,
):
    """Обновляет данные туроператора по ID."""
    name = operator_name.strip()
    if not name:
        raise ValueError("Название туроператора не может быть пустым.")
    if len(name) > 100:
        raise ValueError("Название туроператора не должно превышать 100 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE project.operators
                    SET operator_name = %s,
                        address = %s,
                        phone = %s,
                        email = %s,
                        web = %s,
                        contact_person = %s,
                        id_region = %s
                    WHERE id_operator = %s;
                    """,
                    (
                        name,
                        address.strip() or None,
                        phone.strip() or None,
                        email.strip() or None,
                        web.strip() or None,
                        contact_person.strip() or None,
                        id_region,
                        id_operator,
                    ),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Туроператор с ID = {id_operator} не найден.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def delete_operator(id_operator: int):
    """Удаляет туроператора по ID. При наличии связанных туров вернет ошибку."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM project.operators WHERE id_operator = %s;",
                    (id_operator,),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Туроператор с ID = {id_operator} не найден.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e

    def add_tour_type(type_name: str, description: str):
        """Добавляет новый тип тура в project.tour_types."""
        name = type_name.strip()
        if not name:
            raise ValueError("Название типа тура не может быть пустым.")
        if len(name) > 50:
            raise ValueError("Название типа тура не должно превышать 50 символов.")

        try:
            with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT 1 FROM project.tour_types WHERE LOWER(type_name) = LOWER(%s);",
                        (name,),
                    )
                    if cur.fetchone():
                        raise ValueError(f"Тип тура «{name}» уже есть в справочнике.")

                    cur.execute(
                        "INSERT INTO project.tour_types (type_name, description) VALUES (%s, %s);",
                        (name, description.strip() or None),
                    )
                    conn.commit()
        except ValueError:
            raise
        except psycopg.Error as e:
            raise RuntimeError(format_db_error(e)) from e



    def update_tour_type(id_type: int, type_name: str, description: str):
        """Обновляет данные типа тура по ID."""
        name = type_name.strip()
        if not name:
            raise ValueError("Название типа тура не может быть пустым.")
        if len(name) > 50:
            raise ValueError("Название типа тура не должно превышать 50 символов.")

        try:
            with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT 1 FROM project.tour_types
                        WHERE LOWER(type_name) = LOWER(%s) AND id_type <> %s;
                        """,
                        (name, id_type),
                    )
                    if cur.fetchone():
                        raise ValueError(f"Тип тура «{name}» уже существует в справочнике.")

                    cur.execute(
                        """
                        UPDATE project.tour_types
                        SET type_name = %s, description = %s
                        WHERE id_type = %s;
                        """,
                        (name, description.strip() or None, id_type),
                    )
                    if cur.rowcount == 0:
                        raise ValueError(f"Тип тура с ID = {id_type} не найден.")
                    conn.commit()
        except ValueError:
            raise
        except psycopg.Error as e:
            raise RuntimeError(format_db_error(e)) from e

def add_tour_type(type_name: str, description: str):
    """Добавляет новый тип тура в project.tour_types."""
    name = type_name.strip()
    if not name:
        raise ValueError("Название типа тура не может быть пустым.")
    if len(name) > 50:
        raise ValueError("Название типа тура не должно превышать 50 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM project.tour_types WHERE LOWER(type_name) = LOWER(%s);",
                    (name,),
                )
                if cur.fetchone():
                    raise ValueError(f"Тип тура «{name}» уже есть в справочнике.")

                cur.execute(
                    "INSERT INTO project.tour_types (type_name, description) VALUES (%s, %s);",
                    (name, description.strip() or None),
                )
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def update_tour_type(id_type: int, type_name: str, description: str):
    """Обновляет данные типа тура по ID."""
    name = type_name.strip()
    if not name:
        raise ValueError("Название типа тура не может быть пустым.")
    if len(name) > 50:
        raise ValueError("Название типа тура не должно превышать 50 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT 1 FROM project.tour_types
                    WHERE LOWER(type_name) = LOWER(%s) AND id_type <> %s;
                    """,
                    (name, id_type),
                )
                if cur.fetchone():
                    raise ValueError(f"Тип тура «{name}» уже существует в справочнике.")

                cur.execute(
                    """
                    UPDATE project.tour_types
                    SET type_name = %s, description = %s
                    WHERE id_type = %s;
                    """,
                    (name, description.strip() or None, id_type),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Тип тура с ID = {id_type} не найден.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def delete_tour_type(id_type: int):
    """Удаляет тип тура по ID. При наличии связанных туров вернет ошибку."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM project.tour_types WHERE id_type = %s;",
                    (id_type,),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Тип тура с ID = {id_type} не найден.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e

def add_service(service_name: str, description: str):
    """Добавляет новую услугу в project.services."""
    name = service_name.strip()
    if not name:
        raise ValueError("Название услуги не может быть пустым.")
    if len(name) > 100:
        raise ValueError("Название услуги не должно превышать 100 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM project.services WHERE LOWER(service_name) = LOWER(%s);",
                    (name,),
                )
                if cur.fetchone():
                    raise ValueError(f"Услуга «{name}» уже есть в справочнике.")

                cur.execute(
                    "INSERT INTO project.services (service_name, description) VALUES (%s, %s);",
                    (name, description.strip() or None),
                )
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def update_service(id_service: int, service_name: str, description: str):
    """Обновляет данные услуги по ID."""
    name = service_name.strip()
    if not name:
        raise ValueError("Название услуги не может быть пустым.")
    if len(name) > 100:
        raise ValueError("Название услуги не должно превышать 100 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT 1 FROM project.services
                    WHERE LOWER(service_name) = LOWER(%s) AND id_service <> %s;
                    """,
                    (name, id_service),
                )
                if cur.fetchone():
                    raise ValueError(f"Услуга «{name}» уже существует в справочнике.")

                cur.execute(
                    """
                    UPDATE project.services
                    SET service_name = %s, description = %s
                    WHERE id_service = %s;
                    """,
                    (name, description.strip() or None, id_service),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Услуга с ID = {id_service} не найдена.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def delete_service(id_service: int):
    """Удаляет услугу по ID. При наличии туров с этой услугой вернет ошибку."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM project.services WHERE id_service = %s;",
                    (id_service,),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Услуга с ID = {id_service} не найдена.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e

def add_person(
    full_name: str,
    inn: str,
    snils: str,
    address: str,
    phone: str,
    email: str,
    passport: str,
    foreign_passport: str,
):
    """Добавляет новое физическое лицо в project.persons."""
    name = full_name.strip()
    if not name:
        raise ValueError("ФИО не может быть пустым.")
    if len(name) > 100:
        raise ValueError("ФИО не должно превышать 100 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO project.persons (
                        full_name, inn, snils, address, phone, email, passport, foreign_passport
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
                    """,
                    (
                        name,
                        inn.strip() or None,
                        snils.strip() or None,
                        address.strip() or None,
                        phone.strip() or None,
                        email.strip() or None,
                        passport.strip() or None,
                        foreign_passport.strip() or None,
                    ),
                )
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def update_person(
    id_person: int,
    full_name: str,
    inn: str,
    snils: str,
    address: str,
    phone: str,
    email: str,
    passport: str,
    foreign_passport: str,
):
    """Обновляет данные физического лица по ID."""
    name = full_name.strip()
    if not name:
        raise ValueError("ФИО не может быть пустым.")
    if len(name) > 100:
        raise ValueError("ФИО не должно превышать 100 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE project.persons
                    SET full_name = %s,
                        inn = %s,
                        snils = %s,
                        address = %s,
                        phone = %s,
                        email = %s,
                        passport = %s,
                        foreign_passport = %s
                    WHERE id_person = %s;
                    """,
                    (
                        name,
                        inn.strip() or None,
                        snils.strip() or None,
                        address.strip() or None,
                        phone.strip() or None,
                        email.strip() or None,
                        passport.strip() or None,
                        foreign_passport.strip() or None,
                        id_person,
                    ),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Физическое лицо с ID = {id_person} не найдено.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def delete_person(id_person: int):
    """Удаляет физическое лицо по ID. При наличии связей с менеджерами или турами вернет ошибку."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM project.persons WHERE id_person = %s;",
                    (id_person,),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Физическое лицо с ID = {id_person} не найдено.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e

def add_tour_firm(
    firm_name: str,
    address: str,
    phone: str,
    contact_person: str,
    email: str,
    web: str,
):
    """Добавляет новую турфирму в project.tour_firms."""
    name = firm_name.strip()
    if not name:
        raise ValueError("Наименование турфирмы не может быть пустым.")
    if len(name) > 100:
        raise ValueError("Наименование турфирмы не должно превышать 100 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM project.tour_firms WHERE LOWER(firm_name) = LOWER(%s);",
                    (name,),
                )
                if cur.fetchone():
                    raise ValueError(f"Турфирма «{name}» уже есть в справочнике.")

                cur.execute(
                    """
                    INSERT INTO project.tour_firms (
                        firm_name, address, phone, contact_person, email, web
                    ) VALUES (%s, %s, %s, %s, %s, %s);
                    """,
                    (
                        name,
                        address.strip() or None,
                        phone.strip() or None,
                        contact_person.strip() or None,
                        email.strip() or None,
                        web.strip() or None,
                    ),
                )
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def update_tour_firm(
    id_tour_firm: int,
    firm_name: str,
    address: str,
    phone: str,
    contact_person: str,
    email: str,
    web: str,
):
    """Обновляет данные турфирмы по ID."""
    name = firm_name.strip()
    if not name:
        raise ValueError("Наименование турфирмы не может быть пустым.")
    if len(name) > 100:
        raise ValueError("Наименование турфирмы не должно превышать 100 символов.")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT 1 FROM project.tour_firms
                    WHERE LOWER(firm_name) = LOWER(%s) AND id_tour_firm <> %s;
                    """,
                    (name, id_tour_firm),
                )
                if cur.fetchone():
                    raise ValueError(f"Турфирма «{name}» уже существует в справочнике.")

                cur.execute(
                    """
                    UPDATE project.tour_firms
                    SET firm_name = %s,
                        address = %s,
                        phone = %s,
                        contact_person = %s,
                        email = %s,
                        web = %s
                    WHERE id_tour_firm = %s;
                    """,
                    (
                        name,
                        address.strip() or None,
                        phone.strip() or None,
                        contact_person.strip() or None,
                        email.strip() or None,
                        web.strip() or None,
                        id_tour_firm,
                    ),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Турфирма с ID = {id_tour_firm} не найдена.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def delete_tour_firm(id_tour_firm: int):
    """Удаляет турфирму по ID. При наличии связанных менеджеров вернет ошибку."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM project.tour_firms WHERE id_tour_firm = %s;",
                    (id_tour_firm,),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Турфирма с ID = {id_tour_firm} не найдена.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e

def get_persons_list():
    """Возвращает список кортежей (id_person, full_name) для выпадающего списка."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_person, full_name FROM project.persons ORDER BY full_name;")
            return cur.fetchall()


def get_tour_firms_list():
    """Возвращает список кортежей (id_tour_firm, firm_name) для выпадающего списка."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_tour_firm, firm_name FROM project.tour_firms ORDER BY firm_name;")
            return cur.fetchall()


def add_manager(id_person: int, id_tour_firm: int, work_phone: str, work_email: str):
    """Добавляет менеджера через хранимую процедуру project.pr_add_manager."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "CALL project.pr_add_manager(%s, %s, %s, %s);",
                    (
                        id_person,
                        id_tour_firm,
                        work_phone.strip() or None,
                        work_email.strip() or None,
                    ),
                )
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def update_manager(
    id_manager: int,
    id_person: int,
    id_tour_firm: int,
    work_phone: str,
    work_email: str,
):
    """Обновляет данные менеджера по ID."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE project.managers
                    SET id_person = %s,
                        id_tour_firm = %s,
                        work_phone = %s,
                        work_email = %s
                    WHERE id_manager = %s;
                    """,
                    (
                        id_person,
                        id_tour_firm,
                        work_phone.strip() or None,
                        work_email.strip() or None,
                        id_manager,
                    ),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Менеджер с ID = {id_manager} не найден.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def delete_manager(id_manager: int):
    """Удаляет менеджера по ID. При наличии курируемых туров вернет ошибку."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM project.managers WHERE id_manager = %s;",
                    (id_manager,),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Менеджер с ID = {id_manager} не найден.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e

# --- Справочники для выпадающих списков карточки тура ---

def get_tour_types_list():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_type, type_name FROM project.tour_types ORDER BY type_name;")
            return cur.fetchall()


def get_operators_list():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_operator, operator_name FROM project.operators ORDER BY operator_name;")
            return cur.fetchall()


def get_directions_list():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_direction, direction_name FROM project.directions ORDER BY direction_name;")
            return cur.fetchall()


def get_managers_list():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT m.id_manager, p.full_name || ' (' || tf.firm_name || ')'
                FROM project.managers m
                JOIN project.persons p ON m.id_person = p.id_person
                JOIN project.tour_firms tf ON m.id_tour_firm = tf.id_tour_firm
                ORDER BY p.full_name;
                """
            )
            return cur.fetchall()


def get_services_list():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_service, service_name FROM project.services ORDER BY service_name;")
            return cur.fetchall()


# --- Операции с турами ---

def get_tour_by_id(id_tour: int):
    """Возвращает словарь с полями конкретного тура из project.tours."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id_tour, tour_name, start_date, end_date, price_per_day,
                       status, id_type, id_operator, id_direction, id_manager
                FROM project.tours
                WHERE id_tour = %s;
                """,
                (id_tour,),
            )
            row = cur.fetchone()
            if not row:
                return None
            cols = [desc[0] for desc in cur.description]
            return dict(zip(cols, row))


def add_tour(
    tour_name: str,
    start_date,
    end_date,
    price_per_day: float,
    id_type: int,
    id_operator: int,
    id_direction: int,
    id_manager: int,
):
    """Добавляет тур через хранимую процедуру project.pr_add_tour."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CALL project.pr_add_tour(
                        %s::varchar, %s::date, %s::date, %s::numeric,
                        %s::int, %s::int, %s::int, %s::int
                    );
                    """,
                    (
                        tour_name.strip(),
                        start_date,
                        end_date,
                        price_per_day,
                        id_type,
                        id_operator,
                        id_direction,
                        id_manager,
                    ),
                )
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def update_tour(
    id_tour: int,
    tour_name: str,
    start_date,
    end_date,
    price_per_day: float,
    id_type: int,
    id_operator: int,
    id_direction: int,
    id_manager: int,
):
    """Обновляет параметры тура через project.pr_update_tour."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CALL project.pr_update_tour(
                        %s::int, %s::varchar, %s::date, %s::date, %s::numeric,
                        %s::int, %s::int, %s::int, %s::int
                    );
                    """,
                    (
                        id_tour,
                        tour_name.strip(),
                        start_date,
                        end_date,
                        price_per_day,
                        id_type,
                        id_operator,
                        id_direction,
                        id_manager,
                    ),
                )
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def update_tour_status(id_tour: int, new_status: str):
    """Меняет статус тура (переходы контролируются триггером trg_tours_status_update)."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE project.tours SET status = %s WHERE id_tour = %s;",
                    (new_status, id_tour),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Тур с ID = {id_tour} не найден.")
                conn.commit()
    except ValueError:
        raise
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def delete_tour(id_tour: int):
    """Удаляет тур через project.pr_delete_tour."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("CALL project.pr_delete_tour(%s);", (id_tour,))
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


# --- Клиенты конкретного тура ---

def get_tour_clients(id_tour: int):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT p.id_person, p.full_name, p.phone, p.email
                FROM project.tour_clients tc
                JOIN project.persons p ON tc.id_person = p.id_person
                WHERE tc.id_tour = %s
                ORDER BY p.full_name;
                """,
                (id_tour,),
            )
            return cur.fetchall()


def add_tour_client(id_tour: int, id_person: int):
    """Записывает клиента на тур через project.pr_add_tour_client."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("CALL project.pr_add_tour_client(%s, %s);", (id_tour, id_person))
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def remove_tour_client(id_tour: int, id_person: int):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM project.tour_clients WHERE id_tour = %s AND id_person = %s;",
                    (id_tour, id_person),
                )
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


# --- Услуги конкретного тура ---

def get_tour_services(id_tour: int):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT s.id_service, s.service_name, s.description
                FROM project.tour_services ts
                JOIN project.services s ON ts.id_service = s.id_service
                WHERE ts.id_tour = %s
                ORDER BY s.service_name;
                """,
                (id_tour,),
            )
            return cur.fetchall()


def add_tour_service(id_tour: int, id_service: int):
    """Добавляет услугу в тур через project.pr_add_tour_service."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("CALL project.pr_add_tour_service(%s, %s);", (id_tour, id_service))
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def remove_tour_service(id_tour: int, id_service: int):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM project.tour_services WHERE id_tour = %s AND id_service = %s;",
                    (id_tour, id_service),
                )
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e

def fetch_filtered_tours(
    id_country: int = None,
    id_type: int = None,
    status: str = None,
    start_month: int = None,
    id_service: int = None,
    id_manager: int = None,
    price_from: float = None,
    price_to: float = None,
    order_by: str = None,
    direction: str = "ASC",
):
    """Возвращает (columns, rows) из v_tours_full с учётом заданных фильтров."""
    query = """
        SELECT v.*
        FROM project.v_tours_full v
        JOIN project.tours t ON v.id_tour = t.id_tour
        JOIN project.directions d ON t.id_direction = d.id_direction
        JOIN project.regions r ON d.id_region = r.id_region
        WHERE 1=1
    """
    params = []

    if id_country is not None:
        query += " AND r.id_country = %s"
        params.append(id_country)

    if id_type is not None:
        query += " AND t.id_type = %s"
        params.append(id_type)

    if status:
        query += " AND t.status = %s"
        params.append(status)

    if start_month is not None:
        query += " AND EXTRACT(MONTH FROM t.start_date) = %s"
        params.append(start_month)

    if id_service is not None:
        query += """
            AND EXISTS (
                SELECT 1 FROM project.tour_services ts
                WHERE ts.id_tour = t.id_tour AND ts.id_service = %s
            )
        """
        params.append(id_service)

    if id_manager is not None:
        query += " AND t.id_manager = %s"
        params.append(id_manager)

    if price_from is not None and price_from > 0:
        query += " AND t.price_per_day >= %s"
        params.append(price_from)

    if price_to is not None and price_to > 0:
        query += " AND t.price_per_day <= %s"
        params.append(price_to)

    if order_by:
        query += f" ORDER BY v.{order_by} {direction}"
    else:
        query += " ORDER BY v.id_tour ASC"

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            columns = [desc[0] for desc in cur.description]
            rows = cur.fetchall()
            return columns, rows

# --- Аналитические отчёты ---

def get_manager_sales_report(date_from, date_to):
    """Вызывает функцию project.fn_get_manager_sales_report за указанный период."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT * FROM project.fn_get_manager_sales_report(%s::date, %s::date);",
                    (date_from, date_to),
                )
                columns = [desc[0] for desc in cur.description]
                rows = cur.fetchall()
                return columns, rows
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def get_directions_sales_report(date_from, date_to):
    """Вызывает функцию project.fn_get_directions_sales_report за указанный период."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT * FROM project.fn_get_directions_sales_report(%s::date, %s::date);",
                    (date_from, date_to),
                )
                columns = [desc[0] for desc in cur.description]
                rows = cur.fetchall()
                return columns, rows
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e

def get_operators_sales_report(date_from, date_to):
    """Вызывает функцию project.fn_get_operators_sales_report за указанный период."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT * FROM project.fn_get_operators_sales_report(%s::date, %s::date);",
                    (date_from, date_to),
                )
                columns = [desc[0] for desc in cur.description]
                rows = cur.fetchall()
                return columns, rows
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e

def get_tours_list():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id_tour, tour_name || ' (' || status || ')'
                FROM project.tours
                ORDER BY id_tour DESC;
                """
            )
            return cur.fetchall()

# --- Авторизация и управление пользователями ---

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return hmac.compare_digest(dk.hex(), expected_hex)


def ensure_default_admin():
    """Создаёт учётную запись admin / admin, если таблица пользователей пуста."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM project.app_users;")
            if cur.fetchone()[0] == 0:
                cur.execute(
                    """
                    INSERT INTO project.app_users (login, password_hash, role)
                    VALUES (%s, %s, %s);
                    """,
                    ("admin", hash_password("admin"), "Администратор"),
                )
            conn.commit()


def authenticate_user(login: str, password: str):
    """Возвращает (login, role) при успешном входе, иначе None."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT login, password_hash, role FROM project.app_users WHERE login = %s;",
                (login.strip(),),
            )
            row = cur.fetchone()
            if not row:
                return None
            db_login, stored_hash, role = row
            if verify_password(password, stored_hash):
                return db_login, role
            return None


def get_app_users_logins() -> list[str]:
    """Возвращает список логинов всех пользователей."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT login FROM project.app_users ORDER BY login ASC;")
            return [r[0] for r in cur.fetchall()]


def create_app_user(login: str, password: str, role: str):
    login = login.strip()
    if not login or not password:
        raise ValueError("Логин и пароль не могут быть пустыми.")
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO project.app_users (login, password_hash, role)
                    VALUES (%s, %s, %s);
                    """,
                    (login, hash_password(password), role),
                )
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def change_app_user_password(login: str, new_password: str):
    if not new_password:
        raise ValueError("Новый пароль не может быть пустым.")
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE project.app_users SET password_hash = %s WHERE login = %s;",
                    (hash_password(new_password), login),
                )
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e


def delete_app_user(login: str):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM project.app_users WHERE login = %s;", (login,))
                conn.commit()
    except psycopg.Error as e:
        raise RuntimeError(format_db_error(e)) from e

CONSTRAINT_MESSAGES = {
    # Физ. лица (persons)
    "chk_persons_phone": "Неверный формат телефона. Пример: +7(903)111-22-33",
    "chk_persons_email": "Неверный формат Email. Пример: name@mail.ru",
    "chk_persons_inn": "ИНН должен состоять ровно из 12 цифр.",
    "chk_persons_snils": "Неверный формат СНИЛС. Пример: 987-654-321 00",
    "chk_persons_passport": "Неверный формат паспорта РФ. Пример: 45 15 987654",
    "chk_persons_foreign_passport": "Неверный формат загранпаспорта. Пример: 72 9876543",

    # Направления / отели (directions)
    "chk_directions_phone": "Неверный формат телефона. Пример: +90(242)813-60-60 или +7(862)222-22-22",
    "chk_directions_email": "Неверный формат Email. Пример: info@hotel.com",
}


def format_db_error(err: Exception) -> str:
    """Преобразует системные ошибки PostgreSQL в понятные сообщения."""
    diag = getattr(err, "diag", None)
    constraint = getattr(diag, "constraint_name", None) if diag else None

    # 1. Точное сообщение по имени ограничения CHECK / UNIQUE / FK
    if constraint and constraint in CONSTRAINT_MESSAGES:
        return CONSTRAINT_MESSAGES[constraint]

    # 2. Стандартные классы ошибок psycopg
    if isinstance(err, errors.CheckViolation):
        return "Введённые данные не соответствуют допустимому формату или диапазону значений."
    if isinstance(err, errors.ForeignKeyViolation):
        return "Нарушение ссылочной целостности: невозможно удалить или изменить связанную запись."
    if isinstance(err, errors.UniqueViolation):
        return "Запись с таким значением уже существует."
    if isinstance(err, errors.StringDataRightTruncation):
        return "Превышена допустимая длина текстового поля."
    if isinstance(err, errors.NotNullViolation):
        return "Не заполнено обязательное поле."

    # 3. Ошибки из триггеров / процедур (RAISE EXCEPTION)
    if isinstance(err, psycopg.Error) and diag and diag.message_primary:
        return diag.message_primary

    return str(err)