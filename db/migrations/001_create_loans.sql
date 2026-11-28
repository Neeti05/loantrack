-- 001: create the loans table.
-- Applied once by the backend migration runner (see backend/app/migrations.py).
-- Business rules are enforced here as CHECK constraints as well as in the API,
-- so invalid data cannot enter the table even through direct SQL.

CREATE TABLE loans (
    id              BIGSERIAL       PRIMARY KEY,
    borrower_name   VARCHAR(100)    NOT NULL CHECK (length(trim(borrower_name)) > 0),
    amount          NUMERIC(12, 2)  NOT NULL CHECK (amount > 0),
    interest_rate   NUMERIC(5, 2)   NOT NULL CHECK (interest_rate >= 0 AND interest_rate <= 100),
    term_months     INTEGER         NOT NULL CHECK (term_months BETWEEN 1 AND 480),
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX idx_loans_created_at ON loans (created_at DESC);
