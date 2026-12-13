-- ============================================================================
-- Лабораторна робота № 2 (Варіант 15)
-- СКБД PostgreSQL: Індекси (Hash, BRIN) та тригер BEFORE DELETE, UPDATE
-- ============================================================================

-- 1. Дослідження Hash-індексу (пошук за точною рівністю reader_id)
CREATE INDEX IF NOT EXISTS idx_book_loan_reader_hash
ON public.book_loan USING hash (reader_id);

EXPLAIN (ANALYZE, BUFFERS)
SELECT loan_id, book_id, issue_date, return_date
FROM public.book_loan
WHERE reader_id = 150;

-- 2. Дослідження BRIN-індексу (діапазонний пошук за issue_date)
CREATE TABLE IF NOT EXISTS public.book_loan_archive AS
SELECT * FROM public.book_loan
ORDER BY issue_date ASC;

CREATE INDEX IF NOT EXISTS idx_book_loan_archive_date_brin
ON public.book_loan_archive USING brin (issue_date);

EXPLAIN (ANALYZE, BUFFERS)
SELECT *
FROM public.book_loan_archive
WHERE issue_date BETWEEN DATE '2026-11-01' AND DATE '2026-12-01'
ORDER BY issue_date DESC;

-- 3. Таблиця аудиту та тригер BEFORE DELETE OR UPDATE на public.reader
CREATE TABLE IF NOT EXISTS public.reader_audit_log (
    audit_id   SERIAL PRIMARY KEY,
    operation  VARCHAR(10) NOT NULL,
    reader_id  INTEGER NOT NULL,
    old_name   VARCHAR(150),
    new_name   VARCHAR(150),
    old_email  VARCHAR(150),
    new_email  VARCHAR(150),
    changed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    changed_by TEXT NOT NULL DEFAULT current_user
);

CREATE OR REPLACE FUNCTION public.trg_reader_before_mod_fn()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_active_loans INTEGER;
BEGIN
    IF TG_OP = 'DELETE' THEN
        SELECT COUNT(*)
        INTO v_active_loans
        FROM public.book_loan
        WHERE reader_id = OLD.reader_id
          AND return_date IS NULL;

        IF v_active_loans > 0 THEN
            RAISE EXCEPTION
                'Видалення заборонено: читач ID=% (%) має % неповернутих книг(и).',
                OLD.reader_id, OLD.full_name, v_active_loans;
        END IF;

        INSERT INTO public.reader_audit_log (
            operation, reader_id, old_name, old_email
        )
        VALUES (
            'DELETE', OLD.reader_id, OLD.full_name, OLD.email
        );

        RETURN OLD;

    ELSIF TG_OP = 'UPDATE' THEN
        NEW.full_name := trim(NEW.full_name);
        IF NEW.email IS NOT NULL THEN
            NEW.email := lower(trim(NEW.email));
        END IF;

        INSERT INTO public.reader_audit_log (
            operation, reader_id,
            old_name, new_name,
            old_email, new_email
        )
        VALUES (
            'UPDATE', OLD.reader_id,
            OLD.full_name, NEW.full_name,
            OLD.email, NEW.email
        );

        RETURN NEW;
    END IF;

    RETURN NULL;
END;
$$;

DROP TRIGGER IF EXISTS trg_reader_before_delete_update ON public.reader;

CREATE TRIGGER trg_reader_before_delete_update
BEFORE DELETE OR UPDATE ON public.reader
FOR EACH ROW
EXECUTE FUNCTION public.trg_reader_before_mod_fn();