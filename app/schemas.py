from pydantic import BaseModel, EmailStr, ConfigDict

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    
class BookPost(BaseModel):
    book_name: str
    author_name: str
    author_email: EmailStr
    publisher_id: int | None = None
    
class PublisherCreate(BaseModel):
    name: str

class AuthorPost(BaseModel):
    name: str
    email: EmailStr
    book_id: int
    
    
    