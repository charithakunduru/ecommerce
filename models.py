from sqlmodel import SQLModel,Field
from typing import Optional

class Products(SQLModel,table=True):
    Id:Optional[int] = Field(default=None,primary_key=True)
    Name:str
    Price:int
    Category:str

class Create_products(SQLModel):
    Name:str
    Price:int
    Category:str

class Users(SQLModel,table=True):
    User_Id:Optional[int] = Field(default=None,primary_key=True)
    User_name:str
    User_email:str = Field(index = True,unique=True)
    Hashed_password:str
    role:str = Field(default="customer")

class CreaterUser(SQLModel):
    User_name:str
    User_email:str
    User_password:str

class LoginUser(SQLModel):
    User_email:str
    User_password:str

class Token(SQLModel):
    access_token:str
    token_type:str