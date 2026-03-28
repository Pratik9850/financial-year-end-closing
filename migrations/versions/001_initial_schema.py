"""Initial schema

Revision ID: 001
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- accounts ---
    op.create_table(
        "accounts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(20), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("account_type", sa.Enum("ASSET", "LIABILITY", "EQUITY", "REVENUE", "EXPENSE", name="accounttype"), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("is_system", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("parent_id", sa.Integer(), nullable=True),
        sa.Column("normal_balance", sa.String(10), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["parent_id"], ["accounts.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_accounts_code", "accounts", ["code"], unique=True)
    op.create_index("ix_accounts_id", "accounts", ["id"])

    # --- fiscal_periods ---
    op.create_table(
        "fiscal_periods",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("fiscal_year", sa.Integer(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.Enum("OPEN", "CLOSING", "CLOSED", "ARCHIVED", name="periodstatus"), nullable=False, server_default="OPEN"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("closed_at", sa.DateTime(), nullable=True),
        sa.Column("closed_by", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_fiscal_periods_fiscal_year", "fiscal_periods", ["fiscal_year"])
    op.create_index("ix_fiscal_periods_id", "fiscal_periods", ["id"])

    # --- journal_entries ---
    op.create_table(
        "journal_entries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("entry_number", sa.String(50), nullable=False),
        sa.Column("fiscal_period_id", sa.Integer(), nullable=False),
        sa.Column("entry_date", sa.Date(), nullable=False),
        sa.Column("entry_type", sa.Enum("REGULAR", "ADJUSTING", "CLOSING", "REVERSING", name="entrytype"), nullable=False, server_default="REGULAR"),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("reference", sa.String(100), nullable=True),
        sa.Column("is_posted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("posted_at", sa.DateTime(), nullable=True),
        sa.Column("posted_by", sa.String(255), nullable=True),
        sa.Column("created_by", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["fiscal_period_id"], ["fiscal_periods.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_journal_entries_entry_number", "journal_entries", ["entry_number"], unique=True)
    op.create_index("ix_journal_entries_id", "journal_entries", ["id"])

    # --- journal_entry_lines ---
    op.create_table(
        "journal_entry_lines",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("journal_entry_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("debit_amount", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("credit_amount", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"]),
        sa.ForeignKeyConstraint(["journal_entry_id"], ["journal_entries.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_journal_entry_lines_id", "journal_entry_lines", ["id"])

    # --- closing_runs ---
    op.create_table(
        "closing_runs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("fiscal_period_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.Enum("PENDING", "IN_PROGRESS", "COMPLETED", "FAILED", "ROLLED_BACK", name="closingstatus"), nullable=False, server_default="PENDING"),
        sa.Column("initiated_by", sa.String(255), nullable=True),
        sa.Column("pre_closing_trial_balance", postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column("post_closing_trial_balance", postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column("income_statement", postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column("balance_sheet", postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column("closing_entry_ids", postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column("net_income", sa.String(50), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["fiscal_period_id"], ["fiscal_periods.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_closing_runs_id", "closing_runs", ["id"])

    # Seed default chart of accounts
    op.execute("""
        INSERT INTO accounts (code, name, account_type, normal_balance, is_active, is_system, created_at, updated_at) VALUES
        ('1000', 'Cash and Cash Equivalents', 'ASSET', 'DEBIT', true, false, NOW(), NOW()),
        ('1100', 'Accounts Receivable', 'ASSET', 'DEBIT', true, false, NOW(), NOW()),
        ('1200', 'Inventory', 'ASSET', 'DEBIT', true, false, NOW(), NOW()),
        ('1500', 'Property, Plant & Equipment', 'ASSET', 'DEBIT', true, false, NOW(), NOW()),
        ('2000', 'Accounts Payable', 'LIABILITY', 'CREDIT', true, false, NOW(), NOW()),
        ('2100', 'Accrued Liabilities', 'LIABILITY', 'CREDIT', true, false, NOW(), NOW()),
        ('2500', 'Long-Term Debt', 'LIABILITY', 'CREDIT', true, false, NOW(), NOW()),
        ('3000', 'Common Stock', 'EQUITY', 'CREDIT', true, false, NOW(), NOW()),
        ('3800', 'Income Summary', 'EQUITY', 'CREDIT', true, true, NOW(), NOW()),
        ('3900', 'Retained Earnings', 'EQUITY', 'CREDIT', true, true, NOW(), NOW()),
        ('4000', 'Sales Revenue', 'REVENUE', 'CREDIT', true, false, NOW(), NOW()),
        ('4100', 'Service Revenue', 'REVENUE', 'CREDIT', true, false, NOW(), NOW()),
        ('5000', 'Cost of Goods Sold', 'EXPENSE', 'DEBIT', true, false, NOW(), NOW()),
        ('5100', 'Salaries Expense', 'EXPENSE', 'DEBIT', true, false, NOW(), NOW()),
        ('5200', 'Rent Expense', 'EXPENSE', 'DEBIT', true, false, NOW(), NOW()),
        ('5300', 'Utilities Expense', 'EXPENSE', 'DEBIT', true, false, NOW(), NOW()),
        ('5400', 'Depreciation Expense', 'EXPENSE', 'DEBIT', true, false, NOW(), NOW()),
        ('5500', 'Marketing Expense', 'EXPENSE', 'DEBIT', true, false, NOW(), NOW())
    """)


def downgrade() -> None:
    op.drop_table("closing_runs")
    op.drop_table("journal_entry_lines")
    op.drop_table("journal_entries")
    op.drop_table("fiscal_periods")
    op.drop_table("accounts")
    op.execute("DROP TYPE IF EXISTS accounttype")
    op.execute("DROP TYPE IF EXISTS periodstatus")
    op.execute("DROP TYPE IF EXISTS entrytype")
    op.execute("DROP TYPE IF EXISTS closingstatus")
