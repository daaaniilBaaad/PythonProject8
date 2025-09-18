import os
from typing import Dict, cast, Optional

import psycopg2
from dotenv import load_dotenv

from src.api import HHApi
from src.database import Database
from src.saver import (create_db, create_tables, save_employer_to_db,
                       save_vacancies_to_db)


def main() -> None:
    """Собираем данные о работодателях и вакансиях с hh.ru и сохраняем в БД"""
    load_dotenv()

    db_host: Optional[str] = os.getenv("DB_HOST")
    db_user: Optional[str] = os.getenv("DB_USER")
    db_password: Optional[str] = os.getenv("DB_PASSWORD")

    db_params: Dict[str, Optional[str]] = {
        "host": os.getenv("DB_HOST"),
        "database": "postgres",
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
    }
    required_keys = ["host", "user", "password"]
    for key in required_keys:
        if db_params[key] is None:
            raise ValueError(f"Переменная окружения {key.upper()} не задана!")

    db_name = os.getenv("DB_NAME")
    if not db_name:
        raise ValueError("Переменная окружения DB_NAME не задана!")

    create_db(db_params, db_name)
    db_params["database"] = db_name

    conn = psycopg2.connect(**db_params)  # type: ignore[arg-type]
    create_tables(conn)

    hh_api = HHApi()
    with open("employer_id.txt", "r") as f:
        employer_id = [line.strip() for line in f]

        for employer in employer_id:
            emp = hh_api.get_employer(employer)
            if emp is None:
                print(f"Работодатель с ID {employer} не найден. Пропускаем...")
                continue

            save_employer_to_db(conn, emp)
            vacancies = hh_api.get_vacancies(employer)
            if not vacancies:
                print(f"Нет вакансий для работодателя {emp['name']}.")
            else:
                save_vacancies_to_db(conn, vacancies, employer)

        #     if emp:
        #         save_employer_to_db(conn, emp)
        #         vacancies = hh_api.get_vacancies(employer)
        #         save_vacancies_to_db(conn, vacancies, employer)
        #
        # conn.close()


def user_interaction() -> None:
    """Интерфейс для взаимодействия с пользователем"""
    load_dotenv()
    db_params = {
        "host": os.getenv("DB_HOST"),
        "database": "postgres",
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
    }
    db_manager = Database(db_params)

    while True:
        print(
            """
    1. Список компаний и вакансий
    2. Список всех вакансий
    3. Средняя зарплата
    4. Вакансия с зарплатой выше среднего
    5. Поиск по ключевому слову
    6. Выход
            """
        )

        value = input("> ").strip()

        if value == "1":
            companies = db_manager.get_companies_and_vacancies_count()
            for company, industry, count in companies:
                points = "..." if len(industry) >= 50 else ""
                print(f"{company}: {count} вакансий, {industry}{points}\n")

        elif value == "2":
            vacancies = db_manager.get_all_vacancies()
            for company, title, salary_from, salary_to, currency, url in vacancies:
                salary = ""
                if salary_from or salary_to:
                    salary = (
                        f'Зарплата {salary_from or '-'} - {salary_to or "-"} {currency}'
                    )
                print(f"{company} | {title} | {salary} | {url}\n")


        elif value == "3":
            avg_salary = db_manager.get_avg_salary()
            print(f'Средняя зарплата: {avg_salary:.2f}' if avg_salary is not None else 'Нет данных')

        elif value == "4":
            vacancies = db_manager.get_vacancies_with_higher_salary()
            for company, title, salary_from, salary_to, currency, url in vacancies:
                salary = f"Зарплата {salary_from} - {salary_to} {currency}"
                print(f"{company} | {title} | {salary} | {url}\n")

        elif value == "5":
            keyword = input("Введите ключевое слово: ").strip()
            vacancies = db_manager.get_vacancies_with_keyword(keyword)
            for company, title, salary_from, salary_to, currency, url in vacancies:
                salary = ""
                if salary_from or salary_to:
                    salary = (
                        f'Зарплата {salary_from or "-"} - {salary_to or "-"} {currency}'
                    )
                print(f"{company} | {title} | {salary} | {url}\n")

        elif value == "0":
            break
        else:
            print("Неверный ввод!")


if __name__ == "__main__":
    main()
    user_interaction()
