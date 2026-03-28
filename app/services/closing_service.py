"""
Year-End Closing Service

Implements the standard accounting year-end close process:
  Step 1 - Generate Pre-Closing Trial Balance
  Step 2 - Post Closing Entry 1: Close Revenue accounts → Income Summary
  Step 3 - Post Closing Entry 2: Close Expense accounts → Income Summary
  Step 4 - Post Closing Entry 3: Close Income Summary → Retained Earnings
  Step 5 - Generate Post-Closing Trial Balance
  Step 6 - Snapshot Income Statement & Balance Sheet
  Step 7 - Mark Fiscal Period as CLOSED
"""
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session

from app.models.account import Account, AccountType
from app.models.fiscal_period import FiscalPeriod, PeriodStatus
from app.models.journal_entry import JournalEntry, JournalEntryLine, EntryType
from app.models.closing_run import ClosingRun, ClosingStatus
from app.core.exceptions import (
    FiscalPeriodNotFoundException,
    PeriodAlreadyClosedException,
    ClosingAlreadyRunException,
)


RETAINED_EARNINGS_CODE = "3900"   # Expected account code for Retained Earnings
INCOME_SUMMARY_CODE = "3800"      # Expected account code for Income Summary


class ClosingService:
    def __init__(self, db: Session):
        self.db = db

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def initiate_closing(
        self,
        fiscal_period_id: int,
        initiated_by: Optional[str] = None,
        dry_run: bool = False,
    ) -> ClosingRun:
        """Run the full year-end closing process."""
        period = self._get_open_period(fiscal_period_id)
        self._assert_no_existing_closing(fiscal_period_id)

        closing_run = ClosingRun(
            fiscal_period_id=fiscal_period_id,
            initiated_by=initiated_by,
            status=ClosingStatus.IN_PROGRESS,
            started_at=datetime.utcnow(),
        )
        if not dry_run:
            self.db.add(closing_run)
            self.db.flush()

        try:
            # Step 1: Pre-closing trial balance
            pre_tb = self.generate_trial_balance(fiscal_period_id)
            closing_run.pre_closing_trial_balance = pre_tb

            # Step 2-4: Generate and post closing entries
            closing_entries = self._create_closing_entries(period, pre_tb, dry_run)
            closing_run.closing_entry_ids = [e.id for e in closing_entries] if not dry_run else []

            # Net income = total revenue - total expenses
            total_revenue = sum(
                Decimal(str(row["balance"]))
                for row in pre_tb["rows"]
                if row["account_type"] == AccountType.REVENUE
            )
            total_expenses = sum(
                Decimal(str(row["balance"]))
                for row in pre_tb["rows"]
                if row["account_type"] == AccountType.EXPENSE
            )
            net_income = total_revenue - total_expenses
            closing_run.net_income = str(net_income)

            # Step 5: Income statement & balance sheet
            closing_run.income_statement = self._build_income_statement(pre_tb, net_income)
            closing_run.balance_sheet = self._build_balance_sheet(pre_tb, net_income)

            # Step 6: Post-closing trial balance (after closing entries posted)
            if not dry_run:
                post_tb = self.generate_trial_balance(fiscal_period_id)
                closing_run.post_closing_trial_balance = post_tb

                # Step 7: Close the period
                period.status = PeriodStatus.CLOSED
                period.closed_at = datetime.utcnow()
                period.closed_by = initiated_by

                closing_run.status = ClosingStatus.COMPLETED
                closing_run.completed_at = datetime.utcnow()
                self.db.commit()
                self.db.refresh(closing_run)
            else:
                closing_run.status = ClosingStatus.COMPLETED  # dry-run preview

        except Exception as exc:
            if not dry_run:
                closing_run.status = ClosingStatus.FAILED
                closing_run.error_message = str(exc)
                self.db.commit()
            raise

        return closing_run

    def generate_trial_balance(self, fiscal_period_id: int) -> Dict[str, Any]:
        """
        Generate trial balance for a given fiscal period.
        Returns totals from all POSTED journal entry lines.
        """
        period = self.db.query(FiscalPeriod).filter(FiscalPeriod.id == fiscal_period_id).first()
        if not period:
            raise FiscalPeriodNotFoundException(fiscal_period_id)

        accounts = self.db.query(Account).filter(Account.is_active == True).order_by(Account.code).all()
        rows = []
        total_debits = Decimal("0.00")
        total_credits = Decimal("0.00")

        for account in accounts:
            debit_sum, credit_sum = self._get_account_balance(account.id, fiscal_period_id)
            if debit_sum == 0 and credit_sum == 0:
                continue  # Skip zero-balance accounts

            balance = debit_sum - credit_sum
            total_debits += debit_sum
            total_credits += credit_sum

            rows.append({
                "account_id": account.id,
                "account_code": account.code,
                "account_name": account.name,
                "account_type": account.account_type,
                "normal_balance": account.normal_balance,
                "debit_total": float(debit_sum),
                "credit_total": float(credit_sum),
                "balance": float(balance),
            })

        return {
            "fiscal_period_id": fiscal_period_id,
            "fiscal_period_name": period.name,
            "generated_at": datetime.utcnow().isoformat(),
            "rows": rows,
            "totals": {
                "total_debits": float(total_debits),
                "total_credits": float(total_credits),
                "is_balanced": abs(total_debits - total_credits) < Decimal("0.01"),
            },
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _get_open_period(self, fiscal_period_id: int) -> FiscalPeriod:
        period = self.db.query(FiscalPeriod).filter(FiscalPeriod.id == fiscal_period_id).first()
        if not period:
            raise FiscalPeriodNotFoundException(fiscal_period_id)
        if period.is_closed:
            raise PeriodAlreadyClosedException(fiscal_period_id)
        return period

    def _assert_no_existing_closing(self, fiscal_period_id: int):
        existing = (
            self.db.query(ClosingRun)
            .filter(
                ClosingRun.fiscal_period_id == fiscal_period_id,
                ClosingRun.status == ClosingStatus.COMPLETED,
            )
            .first()
        )
        if existing:
            raise ClosingAlreadyRunException(fiscal_period_id)

    def _get_account_balance(self, account_id: int, fiscal_period_id: int):
        """Get total posted debits and credits for an account in a period."""
        from sqlalchemy import func
        result = (
            self.db.query(
                func.coalesce(func.sum(JournalEntryLine.debit_amount), 0).label("debit_sum"),
                func.coalesce(func.sum(JournalEntryLine.credit_amount), 0).label("credit_sum"),
            )
            .join(JournalEntry, JournalEntryLine.journal_entry_id == JournalEntry.id)
            .filter(
                JournalEntryLine.account_id == account_id,
                JournalEntry.fiscal_period_id == fiscal_period_id,
                JournalEntry.is_posted == True,
            )
            .first()
        )
        return Decimal(str(result.debit_sum)), Decimal(str(result.credit_sum))

    def _get_or_create_system_account(self, code: str, name: str, account_type: AccountType) -> Account:
        account = self.db.query(Account).filter(Account.code == code).first()
        if not account:
            account = Account(
                code=code,
                name=name,
                account_type=account_type,
                normal_balance="CREDIT",
                is_system=True,
            )
            self.db.add(account)
            self.db.flush()
        return account

    def _create_closing_entries(
        self, period: FiscalPeriod, trial_balance: Dict, dry_run: bool
    ) -> List[JournalEntry]:
        """Create and post the three standard closing journal entries."""
        income_summary = self._get_or_create_system_account(
            INCOME_SUMMARY_CODE, "Income Summary", AccountType.EQUITY
        )
        retained_earnings = self._get_or_create_system_account(
            RETAINED_EARNINGS_CODE, "Retained Earnings", AccountType.EQUITY
        )

        revenue_rows = [r for r in trial_balance["rows"] if r["account_type"] == AccountType.REVENUE]
        expense_rows = [r for r in trial_balance["rows"] if r["account_type"] == AccountType.EXPENSE]

        total_revenue = sum(Decimal(str(r["balance"])) for r in revenue_rows)
        total_expenses = sum(Decimal(str(abs(r["balance"]))) for r in expense_rows)
        net_income = total_revenue - total_expenses

        entries_created = []
        count = self.db.query(JournalEntry).count()
        year = datetime.utcnow().year

        # --- Closing Entry 1: Close Revenue → Income Summary ---
        if revenue_rows and total_revenue != 0:
            ce1 = JournalEntry(
                entry_number=f"CE-{year}-{str(count + 1).zfill(5)}",
                fiscal_period_id=period.id,
                entry_date=period.end_date,
                entry_type=EntryType.CLOSING,
                description=f"Closing Entry 1: Close Revenue accounts to Income Summary - {period.name}",
                is_posted=True,
                posted_at=datetime.utcnow(),
                posted_by="SYSTEM",
            )
            if not dry_run:
                self.db.add(ce1)
                self.db.flush()
                for row in revenue_rows:
                    # Revenue normal balance is CREDIT, so debit to close
                    self.db.add(JournalEntryLine(
                        journal_entry_id=ce1.id,
                        account_id=row["account_id"],
                        debit_amount=Decimal(str(abs(row["balance"]))),
                        credit_amount=Decimal("0.00"),
                        description="Close to Income Summary",
                    ))
                # Credit Income Summary
                self.db.add(JournalEntryLine(
                    journal_entry_id=ce1.id,
                    account_id=income_summary.id,
                    debit_amount=Decimal("0.00"),
                    credit_amount=total_revenue,
                    description="Income Summary - Revenue",
                ))
                self.db.flush()
                entries_created.append(ce1)
                count += 1

        # --- Closing Entry 2: Close Expenses → Income Summary ---
        if expense_rows and total_expenses != 0:
            ce2 = JournalEntry(
                entry_number=f"CE-{year}-{str(count + 1).zfill(5)}",
                fiscal_period_id=period.id,
                entry_date=period.end_date,
                entry_type=EntryType.CLOSING,
                description=f"Closing Entry 2: Close Expense accounts to Income Summary - {period.name}",
                is_posted=True,
                posted_at=datetime.utcnow(),
                posted_by="SYSTEM",
            )
            if not dry_run:
                self.db.add(ce2)
                self.db.flush()
                # Debit Income Summary
                self.db.add(JournalEntryLine(
                    journal_entry_id=ce2.id,
                    account_id=income_summary.id,
                    debit_amount=total_expenses,
                    credit_amount=Decimal("0.00"),
                    description="Income Summary - Expenses",
                ))
                for row in expense_rows:
                    # Expense normal balance is DEBIT, so credit to close
                    self.db.add(JournalEntryLine(
                        journal_entry_id=ce2.id,
                        account_id=row["account_id"],
                        debit_amount=Decimal("0.00"),
                        credit_amount=Decimal(str(abs(row["balance"]))),
                        description="Close to Income Summary",
                    ))
                self.db.flush()
                entries_created.append(ce2)
                count += 1

        # --- Closing Entry 3: Close Income Summary → Retained Earnings ---
        if net_income != 0:
            ce3 = JournalEntry(
                entry_number=f"CE-{year}-{str(count + 1).zfill(5)}",
                fiscal_period_id=period.id,
                entry_date=period.end_date,
                entry_type=EntryType.CLOSING,
                description=f"Closing Entry 3: Close Income Summary to Retained Earnings - {period.name}",
                is_posted=True,
                posted_at=datetime.utcnow(),
                posted_by="SYSTEM",
            )
            if not dry_run:
                self.db.add(ce3)
                self.db.flush()
                if net_income > 0:
                    # Net profit: Debit Income Summary, Credit Retained Earnings
                    self.db.add(JournalEntryLine(
                        journal_entry_id=ce3.id, account_id=income_summary.id,
                        debit_amount=net_income, credit_amount=Decimal("0.00"),
                        description="Net Income transferred to Retained Earnings",
                    ))
                    self.db.add(JournalEntryLine(
                        journal_entry_id=ce3.id, account_id=retained_earnings.id,
                        debit_amount=Decimal("0.00"), credit_amount=net_income,
                        description="Net Income transferred to Retained Earnings",
                    ))
                else:
                    # Net loss: Credit Income Summary, Debit Retained Earnings
                    net_loss = abs(net_income)
                    self.db.add(JournalEntryLine(
                        journal_entry_id=ce3.id, account_id=retained_earnings.id,
                        debit_amount=net_loss, credit_amount=Decimal("0.00"),
                        description="Net Loss transferred to Retained Earnings",
                    ))
                    self.db.add(JournalEntryLine(
                        journal_entry_id=ce3.id, account_id=income_summary.id,
                        debit_amount=Decimal("0.00"), credit_amount=net_loss,
                        description="Net Loss transferred to Retained Earnings",
                    ))
                self.db.flush()
                entries_created.append(ce3)

        return entries_created

    def _build_income_statement(self, trial_balance: Dict, net_income: Decimal) -> Dict[str, Any]:
        """Build income statement from trial balance data."""
        revenue_items = [
            {"account": r["account_name"], "code": r["account_code"], "amount": r["balance"]}
            for r in trial_balance["rows"]
            if r["account_type"] == AccountType.REVENUE
        ]
        expense_items = [
            {"account": r["account_name"], "code": r["account_code"], "amount": abs(r["balance"])}
            for r in trial_balance["rows"]
            if r["account_type"] == AccountType.EXPENSE
        ]
        total_revenue = sum(i["amount"] for i in revenue_items)
        total_expenses = sum(i["amount"] for i in expense_items)

        return {
            "title": "Income Statement",
            "fiscal_period": trial_balance["fiscal_period_name"],
            "generated_at": datetime.utcnow().isoformat(),
            "revenue": {"items": revenue_items, "total": total_revenue},
            "expenses": {"items": expense_items, "total": total_expenses},
            "net_income": float(net_income),
            "is_profitable": net_income >= 0,
        }

    def _build_balance_sheet(self, trial_balance: Dict, net_income: Decimal) -> Dict[str, Any]:
        """Build balance sheet from trial balance data."""
        def get_section(account_type: str):
            items = [
                {"account": r["account_name"], "code": r["account_code"], "balance": r["balance"]}
                for r in trial_balance["rows"]
                if r["account_type"] == account_type
            ]
            return {"items": items, "total": sum(i["balance"] for i in items)}

        assets = get_section(AccountType.ASSET)
        liabilities = get_section(AccountType.LIABILITY)
        equity = get_section(AccountType.EQUITY)

        total_equity = equity["total"] + float(net_income)
        total_liabilities_equity = liabilities["total"] + total_equity

        return {
            "title": "Balance Sheet",
            "fiscal_period": trial_balance["fiscal_period_name"],
            "generated_at": datetime.utcnow().isoformat(),
            "assets": assets,
            "liabilities": liabilities,
            "equity": {**equity, "net_income": float(net_income), "total_with_net_income": total_equity},
            "total_assets": assets["total"],
            "total_liabilities_and_equity": total_liabilities_equity,
            "is_balanced": abs(assets["total"] - total_liabilities_equity) < 0.01,
        }
