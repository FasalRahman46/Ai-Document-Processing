from datetime import date
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

class Document(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    document_type: Literal['invoice','receipt','purchase_order','unknown'] = 'unknown'
    number: str | None = Field(default=None, max_length=120)
    document_date: date | None = None
    vendor: str | None = Field(default=None, max_length=250)
    customer: str | None = Field(default=None, max_length=250)
    currency: str | None = Field(default=None, max_length=3)
    subtotal: Decimal | None = Field(default=None, ge=0, max_digits=16, decimal_places=2)
    vat: Decimal | None = Field(default=None, ge=0, max_digits=16, decimal_places=2)
    total: Decimal | None = Field(default=None, ge=0, max_digits=16, decimal_places=2)

    @field_validator('currency', mode='before')
    @classmethod
    def uppercase(cls, v):
        return v.strip().upper() if isinstance(v,str) else v
