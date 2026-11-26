from models.database_model import DatabaseModel
from views.console_view import ConsoleView


class MainController:
    def __init__(self, model: DatabaseModel, view: ConsoleView):
        self.model = model
        self.view = view

    @staticmethod
    def _parse_int(value: str, field_name: str) -> int:
        try:
            return int(value)
        except ValueError:
            raise ValueError(f"Поле '{field_name}' має бути цілим числом.")

    @staticmethod
    def _parse_bool(value: str) -> bool:
        val = value.lower()
        if val in ("true", "t", "1", "так", "y", "yes"):
            return True
        if val in ("false", "f", "0", "ні", "n", "no"):
            return False
        raise ValueError("Введіть логічне значення: True або False (1 / 0).")

    def run(self):
        while True:
            self.view.show_main_menu()
            choice = self.view.prompt("Оберіть пункт меню: ")

            if choice == "1":
                self._handle_authors()
            elif choice == "2":
                self._handle_books()
            elif choice == "3":
                self._handle_readers()
            elif choice == "4":
                self._handle_loans()
            elif choice == "5":
                self._handle_generation()
            elif choice == "6":
                self._handle_search()
            elif choice == "0":
                print("Роботу завершено.")
                break
            else:
                self.view.show_message("Невідома команда. Спробуйте ще раз.", is_error=True)

    # ==================== AUTHORS ====================
    def _handle_authors(self):
        while True:
            self.view.show_crud_menu("АВТОРИ (author)")
            choice = self.view.prompt("Ваш вибір: ")
            if choice == "0":
                break
            try:
                if choice == "1":
                    ok, headers, rows, ms, err = self.model.get_authors()
                    if ok:
                        self.view.show_table(headers, rows, ms)
                    else:
                        self.view.show_message(err, is_error=True)
                elif choice == "2":
                    name = self.view.prompt("Введіть ПІБ автора: ")
                    if not name:
                        raise ValueError("ПІБ автора не може бути порожнім.")
                    ok, msg, _ = self.model.add_author(name)
                    self.view.show_message(msg, is_error=not ok)
                elif choice == "3":
                    author_id = self._parse_int(self.view.prompt("Введіть ID автора: "), "ID автора")
                    name = self.view.prompt("Введіть нове ПІБ автора: ")
                    if not name:
                        raise ValueError("ПІБ автора не може бути порожнім.")
                    ok, msg, _ = self.model.update_author(author_id, name)
                    self.view.show_message(msg, is_error=not ok)
                elif choice == "4":
                    author_id = self._parse_int(self.view.prompt("Введіть ID автора для видалення: "), "ID автора")
                    ok, msg, _ = self.model.delete_author(author_id)
                    self.view.show_message(msg, is_error=not ok)
            except ValueError as e:
                self.view.show_message(str(e), is_error=True)

    # ==================== BOOKS ====================
    def _handle_books(self):
        while True:
            self.view.show_crud_menu("КНИГИ (book)")
            choice = self.view.prompt("Ваш вибір: ")
            if choice == "0":
                break
            try:
                if choice == "1":
                    ok, headers, rows, ms, err = self.model.get_books()
                    if ok:
                        self.view.show_table(headers, rows, ms)
                    else:
                        self.view.show_message(err, is_error=True)
                elif choice == "2":
                    title = self.view.prompt("Введіть назву книги: ")
                    if not title:
                        raise ValueError("Назва книги не може бути порожньою.")
                    author_id = self._parse_int(self.view.prompt("Введіть ID автора: "), "ID автора")
                    ok, msg, _ = self.model.add_book(title, author_id)
                    self.view.show_message(msg, is_error=not ok)
                elif choice == "3":
                    book_id = self._parse_int(self.view.prompt("Введіть ID книги: "), "ID книги")
                    title = self.view.prompt("Введіть нову назву книги: ")
                    author_id = self._parse_int(self.view.prompt("Введіть новий ID автора: "), "ID автора")
                    ok, msg, _ = self.model.update_book(book_id, title, author_id)
                    self.view.show_message(msg, is_error=not ok)
                elif choice == "4":
                    book_id = self._parse_int(self.view.prompt("Введіть ID книги для видалення: "), "ID книги")
                    ok, msg, _ = self.model.delete_book(book_id)
                    self.view.show_message(msg, is_error=not ok)
            except ValueError as e:
                self.view.show_message(str(e), is_error=True)

    # ==================== READERS ====================
    def _handle_readers(self):
        while True:
            self.view.show_crud_menu("ЧИТАЧІ (reader)")
            choice = self.view.prompt("Ваш вибір: ")
            if choice == "0":
                break
            try:
                if choice == "1":
                    ok, headers, rows, ms, err = self.model.get_readers()
                    if ok:
                        self.view.show_table(headers, rows, ms)
                    else:
                        self.view.show_message(err, is_error=True)
                elif choice == "2":
                    name = self.view.prompt("ПІБ читача: ")
                    email = self.view.prompt("Email читача: ")
                    phone = self.view.prompt("Телефон читача: ")
                    is_active = self._parse_bool(self.view.prompt("Активний абонемент (True/False): "))
                    if not (name and email and phone):
                        raise ValueError("Усі текстові поля мають бути заповнені.")
                    ok, msg, _ = self.model.add_reader(name, email, phone, is_active)
                    self.view.show_message(msg, is_error=not ok)
                elif choice == "3":
                    reader_id = self._parse_int(self.view.prompt("ID читача: "), "ID читача")
                    name = self.view.prompt("Нове ПІБ читача: ")
                    email = self.view.prompt("Новий Email: ")
                    phone = self.view.prompt("Новий телефон: ")
                    is_active = self._parse_bool(self.view.prompt("Активний абонемент (True/False): "))
                    ok, msg, _ = self.model.update_reader(reader_id, name, email, phone, is_active)
                    self.view.show_message(msg, is_error=not ok)
                elif choice == "4":
                    reader_id = self._parse_int(self.view.prompt("ID читача для видалення: "), "ID читача")
                    ok, msg, _ = self.model.delete_reader(reader_id)
                    self.view.show_message(msg, is_error=not ok)
            except ValueError as e:
                self.view.show_message(str(e), is_error=True)

    # ==================== BOOK LOANS ====================
    def _handle_loans(self):
        while True:
            self.view.show_crud_menu("ВИДАЧІ КНИГ (book_loan)")
            choice = self.view.prompt("Ваш вибір: ")
            if choice == "0":
                break
            try:
                if choice == "1":
                    ok, headers, rows, ms, err = self.model.get_loans()
                    if ok:
                        self.view.show_table(headers, rows, ms)
                    else:
                        self.view.show_message(err, is_error=True)
                elif choice == "2":
                    reader_id = self._parse_int(self.view.prompt("ID читача: "), "ID читача")
                    book_id = self._parse_int(self.view.prompt("ID книги: "), "ID книги")
                    issue_date = self.view.prompt("Дата видачі (YYYY-MM-DD): ")
                    due_date = self.view.prompt("Планова дата повернення (YYYY-MM-DD): ")
                    ret_raw = self.view.prompt("Фактична дата повернення (YYYY-MM-DD або Enter якщо на руках): ")
                    return_date = ret_raw if ret_raw else None
                    ok, msg, _ = self.model.add_loan(reader_id, book_id, issue_date, due_date, return_date)
                    self.view.show_message(msg, is_error=not ok)
                elif choice == "3":
                    loan_id = self._parse_int(self.view.prompt("ID видачі: "), "ID видачі")
                    reader_id = self._parse_int(self.view.prompt("ID читача: "), "ID читача")
                    book_id = self._parse_int(self.view.prompt("ID книги: "), "ID книги")
                    issue_date = self.view.prompt("Дата видачі (YYYY-MM-DD): ")
                    due_date = self.view.prompt("Планова дата повернення (YYYY-MM-DD): ")
                    ret_raw = self.view.prompt("Фактична дата повернення (YYYY-MM-DD або Enter для NULL): ")
                    return_date = ret_raw if ret_raw else None
                    ok, msg, _ = self.model.update_loan(loan_id, reader_id, book_id, issue_date, due_date, return_date)
                    self.view.show_message(msg, is_error=not ok)
                elif choice == "4":
                    loan_id = self._parse_int(self.view.prompt("ID видачі для видалення: "), "ID видачі")
                    ok, msg, _ = self.model.delete_loan(loan_id)
                    self.view.show_message(msg, is_error=not ok)
            except ValueError as e:
                self.view.show_message(str(e), is_error=True)

    # ==================== GENERATION ====================
    def _handle_generation(self):
        while True:
            self.view.show_generation_menu()
            choice = self.view.prompt("Ваш вибір: ")
            if choice == "0":
                break
            try:
                count = self._parse_int(self.view.prompt("Введіть кількість записів для генерації: "), "Кількість")
                if count <= 0:
                    raise ValueError("Кількість записів має бути більшою за 0.")

                if choice == "1":
                    ok, msg, _ = self.model.generate_authors(count)
                elif choice == "2":
                    ok, msg, _ = self.model.generate_readers(count)
                elif choice == "3":
                    ok, msg, _ = self.model.generate_books(count)
                elif choice == "4":
                    ok, msg, _ = self.model.generate_loans(count)
                else:
                    self.view.show_message("Невідомий пункт.", is_error=True)
                    continue

                self.view.show_message(msg, is_error=not ok)
            except ValueError as e:
                self.view.show_message(str(e), is_error=True)

    # ==================== SEARCH ====================
    def _handle_search(self):
        while True:
            self.view.show_search_menu()
            choice = self.view.prompt("Ваш вибір: ")
            if choice == "0":
                break
            try:
                if choice == "1":
                    d_from = self.view.prompt("Дата видачі ВІД (YYYY-MM-DD): ")
                    d_to = self.view.prompt("Дата видачі ДО (YYYY-MM-DD): ")
                    is_active = self._parse_bool(self.view.prompt("Статус читача (True/False): "))
                    ok, headers, rows, ms, err = self.model.search_loans_by_date_and_status(d_from, d_to, is_active)
                elif choice == "2":
                    author_pat = self.view.prompt("Шаблон ПІБ автора (наприклад, Шевченко): ")
                    title_pat = self.view.prompt("Шаблон назви книги (наприклад, Історія): ")
                    ok, headers, rows, ms, err = self.model.search_books_by_pattern(author_pat, title_pat)
                elif choice == "3":
                    is_active = self._parse_bool(self.view.prompt("Статус читача (True/False): "))
                    d_from = self.view.prompt("Дата видачі ВІД (YYYY-MM-DD): ")
                    d_to = self.view.prompt("Дата видачі ДО (YYYY-MM-DD): ")
                    min_loans = self._parse_int(self.view.prompt("Мінімальна кількість узятих книг: "), "Мінімум книг")
                    ok, headers, rows, ms, err = self.model.search_reader_stats(is_active, d_from, d_to, min_loans)
                else:
                    self.view.show_message("Невідомий пункт.", is_error=True)
                    continue

                if ok:
                    self.view.show_table(headers, rows, ms)
                else:
                    self.view.show_message(err, is_error=True)
            except ValueError as e:
                self.view.show_message(str(e), is_error=True)