import re
import time
from datetime import date
from typing import Optional

from psycopg import errors as pg_errors
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from models.orm_entities import Author, Book, BookLoan, Reader


class OrmDatabaseModel:
    def __init__(self, dsn: str):
        # Перетворюємо рядок підключення на діалект SQLAlchemy + psycopg 3
        if dsn.startswith(("postgresql://", "postgres://", "postgresql+psycopg://")):
            sa_url = re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", dsn, count=1)
        else:
            params = dict(re.findall(r"(\w+)=('[^']*'|\"[^\"]*\"|\S+)", dsn))
            params = {k: v.strip("'\"") for k, v in params.items()}
            sa_url = URL.create(
                drivername="postgresql+psycopg",
                username=params.get("user", "postgres"),
                password=params.get("password", ""),
                host=params.get("host", "localhost"),
                port=int(params["port"]) if params.get("port") else 5432,
                database=params.get("dbname", "postgres"),
            )

        self.engine = create_engine(sa_url, echo=False, future=True)
        self.SessionLocal = sessionmaker(bind=self.engine, expire_on_commit=False)

    @staticmethod
    def _parse_iso_date(value: Optional[str]) -> Optional[date]:
        if value is None or value == "":
            return None
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError(f"Некоректний формат дати '{value}'. Очікується YYYY-MM-DD.") from exc

    @staticmethod
    def _format_orm_error(err: Exception) -> str:
        """Перетворює винятки SQLAlchemy / psycopg на зрозумілі повідомлення для користувача."""
        if isinstance(err, ValueError):
            return str(err)

        orig = getattr(err, "orig", None)
        if isinstance(orig, pg_errors.UniqueViolation):
            return "Помилка унікальності: запис із таким значенням (наприклад, Email) вже існує в базі."
        if isinstance(orig, pg_errors.ForeignKeyViolation):
            return (
                "Помилка посилальної цілісності (Foreign Key): "
                "неможливо виконати операцію через відсутність батьківського запису "
                "або наявність пов'язаних дочірніх записів (обмеження RESTRICT)."
            )
        if isinstance(orig, pg_errors.CheckViolation):
            return "Помилка перевірки значень (CHECK): дані не відповідають умовам (наприклад, дата повернення менша за дату видачі)."
        if isinstance(orig, pg_errors.NotNullViolation):
            return "Помилка обов'язкового поля (NOT NULL): одне з обов'язкових полів не заповнено."
        if isinstance(orig, pg_errors.InvalidTextRepresentation):
            return "Помилка формату даних: введено некоректний тип значення."
        if isinstance(orig, pg_errors.RaiseException):
            return f"Спрацював тригер БД: {orig.diag.message_primary or orig}"

        if isinstance(err, IntegrityError):
            return f"Помилка цілісності даних: {orig or err}"
        if isinstance(err, OperationalError):
            return f"Помилка підключення до БД: {orig or err}"
        if isinstance(err, SQLAlchemyError):
            return f"Помилка SQLAlchemy ORM: {orig or err}"
        return f"Неочікувана помилка: {err}"

    # ==================== CRUD: AUTHOR ====================
    def get_authors(self, limit: int = 50):
        try:
            start = time.perf_counter()
            with Session(self.engine) as session:
                stmt = (
                    select(Author.author_id, Author.full_name)
                    .order_by(Author.author_id.asc())
                    .limit(limit)
                )
                rows = [tuple(r) for r in session.execute(stmt).all()]
            ms = (time.perf_counter() - start) * 1000.0
            return True, ["author_id", "full_name"], rows, ms, ""
        except Exception as err:
            return False, [], [], 0.0, self._format_orm_error(err)

    def add_author(self, full_name: str):
        try:
            with Session(self.engine) as session:
                author = Author(full_name=full_name)
                session.add(author)
                session.commit()
            return True, "Операцію успішно виконано. Зачеплено рядків: 1.", 1
        except Exception as err:
            return False, self._format_orm_error(err), 0

    def update_author(self, author_id: int, full_name: str):
        try:
            with Session(self.engine) as session:
                author = session.get(Author, author_id)
                if author is None:
                    return True, "Операцію успішно виконано. Зачеплено рядків: 0.", 0
                author.full_name = full_name
                session.commit()
            return True, "Операцію успішно виконано. Зачеплено рядків: 1.", 1
        except Exception as err:
            return False, self._format_orm_error(err), 0

    def delete_author(self, author_id: int):
        try:
            with Session(self.engine) as session:
                author = session.get(Author, author_id)
                if author is None:
                    return True, "Операцію успішно виконано. Зачеплено рядків: 0.", 0
                session.delete(author)
                session.commit()
            return True, "Операцію успішно виконано. Зачеплено рядків: 1.", 1
        except Exception as err:
            return False, self._format_orm_error(err), 0

    # ==================== CRUD: BOOK ====================
    def get_books(self, limit: int = 50):
        try:
            start = time.perf_counter()
            with Session(self.engine) as session:
                stmt = (
                    select(
                        Book.book_id,
                        Book.title,
                        Book.author_id,
                        Author.full_name.label("author_name"),
                    )
                    .join(Author, Book.author_id == Author.author_id)
                    .order_by(Book.book_id.asc())
                    .limit(limit)
                )
                rows = [tuple(r) for r in session.execute(stmt).all()]
            ms = (time.perf_counter() - start) * 1000.0
            return True, ["book_id", "title", "author_id", "author_name"], rows, ms, ""
        except Exception as err:
            return False, [], [], 0.0, self._format_orm_error(err)

    def add_book(self, title: str, author_id: int):
        try:
            with Session(self.engine) as session:
                book = Book(title=title, author_id=author_id)
                session.add(book)
                session.commit()
            return True, "Операцію успішно виконано. Зачеплено рядків: 1.", 1
        except Exception as err:
            return False, self._format_orm_error(err), 0

    def update_book(self, book_id: int, title: str, author_id: int):
        try:
            with Session(self.engine) as session:
                book = session.get(Book, book_id)
                if book is None:
                    return True, "Операцію успішно виконано. Зачеплено рядків: 0.", 0
                book.title = title
                book.author_id = author_id
                session.commit()
            return True, "Операцію успішно виконано. Зачеплено рядків: 1.", 1
        except Exception as err:
            return False, self._format_orm_error(err), 0

    def delete_book(self, book_id: int):
        try:
            with Session(self.engine) as session:
                book = session.get(Book, book_id)
                if book is None:
                    return True, "Операцію успішно виконано. Зачеплено рядків: 0.", 0
                session.delete(book)
                session.commit()
            return True, "Операцію успішно виконано. Зачеплено рядків: 1.", 1
        except Exception as err:
            return False, self._format_orm_error(err), 0

    # ==================== CRUD: READER ====================
    def get_readers(self, limit: int = 50):
        try:
            start = time.perf_counter()
            with Session(self.engine) as session:
                stmt = (
                    select(
                        Reader.reader_id,
                        Reader.name,
                        Reader.email,
                        Reader.phone,
                        Reader.is_active,
                    )
                    .order_by(Reader.reader_id.asc())
                    .limit(limit)
                )
                rows = [tuple(r) for r in session.execute(stmt).all()]
            ms = (time.perf_counter() - start) * 1000.0
            return True, ["reader_id", "name", "email", "phone", "is_active"], rows, ms, ""
        except Exception as err:
            return False, [], [], 0.0, self._format_orm_error(err)

    def add_reader(self, name: str, email: str, phone: str, is_active: bool):
        try:
            with Session(self.engine) as session:
                reader = Reader(name=name, email=email, phone=phone, is_active=is_active)
                session.add(reader)
                session.commit()
            return True, "Операцію успішно виконано. Зачеплено рядків: 1.", 1
        except Exception as err:
            return False, self._format_orm_error(err), 0

    def update_reader(self, reader_id: int, name: str, email: str, phone: str, is_active: bool):
        try:
            with Session(self.engine) as session:
                reader = session.get(Reader, reader_id)
                if reader is None:
                    return True, "Операцію успішно виконано. Зачеплено рядків: 0.", 0
                reader.name = name
                reader.email = email
                reader.phone = phone
                reader.is_active = is_active
                session.commit()
            return True, "Операцію успішно виконано. Зачеплено рядків: 1.", 1
        except Exception as err:
            return False, self._format_orm_error(err), 0

    def delete_reader(self, reader_id: int):
        try:
            with Session(self.engine) as session:
                reader = session.get(Reader, reader_id)
                if reader is None:
                    return True, "Операцію успішно виконано. Зачеплено рядків: 0.", 0
                session.delete(reader)
                session.commit()
            return True, "Операцію успішно виконано. Зачеплено рядків: 1.", 1
        except Exception as err:
            return False, self._format_orm_error(err), 0

    # ==================== CRUD: BOOK_LOAN ====================
    def get_loans(self, limit: int = 50):
        try:
            start = time.perf_counter()
            with Session(self.engine) as session:
                stmt = (
                    select(
                        BookLoan.loan_id,
                        BookLoan.reader_id,
                        Reader.name.label("reader_name"),
                        BookLoan.book_id,
                        Book.title.label("book_title"),
                        BookLoan.issue_date,
                        BookLoan.due_date,
                        BookLoan.return_date,
                    )
                    .join(Reader, BookLoan.reader_id == Reader.reader_id)
                    .join(Book, BookLoan.book_id == Book.book_id)
                    .order_by(BookLoan.loan_id.asc())
                    .limit(limit)
                )
                rows = [tuple(r) for r in session.execute(stmt).all()]
            ms = (time.perf_counter() - start) * 1000.0
            headers = [
                "loan_id",
                "reader_id",
                "reader_name",
                "book_id",
                "book_title",
                "issue_date",
                "due_date",
                "return_date",
            ]
            return True, headers, rows, ms, ""
        except Exception as err:
            return False, [], [], 0.0, self._format_orm_error(err)

    def add_loan(
        self,
        reader_id: int,
        book_id: int,
        issue_date: str,
        due_date: str,
        return_date: Optional[str],
    ):
        try:
            d_issue = self._parse_iso_date(issue_date)
            d_due = self._parse_iso_date(due_date)
            d_ret = self._parse_iso_date(return_date)
            with Session(self.engine) as session:
                loan = BookLoan(
                    reader_id=reader_id,
                    book_id=book_id,
                    issue_date=d_issue,
                    due_date=d_due,
                    return_date=d_ret,
                )
                session.add(loan)
                session.commit()
            return True, "Операцію успішно виконано. Зачеплено рядків: 1.", 1
        except Exception as err:
            return False, self._format_orm_error(err), 0

    def update_loan(
        self,
        loan_id: int,
        reader_id: int,
        book_id: int,
        issue_date: str,
        due_date: str,
        return_date: Optional[str],
    ):
        try:
            d_issue = self._parse_iso_date(issue_date)
            d_due = self._parse_iso_date(due_date)
            d_ret = self._parse_iso_date(return_date)
            with Session(self.engine) as session:
                loan = session.get(BookLoan, loan_id)
                if loan is None:
                    return True, "Операцію успішно виконано. Зачеплено рядків: 0.", 0
                loan.reader_id = reader_id
                loan.book_id = book_id
                loan.issue_date = d_issue
                loan.due_date = d_due
                loan.return_date = d_ret
                session.commit()
            return True, "Операцію успішно виконано. Зачеплено рядків: 1.", 1
        except Exception as err:
            return False, self._format_orm_error(err), 0

    def delete_loan(self, loan_id: int):
        try:
            with Session(self.engine) as session:
                loan = session.get(BookLoan, loan_id)
                if loan is None:
                    return True, "Операцію успішно виконано. Зачеплено рядків: 0.", 0
                session.delete(loan)
                session.commit()
            return True, "Операцію успішно виконано. Зачеплено рядків: 1.", 1
        except Exception as err:
            return False, self._format_orm_error(err), 0

    # ==================== ПАКЕТНА ГЕНЕРАЦІЯ (залишається SQL-операцією PostgreSQL) ====================
    def _execute_raw_write(self, sql: str, params: dict) -> tuple[bool, str, int]:
        try:
            with Session(self.engine) as session:
                result = session.execute(text(sql), params)
                affected = result.rowcount or 0
                session.commit()
            return True, f"Операцію успішно виконано. Зачеплено рядків: {affected}.", affected
        except Exception as err:
            return False, self._format_orm_error(err), 0

    def generate_authors(self, count: int):
        query = """
        INSERT INTO public.author (full_name)
        SELECT 
            (ARRAY['Олександр', 'Тарас', 'Іван', 'Леся', 'Ліна', 'Михайло', 'Сергій', 'Оксана', 'Андрій', 'Юрій'])[1 + trunc(random() * 10)::int]
            || ' ' ||
            (ARRAY['Коваленко', 'Шевченко', 'Франко', 'Українка', 'Костенко', 'Коцюбинський', 'Жадан', 'Забужко', 'Андрухович', 'Винничук'])[1 + trunc(random() * 10)::int]
            || ' №' || gs
        FROM generate_series(1, :cnt) AS gs;
        """
        return self._execute_raw_write(query, {"cnt": count})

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
        FROM generate_series(1, :cnt) AS gs;
        """
        return self._execute_raw_write(query, {"cnt": count})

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
        FROM generate_series(1, :cnt) AS gs
        CROSS JOIN author_ids
        WHERE array_length(ids, 1) > 0;
        """
        return self._execute_raw_write(query, {"cnt": count})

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
                FROM generate_series(1, :cnt) AS gs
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
        return self._execute_raw_write(query, {"cnt": count})

    # ==================== ПОШУКОВІ ЗАПИТИ (ORM select) ====================
    def search_loans_by_date_and_status(self, date_from: str, date_to: str, is_active: bool):
        """Запит 1: Діапазон дат + Boolean (3 таблиці: book_loan, reader, book)."""
        try:
            d_from = self._parse_iso_date(date_from)
            d_to = self._parse_iso_date(date_to)
            start = time.perf_counter()
            with Session(self.engine) as session:
                stmt = (
                    select(
                        BookLoan.loan_id,
                        Reader.name.label("reader_name"),
                        Reader.is_active,
                        Book.title.label("book_title"),
                        BookLoan.issue_date,
                        BookLoan.due_date,
                        BookLoan.return_date,
                    )
                    .join(Reader, BookLoan.reader_id == Reader.reader_id)
                    .join(Book, BookLoan.book_id == Book.book_id)
                    .where(
                        BookLoan.issue_date.between(d_from, d_to),
                        Reader.is_active == is_active,
                    )
                    .order_by(BookLoan.issue_date.desc())
                    .limit(30)
                )
                rows = [tuple(r) for r in session.execute(stmt).all()]
            ms = (time.perf_counter() - start) * 1000.0
            headers = [
                "loan_id",
                "reader_name",
                "is_active",
                "book_title",
                "issue_date",
                "due_date",
                "return_date",
            ]
            return True, headers, rows, ms, ""
        except Exception as err:
            return False, [], [], 0.0, self._format_orm_error(err)

    def search_books_by_pattern(self, author_pattern: str, title_pattern: str):
        """Запит 2: Пошук за шаблоном ILIKE (3 таблиці: book, author, book_loan)."""
        try:
            start = time.perf_counter()
            with Session(self.engine) as session:
                total_loans_col = func.count(BookLoan.loan_id).label("total_loans")
                stmt = (
                    select(
                        Book.book_id,
                        Book.title.label("book_title"),
                        Author.full_name.label("author_name"),
                        total_loans_col,
                    )
                    .join(Author, Book.author_id == Author.author_id)
                    .outerjoin(BookLoan, Book.book_id == BookLoan.book_id)
                    .where(
                        Author.full_name.ilike(f"%{author_pattern}%"),
                        Book.title.ilike(f"%{title_pattern}%"),
                    )
                    .group_by(Book.book_id, Book.title, Author.full_name)
                    .order_by(total_loans_col.desc(), Book.title.asc())
                    .limit(30)
                )
                rows = [tuple(r) for r in session.execute(stmt).all()]
            ms = (time.perf_counter() - start) * 1000.0
            headers = ["book_id", "book_title", "author_name", "total_loans"]
            return True, headers, rows, ms, ""
        except Exception as err:
            return False, [], [], 0.0, self._format_orm_error(err)

    def search_reader_stats(self, is_active: bool, date_from: str, date_to: str, min_loans: int):
        """Запит 3: Групування GROUP BY + HAVING + діапазон дат + Boolean (4 таблиці)."""
        try:
            d_from = self._parse_iso_date(date_from)
            d_to = self._parse_iso_date(date_to)
            start = time.perf_counter()
            with Session(self.engine) as session:
                loans_count_col = func.count(BookLoan.loan_id).label("loans_count")
                unreturned_col = (
                    func.count(BookLoan.loan_id)
                    .filter(BookLoan.return_date.is_(None))
                    .label("unreturned_count")
                )
                stmt = (
                    select(
                        Reader.reader_id,
                        Reader.name.label("reader_name"),
                        Reader.email,
                        Reader.is_active,
                        loans_count_col,
                        unreturned_col,
                    )
                    .join(BookLoan, Reader.reader_id == BookLoan.reader_id)
                    .join(Book, BookLoan.book_id == Book.book_id)
                    .join(Author, Book.author_id == Author.author_id)
                    .where(
                        Reader.is_active == is_active,
                        BookLoan.issue_date.between(d_from, d_to),
                    )
                    .group_by(Reader.reader_id, Reader.name, Reader.email, Reader.is_active)
                    .having(func.count(BookLoan.loan_id) >= min_loans)
                    .order_by(loans_count_col.desc())
                    .limit(30)
                )
                rows = [tuple(r) for r in session.execute(stmt).all()]
            ms = (time.perf_counter() - start) * 1000.0
            headers = [
                "reader_id",
                "reader_name",
                "email",
                "is_active",
                "loans_count",
                "unreturned_count",
            ]
            return True, headers, rows, ms, ""
        except Exception as err:
            return False, [], [], 0.0, self._format_orm_error(err)