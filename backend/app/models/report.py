from datetime import datetime

from sqlalchemy import Column, DateTime, JSON
from sqlmodel import Field, SQLModel


class StoredReport(SQLModel, table=True):
    __tablename__ = "stored_reports"

    id: str = Field(primary_key=True, max_length=36)
    access_token_hash: str = Field(index=True, max_length=64)
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), nullable=False))
    expires_at: datetime = Field(sa_column=Column(DateTime(timezone=True), nullable=False, index=True))
    image_facts: dict = Field(sa_column=Column(JSON, nullable=False))
    provenance: dict = Field(sa_column=Column(JSON, nullable=False))
