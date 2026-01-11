from fastapi import FastAPI,Depends,HTTPException
from sqlmodel import SQLModel,create_engine,Session,select
from contextlib import asynccontextmanager
from typing import Annotated
from models import Products,Create_products,Users,CreaterUser,LoginUser,Token
from passlib.context import CryptContext
from jose import jwt,JWTError
from datetime import datetime,timedelta,timezone
from fastapi.security import OAuth2PasswordBearer,OAuth2PasswordRequestForm

oauth2_scheme = OAuth2PasswordBearer(tokenUrl = "login")


DATABASE_URL = "mysql+pymysql://root:Charitha%4023@localhost:3306/ecommerce_db"
engine = create_engine(DATABASE_URL, echo=True) 

@asynccontextmanager
async def lifespan(app: FastAPI):
    SQLModel.metadata.create_all(engine)
    yield

app = FastAPI(lifespan=lifespan,title="CHARITHA_MART")

def get_session():
    with Session(engine) as session:
        yield session

SessionDep = Annotated[Session,Depends(get_session)]


SECRET_KEY = "mysecretkey"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

def create_access_token(data:dict,expires_delta:timedelta | None = None):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp":expire})
    return jwt.encode(to_encode,SECRET_KEY,algorithm = ALGORITHM)

#decode token
def verify_token(token:str):
    try:
        payload = jwt.decode(token,SECRET_KEY,algorithm = ALGORITHM)
        return payload
    except JWTError:
        return None
    
#compares with database validate

def get_current_user(token: Annotated[str,Depends(oauth2_scheme)],session:SessionDep):
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401,detail="invalid token")
    user = session.exec(select(Users).where(Users.User_email == payload.get("sub"))).first()
    if not user:
        raise HTTPException(status_code=404,detail="User not found")
    return user


#Auth
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password:str) -> str:
    return pwd_context.hash(password)

def verify_password(plain:str,hashed:str) -> bool:
    return pwd_context.verify(plain,hashed)


@app.post("/create-admin")
def create_admin(session: SessionDep):
    admin_email = "admin@gmail.com"

    existing_admin = session.exec(
        select(Users).where(Users.User_email == admin_email)
    ).first()

    if existing_admin:
        return {"message": "Admin already exists"}

    admin = Users(
        User_name="Admin",
        User_email=admin_email,
        Hashed_password=hash_password("admin123"),
        role="admin"
    )

    session.add(admin)
    session.commit()
    session.refresh(admin)

    return {"message": "Admin created successfully"}


@app.post('/register')
def register_user(session:SessionDep,user:CreaterUser):
    if session.exec(select(Users).where(Users.User_email == user.User_email)).first():
        raise HTTPException(status_code=400,detail="Email already registered")
    hash_pwd = hash_password(user.User_password)
    user = Users(User_email = user.User_email,User_name = user.User_name,Hashed_password = hash_pwd)
    session.add(user)
    session.commit()        
    session.refresh(user)
    return {"message":"User registered successfully","user":user}

@app.post('/login')
def login_user(session:SessionDep,loginuser:LoginUser):
    user =  session.exec(select(Users).where(Users.User_email == loginuser.User_email)).first()
    if not user:
        raise HTTPException(status_code=400,detail="Invalid credentials")
    pwd = verify_password(loginuser.User_password,user.Hashed_password)
    if not pwd:
        raise HTTPException(status_code=400,detail="Invalid credentials")
    token = create_access_token(data={"sub":user.User_email})
    return {"access_token":token,"token_type":"bearer"}

def admin_required(
    current_user: Annotated[Users, Depends(get_current_user)]
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )
    return current_user


#Products CRUD
@app.post('/create_products')
def post_products(products:Create_products,session:SessionDep,admin: Annotated[Users, Depends(admin_required)]):
    new_product = Products.model_validate(products)
    session.add(new_product)
    session.commit()
    session.refresh(new_product)
    return {"message":"product created successfully","products":new_product}

@app.get('/get_products',response_model=list[Products])
def get_products(session:SessionDep,current_user:Annotated[Users,Depends(get_current_user)]):
    products=session.exec(select(Products)).all()
    if not products:
        raise HTTPException(status_code=404,detail="No products found")
    return products

@app.get('/product/{product_id}',response_model=Products)
def get_single_product(product_id:int,session:SessionDep):
    product=session.get(Products,product_id)
    if not product:
        raise HTTPException(status_code=404,detail="Product not found")
    return product

@app.put('/product/{product_id}',response_model=Products)
def update_product(product_id:int,update:Create_products,session:SessionDep,admin: Annotated[Users, Depends(admin_required)]):
    product = session.get(Products,product_id)
    if not product:
        raise HTTPException(status_code=404,detail="Product not found")
    product.Name = update.Name
    product.Price = update.Price
    product.Category = update.Category
    session.add(product)
    session.commit()
    session.refresh(product)
    return product

@app.delete('/product/{product_id}')
def delete_product(product_id:int,session:SessionDep,admin: Annotated[Users, Depends(admin_required)]):
    product = session.get(Products,product_id)
    if not product:
        raise HTTPException(status_code=404,detail="Product not found")
    session.delete(product)
    session.commit()
    return {"message":"Product deleted successfully"}

@app.get("/profile")
def profile(current_user:Annotated[Users,Depends(get_current_user)]):
    return{"name" :current_user, "email":current_user.User_email}






