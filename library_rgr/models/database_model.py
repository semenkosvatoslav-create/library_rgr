import time
from typing import Optional
import psycopg
from psycopg import errors


class DatabaseModel:
    def __init__(self, dsn: str):
        self.dsn = dsn

    def _get_connection(self):
        return psycopg.connect(self.dsn)

    @staticmethod
    def _format_db_error(err: psycopg.Error) -> str:
        """Перетворює системні винятки PostgreSQL на зрозумілі повідомлення для користувача."""
        if isinstance(err, errors.UniqueViolation):
            return "Помилка унікальності: запис із таким значенням (наприклад, Email) вже існує в базі."
        if isinstance(err, errors.ForeignKeyViolation):
            return (
                "Помилка посилальної цілісності (Foreign Key): "
                "неможливо виконати операцію через відсутність батьківського запису "
                "або наявність пов'язаних дочірніх записів (обмеження RESTRICT)."
            )
        if isinstance(err, errors.CheckViolation):
            return "Помилка перевірки значень (CHECK): дані не відповідають умовам (наприклад, дата повернення менша за дату видачі)."
        if isinstance(err, errors.NotNullViolation):
            return "Помилка обов'язкового поля (NOT NULL): одне з обов'язкових полів не заповнено."
        if isinstance(err, errors.InvalidTextRepresentation):
            return "Помилка формату даних: введено некоректний тип значення (перевірте числа, дати або логічні значення)."
        if err.sqlstate is None:
            return f"Помилка підключення до БД: {err}"
        return f"Помилка бази даних (код {err.sqlstate}): {err.diag.message_primary or err}"

    def execute_write(self, query: str, params: tuple = ()) -> tuple[bool, str, int]:
        """Виконує INSERT / UPDATE / DELETE з обробкою помилок і транзакцій."""
        try:
            with self._get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, params)
                    affected = cur.rowcount
                conn.commit()
            return True, f"Операцію успішно виконано. Зачеплено рядків: {affected}.", affected
        except psycopg.Error as err:
            return False, self._format_db_error(err), 0

    def execute_select(self, query: str, params: tuple = ()) -> tuple[bool, list[str], list[tuple], float, str]:
        """Виконує SELECT і повертає заголовки, рядки та час виконання в мілісекундах."""
        try:
            start_time = time.perf_counter()
            with self._get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, params)
                    rows = cur.fetchall()
                    headers = [desc.name for desc in cur.description] if cur.description else []
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            return True, headers, rows, elapsed_ms, ""
        except psycopg.Error as err:
            return False, [], [], 0.0, self._format_db_error(err)

    # ==================== CRUD: AUTHOR ====================
    def get_authors(self, limit: int = 50):
        return self.execute_select(
            "SELECT author_id, full_name FROM public.author ORDER BY author_id ASC LIMIT %s;",
            (limit,),
        )

    def add_author(self, full_name: str):
        return self.execute_write(
            "INSERT INTO public.author (full_name) VALUES (%s);",
            (full_name,),
        )

    def update_author(self, author_id: int, full_name: str):
        return self.execute_write(
            "UPDATE public.author SET full_name = %s WHERE author_id = %s;",
            (full_name, author_id),
        )

    def delete_author(self, author_id: int):
        return self.execute_write(
            "DELETE FROM public.author WHERE author_id = %s;",
            (author_id,),
        )

    # ==================== CRUD: BOOK ====================
    def get_books(self, limit: int = 50):
        return self.execute_select(
            """
            SELECT b.book_id, b.title, b.author_id, a.full_name AS author_name
            FROM public.book b
            JOIN public.author a ON b.author_id = a.author_id
            ORDER BY b.book_id ASC
            LIMIT %s;
            """,
            (limit,),
        )

    def add_book(self, title: str, author_id: int):
        return self.execute_write(
            "INSERT INTO public.book (title, author_id) VALUES (%s, %s);",
            (title, author_id),
        )

    def update_book(self, book_id: int, title: str, author_id: int):
        return self.execute_write(
            "UPDATE public.book SET title = %s, author_id = %s WHERE book_id = %s;",
            (title, author_id, book_id),
        )

    def delete_book(self, book_id: int):
        return self.execute_write(
            "DELETE FROM public.book WHERE book_id = %s;",
            (book_id,),
        )

    # ==================== CRUD: READER ====================
    def get_readers(self, limit: int = 50):
        return self.execute_select(
            "SELECT reader_id, name, email, phone, is_active FROM public.reader ORDER BY reader_id ASC LIMIT %s;",
            (limit,),
        )

    def add_reader(self, name: str, email: str, phone: str, is_active: bool):
        return self.execute_write(
            "INSERT INTO public.reader (name, email, phone, is_active) VALUES (%s, %s, %s, %s);",
            (name, email, phone, is_active),
        )

    def update_reader(self, reader_id: int, name: str, email: str, phone: str, is_active: bool):
        return self.execute_write(
            "UPDATE public.reader SET name = %s, email = %s, phone = %s, is_active = %s WHERE reader_id = %s;",
            (name, email, phone, is_active, reader_id),
        )

    def delete_reader(self, reader_id: int):
        return self.execute_write(
            "DELETE FROM public.reader WHERE reader_id = %s;",
            (reader_id,),
        )

    # ==================== CRUD: BOOK_LOAN ====================
    def get_loans(self, limit: int = 50):
        return self.execute_select(
            """
            SELECT bl.loan_id, bl.reader_id, r.name AS reader_name,
                   bl.book_id, b.title AS book_title,
                   bl.issue_date, bl.due_date, bl.return_date
            FROM public.book_loan bl
            JOIN public.reader r ON bl.reader_id = r.reader_id
            JOIN public.book b ON bl.book_id = b.book_id
            ORDER BY bl.loan_id ASC
            LIMIT %s;
            """,
            (limit,),
        )

    def add_loan(self, reader_id: int, book_id: int, issue_date: str, due_date: str, return_date: Optional[str]):
        return self.execute_write(
            """
            INSERT INTO public.book_loan (reader_id, book_id, issue_date, due_date, return_date)
            VALUES (%s, %s, %s, %s, %s);
            """,
            (reader_id, book_id, issue_date, due_date, return_date),
        )

    def update_loan(self, loan_id: int, reader_id: int, book_id: int, issue_date: str, due_date: str, return_date: Optional[str]):
        return self.execute_write(
            """
            UPDATE public.book_loan
            SET reader_id = %s, book_id = %s, issue_date = %s, due_date = %s, return_date = %s
            WHERE loan_id = %s;
            """,
            (reader_id, book_id, issue_date, due_date, return_date, loan_id),
        )

    def delete_loan(self, loan_id: int):
        return self.execute_write(
            "DELETE FROM public.book_loan WHERE loan_id = %s;",
            (loan_id,),
        )

    # ==================== ПАКЕТНА ГЕНЕРАЦІЯ (SQL) ====================
    def generate_authors(self, count: int):
        query = """
        INSERT INTO public.author (full_name)
        SELECT 
            (ARRAY['Олександр', 'Тарас', 'Іван', 'Леся', 'Ліна', 'Михайло', 'Сергій', 'Оксана', 'Андрій', 'Юрій'])[1 + trunc(random() * 10)::int]
            || ' ' ||
            (ARRAY['Коваленко', 'Шевченко', 'Франко', 'Українка', 'Костенко', 'Коцюбинський', 'Жадан', 'Забужко', 'Андрухович', 'Винничук'])[1 + trunc(random() * 10)::int]
            || ' №' || gs
        FROM generate_series(1, %s) AS gs;
        """
        return self.execute_write(query, (count,))

    def generate_readers(self, count: int):
        query = """
        INSERT INTO public.reader (name, email, phone, is_active)
        SELECT
            (ARRAY['Андрій', 'Марія', 'Дмитро', 'Анна', 'Максим', 'Олена', 'Артем', 'Софія', 'Владислав', 'Дарина'])[1 + trunc(random() * 10)::int]
            || ' ' ||
            (ARRAY['Мельник', 'Бондаренко', 'Ткаченко', 'Кравченко', 'Олійник', 'Шевчук', 'Поліщук', 'Бойко', 'Лисенко', 'Мороз'])[1 + trunc(random() * 10)::int],
            'reader_' || gs || '_' || trunc(extract(epoch FROM clock_timestamp()) * 1000)::bigint || '@library.ua',
            '+380' || lpad((trunc(random() * 899999999 + 100000000)::bigint)::text, 9, '0'),
            (random() > 0.2)
        FROM generate_series(1, %s) AS gs;
        """
        return self.execute_write(query, (count,))

    def generate_books(self, count: int):
        query = """
        INSERT INTO public.book (title, author_id)
        WITH author_ids AS (
            SELECT array_agg(author_id) AS ids FROM public.author
        )
        SELECT
            (ARRAY['Таємниця', 'Хроніки', 'Історія', 'Теорія', 'Алгоритми', 'Легенди', 'Мистецтво', 'Подорож', 'Основи', 'Світ'])[1 + trunc(random() * 10)::int]
            || ' ' ||
            (ARRAY['часу', 'даних', 'коду', 'пам’яті', 'свободи', 'науки', 'майбутнього', 'лісу', 'міста', 'тиші'])[1 + trunc(random() * 10)::int]
            || ' (Видання #' || gs || ')',
            ids[1 + trunc(random() * array_length(ids, 1))::int]
        FROM generate_series(1, %s) AS gs
        CROSS JOIN author_ids
        WHERE array_length(ids, 1) > 0;
        """
        return self.execute_write(query, (count,))

    def generate_loans(self, count: int):
        query = """
        INSERT INTO public.book_loan (reader_id, book_id, issue_date, due_date, return_date)
        WITH 
            r_ids AS (SELECT array_agg(reader_id) AS ids FROM public.reader),
            b_ids AS (SELECT array_agg(book_id) AS ids FROM public.book),
            base AS (
                SELECT
                    r_ids.ids[1 + trunc(random() * array_length(r_ids.ids, 1))::int] AS reader_id,
                    b_ids.ids[1 + trunc(random() * array_length(b_ids.ids, 1))::int] AS book_id,
                    (CURRENT_DATE - trunc(random() * 730)::int) AS issue_date,
                    (7 + trunc(random() * 24)::int) AS loan_days,
                    random() AS ret_prob,
                    (1 + trunc(random() * 25)::int) AS ret_days
                FROM generate_series(1, %s) AS gs
                CROSS JOIN r_ids
                CROSS JOIN b_ids
                WHERE array_length(r_ids.ids, 1) > 0 AND array_length(b_ids.ids, 1) > 0
            )
        SELECT
            reader_id,
            book_id,
            issue_date,
            (issue_date + loan_days) AS due_date,
            CASE WHEN ret_prob < 0.75 THEN (issue_date + ret_days) ELSE NULL END AS return_date
        FROM base;
        """
        return self.execute_write(query, (count,))

    # ==================== ПОШУКОВІ ЗАПИТИ (3+) ====================
    def search_loans_by_date_and_status(self, date_from: str, date_to: str, is_active: bool):
        """Запит 1: Діапазон дат + Boolean (3 таблиці: book_loan, reader, book)."""
        query = """
        SELECT bl.loan_id, r.name AS reader_name, r.is_active, b.title AS book_title,
               bl.issue_date, bl.due_date, bl.return_date
        FROM public.book_loan bl
        JOIN public.reader r ON bl.reader_id = r.reader_id
        JOIN public.book b ON bl.book_id = b.book_id
        WHERE bl.issue_date BETWEEN %s AND %s
          AND r.is_active = %s
        ORDER BY bl.issue_date DESC
        LIMIT 30;
        """
        return self.execute_select(query, (date_from, date_to, is_active))

    def search_books_by_pattern(self, author_pattern: str, title_pattern: str):
        """Запит 2: Пошук за шаблоном ILIKE (3 таблиці: book, author, book_loan)."""
        query = """
        SELECT b.book_id, b.title AS book_title, a.full_name AS author_name,
               COUNT(bl.loan_id) AS total_loans
        FROM public.book b
        JOIN public.author a ON b.author_id = a.author_id
        LEFT JOIN public.book_loan bl ON b.book_id = bl.book_id
        WHERE a.full_name ILIKE %s
          AND b.title ILIKE %s
        GROUP BY b.book_id, b.title, a.full_name
        ORDER BY total_loans DESC, b.title ASC
        LIMIT 30;
        """
        return self.execute_select(query, (f"%{author_pattern}%", f"%{title_pattern}%"))

    def search_reader_stats(self, is_active: bool, date_from: str, date_to: str, min_loans: int):
        """Запит 3: Групування GROUP BY + HAVING + діапазон дат + Boolean (4 таблиці)."""
        query = """
        SELECT r.reader_id, r.name AS reader_name, r.email, r.is_active,
               COUNT(bl.loan_id) AS loans_count,
               COUNT(bl.loan_id) FILTER (WHERE bl.return_date IS NULL) AS unreturned_count
        FROM public.reader r
        JOIN public.book_loan bl ON r.reader_id = bl.reader_id
        JOIN public.book b ON bl.book_id = b.book_id
        JOIN public.author a ON b.author_id = a.author_id
        WHERE r.is_active = %s
          AND bl.issue_date BETWEEN %s AND %s
        GROUP BY r.reader_id, r.name, r.email, r.is_active
        HAVING COUNT(bl.loan_id) >= %s
        ORDER BY loans_count DESC
        LIMIT 30;
        """
        return self.execute_select(query, (is_active, date_from, date_to, min_loans))