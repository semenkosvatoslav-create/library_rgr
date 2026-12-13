from datetime import date
from typing import List, Optional
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Identity,
    Index,
    String,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Author(Base):
    __tablename__ = "author"
    __table_args__ = {"schema": "public"}

    author_id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)

    # Зв'язок 1:N (один автор -> багато книг)
    books: Mapped[List["Book"]] = relationship(
        back_populates="author",
        passive_deletes=True,
    )


class Book(Base):
    __tablename__ = "book"
    __table_args__ = (
        Index("idx_book_author_id", "author_id"),
        {"schema": "public"},
    )

    book_id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    author_id: Mapped[int] = mapped_column(
        ForeignKey("public.author.author_id", ondelete="RESTRICT"),
        nullable=False,
    )

    author: Mapped["Author"] = relationship(back_populates="books")
    loans: Mapped[List["BookLoan"]] = relationship(
        back_populates="book",
        passive_deletes=True,
    )


class Reader(Base):
    __tablename__ = "reader"
    __table_args__ = {"schema": "public"}

    reader_id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Зв'язок 1:N (один читач -> багато записів видач)
    loans: Mapped[List["BookLoan"]] = relationship(
        back_populates="reader",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class BookLoan(Base):
    __tablename__ = "book_loan"
    __table_args__ = (
        CheckConstraint("due_date >= issue_date", name="chk_due_date"),
        CheckConstraint(
            "return_date IS NULL OR return_date >= issue_date",
            name="chk_return_date",
        ),
        Index("idx_book_loan_reader_id", "reader_id"),
        Index("idx_book_loan_book_id", "book_id"),
        {"schema": "public"},
    )

    loan_id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    reader_id: Mapped[int] = mapped_column(
        ForeignKey("public.reader.reader_id", ondelete="CASCADE"),
        nullable=False,
    )
    book_id: Mapped[int] = mapped_column(
        ForeignKey("public.book.book_id", ondelete="RESTRICT"),
        nullable=False,
    )
    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    return_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    reader: Mapped["Reader"] = relationship(back_populates="loans")
    book: Mapped["Book"] = relationship(back_populates="loans")