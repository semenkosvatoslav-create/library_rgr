from typing import Optional
class ConsoleView:
    @staticmethod
    def show_main_menu():
        print("\n" + "=" * 50)
        print("   БІБЛІОТЕКА — СИСТЕМА УПРАВЛІННЯ БАЗОЮ ДАНИХ")
        print("=" * 50)
        print("1. Робота з таблицею АВТОРИ (author)")
        print("2. Робота з таблицею КНИГИ (book)")
        print("3. Робота з таблицею ЧИТАЧІ (reader)")
        print("4. Робота з таблицею ВИДАЧІ КНИГ (book_loan)")
        print("5. Пакетна генерація тестових даних (SQL)")
        print("6. Складний пошук та аналітика (3 запити)")
        print("0. Вихід")

    @staticmethod
    def show_crud_menu(entity_name: str):
        print(f"\n--- Операції з таблицею: {entity_name} ---")
        print("1. Переглянути записи")
        print("2. Додати запис")
        print("3. Редагувати запис")
        print("4. Видалити запис")
        print("0. Назад до головного меню")

    @staticmethod
    def show_generation_menu():
        print("\n--- Пакетна генерація даних засобами SQL ---")
        print("1. Згенерувати авторів (author)")
        print("2. Згенерувати читачів (reader)")
        print("3. Згенерувати книги (book)")
        print("4. Згенерувати видачі книг (book_loan — рекомендовано 100 000)")
        print("0. Назад")

    @staticmethod
    def show_search_menu():
        print("\n--- Параметризовані пошукові запити ---")
        print("1. Пошук видач за діапазоном дат та активністю читача (Date Range + Boolean)")
        print("2. Пошук книг за шаблоном автора та назви (ILIKE + JOIN)")
        print("3. Статистика читачів за період із мінімальною кількістю книг (GROUP BY + HAVING)")
        print("0. Назад")

    @staticmethod
    def prompt(text: str) -> str:
        return input(text).strip()

    @staticmethod
    def show_message(message: str, is_error: bool = False):
        prefix = "[ПОМИЛКА]" if is_error else "[УСПІХ]"
        print(f"\n{prefix} {message}")

    @staticmethod
    def show_table(headers: list[str], rows: list[tuple], elapsed_ms: Optional[float] = None):
        if not rows:
            print("\nЗаписів не знайдено.")
        else:
            col_widths = [len(str(h)) for h in headers]
            for row in rows:
                for idx, val in enumerate(row):
                    col_widths[idx] = max(col_widths[idx], len(str(val)))

            sep = "+-" + "-+-".join("-" * w for w in col_widths) + "-+"
            header_line = "| " + " | ".join(str(h).ljust(col_widths[i]) for i, h in enumerate(headers)) + " |"

            print("\n" + sep)
            print(header_line)
            print(sep)
            for row in rows:
                print("| " + " | ".join(str(val).ljust(col_widths[i]) for i, val in enumerate(row)) + " |")
            print(sep)
            print(f"Показано рядків: {len(rows)}")

        if elapsed_ms is not None:
            print(f"Час виконання SQL-запиту: {elapsed_ms:.2f} мс")