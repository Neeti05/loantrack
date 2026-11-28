-- 002: seed sample loans (fictional borrowers, dummy data).

INSERT INTO loans (borrower_name, amount, interest_rate, term_months) VALUES
    ('Aarav Sharma',   250000.00,  8.50,  60),
    ('Priya Patel',     75000.00, 11.25,  24),
    ('Rohan Mehta',   1200000.00,  7.10, 240),
    ('Ananya Iyer',     40000.00, 13.00,  12),
    ('Vikram Singh',   500000.00,  9.75, 120),
    ('Sneha Reddy',    150000.00, 10.40,  36);
