# Лабораторна робота № 2 — ORM (SQLAlchemy), індекси (Hash, BRIN) та тригери PostgreSQL

**Виконав:** студент групи КВ-41 Семенко Святослав Сергійович  
**Варіант:** № 15  
**Звіт у Google Docs:** [Переглянути звіт з ЛР № 2](<ПОСИЛАННЯ_НА_GOOGLE_DOCS>)

## Короткий опис завдання (Варіант № 15)
1. **Модернізація застосунку (ORM SQLAlchemy 2.x):**
   - Реалізовано декларативні моделі сутностей (`models/orm_entities.py`) та рівень доступу до даних `OrmDatabaseModel` (`models/orm_model.py`) із використанням SQLAlchemy 2.x та драйвера `psycopg 3`.
   - Додано вибір режиму роботи під час запуску (`1 — SQL (psycopg)`, `2 — ORM (SQLAlchemy)`) у `library_rgr.py` без зміни шарів `ConsoleView` та `MainController`.
2. **Оптимізація запитів індексами PostgreSQL (`sql/lab2_indexes_and_trigger.sql`):**
   - Створено та протестовано за допомогою `EXPLAIN (ANALYZE, BUFFERS)` індекс типу **Hash** (`idx_book_loan_reader_hash`) для пошуку за точною рівністю `reader_id` (прискорення з ~77.3 мс до ~0.19 мс).
   - Створено та протестовано індекс типу **BRIN** (`idx_book_loan_archive_date_brin`) для діапазонного пошуку за датою видачі `issue_date` на відсортованій таблиці `book_loan_archive` (зменшення кількості зчитаних буферів із 1905 до 104).
3. **Серверний тригер PL/pgSQL (`sql/lab2_indexes_and_trigger.sql`):**
   - Реалізовано тригер `trg_reader_before_delete_update` типу `BEFORE DELETE OR UPDATE` для таблиці `public.reader` із блокуванням видалення боржників, автоматичною нормалізацією `email` та записом історії змін у таблицю журналу `public.reader_audit_log`.
