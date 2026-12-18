from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session
from starlette import status

from deps import require_roles, get_db
from helpers import paginate
from models import Role, Author, Book
from schemas import *

router = APIRouter(prefix="/api/books", tags=["books"])

BOOK_ORDER_FIELDS = {"title", "id", "pages"}


def _get_book_or_404(db: Session, book_id: int) -> Book:
    book = db.query(Book).filter(Book.id == book_id).first()
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book {book_id} does not exist",
        )
    return book


def _ensure_author_exists(db: Session, author_id: int) -> Author:
    author = db.query(Author).filter(Author.id == author_id).first()
    if author is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Author does not exist"
        )
    return author


@router.post("/",
             dependencies=[Depends(require_roles(Role.admin))],
             response_model=BookOut,
             status_code=status.HTTP_201_CREATED
             )
def create_book(
        payload:BookCreate,
        db: Session = Depends(get_db),
):
    author = _ensure_author_exists(db, payload.author_id)
    book = Book(
        title=payload.title.strip(),
        pages=payload.pages,
        author_id=author.id,
    )
    db.add(book)
    db.commit()
    db.refresh(book)
    return book


@router.get(
    "/",
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
def get_books(
        q: Optional[str] = Query(None, description="Search by title"),
        order: str = Query("title", description="title, id or pages; prefix '-' for descending"),
        page: int = Query(1, ge=1),
        size: int = Query(10, ge=1, le=100),
        db: Session = Depends(get_db),
):
    query = db.query(Book)
    if q and q.strip():
        query = query.filter(Book.title.ilike(f"%{q.strip()}%"))

    field = order.lstrip("-")
    if field not in BOOK_ORDER_FIELDS:
        order, field = "title", "title"

    col = getattr(Book, field)
    if order.startswith("-"):
        col = col.desc()
    # Book.id as a tie-breaker keeps pagination stable
    query = query.order_by(col, Book.id)

    data = paginate(query, page=page, size=size)
    data["results"] = [BookOut.model_validate(b) for b in data["results"]]
    return data


@router.get(
    "/{book_id}",
    response_model=BookOut,
    status_code=status.HTTP_200_OK,
)
def get_book(
        book_id: int,
        db: Session = Depends(get_db),
):
    return _get_book_or_404(db, book_id)


@router.patch(
    "/{book_id}",
    dependencies=[Depends(require_roles(Role.admin))],
    response_model=BookOut,
    status_code=status.HTTP_200_OK,
)
def update_book(
        book_id: int,
        payload: BookUpdate,
        db: Session = Depends(get_db),
):
    book = _get_book_or_404(db, book_id)

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields to update",
        )

    if "author_id" in changes:
        _ensure_author_exists(db, changes["author_id"])

    for field, value in changes.items():
        setattr(book, field, value)

    db.commit()
    db.refresh(book)
    return book


@router.delete(
    "/{book_id}",
    dependencies=[Depends(require_roles(Role.admin))],
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_book(
        book_id: int,
        db: Session = Depends(get_db),
):
    book = _get_book_or_404(db, book_id)
    db.delete(book)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
