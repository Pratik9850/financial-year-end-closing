from fastapi import HTTPException, status


class AccountNotFoundException(HTTPException):
    def __init__(self, account_id: int):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Account with id {account_id} not found",
        )


class FiscalPeriodNotFoundException(HTTPException):
    def __init__(self, period_id: int):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Fiscal period with id {period_id} not found",
        )


class JournalEntryNotFoundException(HTTPException):
    def __init__(self, entry_id: int):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Journal entry with id {entry_id} not found",
        )


class PeriodAlreadyClosedException(HTTPException):
    def __init__(self, period_id: int):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Fiscal period {period_id} is already closed",
        )


class UnbalancedJournalEntryException(HTTPException):
    def __init__(self, debit_total: float, credit_total: float):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Journal entry is not balanced: debits={debit_total}, credits={credit_total}",
        )


class ClosingAlreadyRunException(HTTPException):
    def __init__(self, period_id: int):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Year-end closing has already been run for period {period_id}",
        )


class InvalidAccountTypeException(HTTPException):
    def __init__(self, account_type: str):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid account type: {account_type}",
        )
