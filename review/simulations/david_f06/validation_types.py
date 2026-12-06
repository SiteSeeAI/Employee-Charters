from dataclasses import dataclass
from decimal import Decimal

@dataclass(frozen=True)
class Instruction:
    obligation: str
    installment: str
    beneficiary: str
    destination_ref: str
    amount: Decimal
    currency: str
    version: int
