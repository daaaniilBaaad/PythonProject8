from typing import Dict, List

import psycopg2


def create_db(params: dict, db_name: str) -> None:
    """Создание базы данных"""
    conn = None
    try:
        conn = psycopg2.connect(**params)
        conn.autocommit = True

        with conn.cursor() as cur:
            cur.execute(f"DROP DATABASE IF EXISTS {db_name}")
            cur.execute(f"CREATE DATABASE {db_name}")
        print(f'База данных "{db_name}" создана.')

    except psycopg2.Error as e:
        print(f"Ошибка при создании базы данных: {e}")
        raise

    finally:
        if conn:
            conn.close()
            # print('Соединение с базой данных закрыто.')


def create_tables(conn) -> None:
    """Создание таблиц employers и vacancies в базе данных"""
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE employers (
                    employer_id VARCHAR(25) PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    industry TEXT,
                    url VARCHAR(255)
                )
            """
            )
            cur.execute(
                """
                CREATE TABLE vacancies (
                    vacancy_id VARCHAR(25) PRIMARY KEY,
                    employer_id VARCHAR(25) REFERENCES employers(employer_id),
                    title VARCHAR(255) NOT NULL,
                    description TEXT,
                    salary_from INTEGER,
                    salary_to INTEGER,
                    currency VARCHAR(10),
                    url VARCHAR(255)
                )
            """
            )
        conn.commit()
        print('Таблицы "employers" и "vacancies" созданы.')

    except psycopg2.Error as e:
        conn.rollback()
        print(f"Ошибка при создании таблиц: {e}")
        raise


def save_employer_to_db(conn, employer: Dict) -> None:
    """Сохранение данных о работодателе в таблицу employers"""
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO employers (employer_id, name, industry, url)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (employer_id) DO NOTHING
            """,
                (
                    employer["id"],
                    employer["name"],
                    ", ".join([ind["name"] for ind in employer.get("industries", [])]),
                    employer["alternate_url"],
                ),
            )
        conn.commit()
        print(
            f"Работодатель '{employer['name']}' сохранен в базу данных > 'employers'."
        )

    except psycopg2.Error as e:
        conn.rollback()
        print(
            f'Ошибка при сохранении работодателя {employer.get("name")} в базу данных: {e}'
        )
        raise


def save_vacancies_to_db(conn, vacancies: List[Dict], employer_id: str) -> None:
    """Сохранение списков вакансий в таблицу vacancies"""
    try:
        with conn.cursor() as cur:
            for vacancy in vacancies:
                # employer_name = vacancy.get('employer', {}).get('name')
                employer_name = vacancy.get("employer", {}).get("name", "Неизвестно")
                salary = vacancy.get("salary")
                salary_from = salary.get("from") if salary else None
                salary_to = salary.get("to") if salary else None
                currency = salary.get("currency") if salary else None

                cur.execute(
                    """
                    INSERT INTO vacancies (
                        vacancy_id, employer_id, title, description, salary_from, salary_to, currency, url
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (vacancy_id) DO NOTHING
                    """,
                    (
                        vacancy["id"],
                        employer_id,
                        vacancy["name"],
                        vacancy.get("description", ""),
                        salary_from,
                        salary_to,
                        currency,
                        vacancy["alternate_url"],
                    ),
                )
        conn.commit()
        print(
            f"Сохранено {len(vacancies)} вакансий по работодателю '{employer_name}' в БД > 'vacancies'."
        )

    except psycopg2.Error as e:
        conn.rollback()
        print(f"Ошибка при сохранении вакансий в базу данных: {e}")
        raise
