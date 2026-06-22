from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from jose import jwt, JWTError  

from db import engine, get_db
from models import Base, User   
from auth import create_access_token
from schemas import (
    ContactCreate,
    ContactUpdate,
    ContactResponse,
    UserCreate,
    UserResponse,
    Token
)
from crud import (
    create_contact,
    get_contacts,
    get_contact,
    update_contact,
    delete_contact,
    search_contacts,
    upcoming_birthdays,
    create_user,
    authenticate_user
)

SECRET_KEY = "supersecretkey123"
ALGORITHM = "HS256"

app = FastAPI()


# 💡 Безпечний запуск: створення таблиць під час старту додатка
@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)


def get_current_user(token: str = Depends(lambda: None), db: Session = Depends(get_db)):
    from fastapi.security import OAuth2PasswordBearer
    oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

    token = oauth2_scheme(token)

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")

        user = db.query(User).filter(User.id == int(user_id)).first()
        return user

    except (JWTError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid token")


@app.get("/")
def root():
    return {"message": "Contacts API is running"}


@app.post("/auth/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def signup(user: UserCreate, db: Session = Depends(get_db)):
    new_user = create_user(db, user)

    if not new_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, 
            detail="User already exists"
        )

    return new_user


@app.post("/auth/login", response_model=Token)
def login(user: UserCreate, db: Session = Depends(get_db)):
    db_user = authenticate_user(db, user.email, user.password)

    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Invalid credentials"
        )

    token = create_access_token({"sub": str(db_user.id)})

    return {"access_token": token, "token_type": "bearer"}


@app.get("/users/me", response_model=UserResponse)
def me(user = Depends(get_current_user)):
    return user


@app.post(
    "/contacts",
    response_model=ContactResponse,
    status_code=status.HTTP_201_CREATED
)
def create_new_contact(
        contact: ContactCreate,
        db: Session = Depends(get_db),
        user = Depends(get_current_user)  
):
    return create_contact(db, contact, user.id)


@app.get(
    "/contacts",
    response_model=list[ContactResponse]
)
def read_contacts(
        db: Session = Depends(get_db),
        user = Depends(get_current_user)  
):
    return get_contacts(db, user.id)


@app.get(
    "/contacts/{contact_id}",
    response_model=ContactResponse
)
def read_contact(
        contact_id: int,
        db: Session = Depends(get_db),
        user = Depends(get_current_user)  
):
    contact = get_contact(db, contact_id, user.id)

    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found"
        )

    return contact


@app.put(
    "/contacts/{contact_id}",
    response_model=ContactResponse
)
def edit_contact(
        contact_id: int,
        contact_data: ContactUpdate,
        db: Session = Depends(get_db),
        user = Depends(get_current_user)  
):
    contact = update_contact(db, contact_id, contact_data, user.id)

    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found"
        )

    return contact


@app.delete(
    "/contacts/{contact_id}",
    response_model=ContactResponse
)
def remove_contact(
        contact_id: int,
        db: Session = Depends(get_db),
        user = Depends(get_current_user)  
):
    contact = delete_contact(db, contact_id, user.id)

    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found"
        )

    return contact


@app.get(
    "/contacts/search/",
    response_model=list[ContactResponse]
)
def search(
        first_name: str | None = None,
        last_name: str | None = None,
        email: str | None = None,
        db: Session = Depends(get_db),
        user = Depends(get_current_user)  
):
    return search_contacts(db, user.id, first_name, last_name, email)


@app.get(
    "/contacts/birthdays/",
    response_model=list[ContactResponse]
)
def get_birthdays(
        db: Session = Depends(get_db),
        user = Depends(get_current_user)  
):
    return upcoming_birthdays(db, user.id)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000
    )