# GreenLeaf Library — Entity Relationship Diagram

This diagram reflects the schema defined in [`schema.sql`](./schema.sql).

```mermaid
erDiagram
    STUDENTS ||--o{ TRANSACTIONS : borrows
    BOOKS ||--o{ TRANSACTIONS : "is issued in"

    ADMINS {
        int admin_id PK
        varchar username
        varchar password_hash
        varchar full_name
    }

    STUDENTS {
        int student_id PK
        varchar roll_number
        varchar full_name
        varchar email
        varchar phone
        varchar department
        int year_of_study
        varchar password_hash
        boolean is_active
    }

    BOOKS {
        int book_id PK
        varchar isbn
        varchar title
        varchar author
        varchar publisher
        year year_published
        varchar genre
        int total_copies
        int available_copies
    }

    TRANSACTIONS {
        int transaction_id PK
        int student_id FK
        int book_id FK
        date issued_date
        date due_date
        date returned_date
        decimal fine_amount
        boolean fine_paid
        enum status
    }

    FINE_CONFIG {
        int config_id PK
        decimal fine_per_day
        int max_borrow_days
    }
```

## Relationships

- **STUDENTS → TRANSACTIONS** (one-to-many): a student can have multiple borrowing records over time.
- **BOOKS → TRANSACTIONS** (one-to-many): a book can appear in multiple transactions across its lifetime (issued, returned, re-issued).
- **ADMINS** and **FINE_CONFIG** are standalone tables with no foreign key relationships — admins handle authentication only, and `fine_config` is a single-row settings table read by the application to calculate fines and loan periods.

## Notes

- `TRANSACTIONS` is the central junction table linking a student to a book at a point in time, while tracking the full loan lifecycle (`issued` → `returned` / `overdue`) and fine calculation.
- `password_hash` columns store SHA-256 hashed passwords — plaintext passwords are never stored.
- `available_copies` on `BOOKS` is decremented on issue and incremented on return, kept in sync via application logic in `db.py`.
