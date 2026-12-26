from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import select, update
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import lib_db
from app.schemas import UserCreate, BookPost, AuthorPost, PublisherCreate
from app.models import User, Subscription, Notification, Book, Author, Publisher

from app.events import publish_new_book

import traceback
from fastapi import Request
from fastapi.responses import JSONResponse

app = FastAPI()

@app.post("/users/{user_id}/subscribe")
async def subscribe(
    user_id: int, 
    db: AsyncSession = Depends(lib_db)
):
    
    if not await db.get(User, user_id):
        raise HTTPException(404, "User not found")
    
    if not await db.get(Subscription, user_id):
        db.add(Subscription(user_id=user_id))
        
        await db.commit()
        
    return {"message": "Subscribed"}

@app.delete("/users/{user_id}/subscribe")
async def unsubscribe(
    user_id: int, 
    db: AsyncSession = Depends(lib_db)
):
    
    subscription = await db.get(Subscription, user_id)
    if subscription:
        await db.delete(subscription)
        await db.commit()
        
    return {"message": "Unsubscribed"}

@app.get("/users/{user_id}/notifications")
async def get_notifications(
    user_id: int, 
    db: AsyncSession = Depends(lib_db)
):
    
    result = await db.execute(
        select(Notification).where(Notification.user_id == user_id)
    )
    return result.scalars().all()

@app.exception_handler(Exception)
async def show_errors(request: Request, exc: Exception):
    traceback.print_exception(exc)
    return JSONResponse(
        status_code=500,
        content={"error": type(exc).__name__, "detail": str(exc)},
    )

@app.post("/users")
async def create_user(
    user: UserCreate,
    db: AsyncSession = Depends(lib_db)
):
    
    result = await db.execute(
        select(User).where(User.email == user.email)
    )
    
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )
    
    new_user = User(
        name=user.name,
        email=user.email
    )
    
    db.add(new_user)
    
    await db.commit()
    await db.refresh(new_user)
    
    return new_user

@app.get("/users")
async def get_users(
    db: AsyncSession = Depends(lib_db)
):
    try:
        result = await db.execute(select(User))
        
        users = result.scalars().all()
        
        return users
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    

@app.post("/books")
async def post_books(
    book_data: BookPost,
    db: AsyncSession = Depends(lib_db)
):
    
    if book_data.publisher_id is not None and not await db.get(Publisher, book_data.publisher_id):
        raise HTTPException(404, "Publisher not found")

    new_book = Book(
        title=book_data.book_name,
        author=book_data.author_name,
        author_email=book_data.author_email,
        publisher_id=book_data.publisher_id
    )
    
    db.add(new_book)
    await db.flush()
    
    new_author = Author(
        book_id=new_book.id,
        name=book_data.author_name,
        email=book_data.author_email
    )
    db.add(new_author)
    
    await db.commit()
    await db.refresh(new_book)
    
    try:
        await publish_new_book(new_book.id, new_book.title, new_book.author)
    except Exception as e:
        print(f"Could not send notification: {e}")
    
    return new_book

@app.get("/books")
async def get_books(
    db: AsyncSession = Depends(lib_db)
):
    try:
        result = await db.execute(select(Book))
        
        books = result.scalars().all()
        
        return books
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    
@app.put("/books/{book_id}")
async def update_book(
    book_id: int,
    book_data: BookPost,
    db: AsyncSession = Depends(lib_db)
):
    result = await db.execute(
        select(Book).where(Book.id == book_id)
    )
    
    book = result.scalar_one_or_none()
    
    if book is None:
        raise HTTPException(
            status_code=404,
            detail="Book not found"
        )
        
    book.name = book_data.book_name
    
    await db.commit()
    await db.refresh(book)
    
    return book

@app.delete("/books/{book_id}")
async def delete_book(
    book_id: int,
    db: AsyncSession = Depends(lib_db)
):
    result = await db.execute(
        select(Book).where(Book.id==book_id)
    )
    book = result.scalar_one_or_none()
    
    if book is None:
        raise HTTPException(
            status_code=404,
            detail="Book not found"
        )
        
    await db.delete(book)
    await db.commit()
    
    return {"message": "Book deleted successfully"}

#authors

@app.post("/authors")
async def post_author(
    author_data: AuthorPost,
    db: AsyncSession = Depends(lib_db)
):
    new_author = Author(
        name=author_data.name
    )
    
    db.add(new_author)
    
    await db.commit()
    await db.refresh(new_author)
    
    return new_author

@app.post("/publishers", status_code=201)
async def create_publisher(
    publisher: PublisherCreate,
    db: AsyncSession = Depends(lib_db)
):
    
    result = await db.execute(select(Publisher).where(Publisher.name == publisher.name))
    if result.scalar_one_or_none():
        raise HTTPException(409, "Publisher already exists")
    
    new_publisher = Publisher(name=publisher.name)
    db.add(new_publisher)
    await db.commit()
    await db.refresh(new_publisher)
    return new_publisher

@app.get("/publishers")
async def get_publishers(
    db: AsyncSession = Depends(lib_db)
):
    
    result = await db.execute(select(Publisher).order_by(Publisher.id))
    return result.scalars().all()

@app.get("/publishers/{publisher_id}")
async def get_publisher(
    publisher_id: int, 
    db: AsyncSession = Depends(lib_db)
    ):
    
    publisher = await db.get(Publisher, publisher_id)
    if not publisher:
        raise HTTPException(404, "Publisher not found")
    return publisher

# update a publisher
@app.put("/publishers/{publisher_id}")
async def update_publisher(
    publisher_id: int,
    data: PublisherCreate,
    db: AsyncSession = Depends(lib_db)
):
    
    publisher = await db.get(Publisher, publisher_id)
    
    if not publisher:
        raise HTTPException(404, "Publisher not found")

    result = await db.execute(
        select(Publisher).where(Publisher.name == data.name, Publisher.id != publisher_id)
    )
    if result.scalar_one_or_none():
        raise HTTPException(409, "Publisher already exists")

    publisher.name = data.name
    await db.commit()
    await db.refresh(publisher)
    return publisher

@app.delete("/publishers/{publisher_id}")
async def delete_publisher(
    publisher_id: int,
    db: AsyncSession = Depends(lib_db)
):
    
    publisher = await db.get(Publisher, publisher_id)
    
    if not publisher:
        raise HTTPException(404, "Publisher not found")

    await db.execute(
        update(Book).where(Book.publisher_id == publisher_id).values(publisher_id=None)
    )
    await db.delete(publisher)
    await db.commit()
    return {"message": "Publisher deleted"}

# @app.put("/books/{book_id}")
# async def update_book(
#     book_id: int,
#     book_data: BookPost,
#     db: AsyncSession = Depends(lib_db)
# ):
#     result = await db.execute(
#         select(Book).where(Book.id == book_id)
#     )
    
#     book = result.scalar_one_or_none()
    
#     if book is None:
#         raise HTTPException(
#             status_code=404,
#             detail="Book not found"
#         )
        
#     book.name = book_data.name
    
#     await db.commit()
#     await db.refresh(book)
    
#     return book

# @app.delete("/books/{user_id}")
# async def delete_book(
#     book_id: int,
#     db: AsyncSession = Depends(lib_db)
# ):
#     result = await db.execute(
#         select(Book).where(Book.id==book_id)
#     )
#     book = result.scalar_one_or_none()
    
#     if book is None:
#         raise HTTPException(
#             status_code=404,
#             detail="Book not found"
#         )
        
#     await db.delete(book)
#     await db.commit()
    
#     return {"message": "Book deleted successfully"}

            


