from datetime import date, timedelta
from sqlalchemy.orm import Session

from models import Contact, User
from schemas import ContactCreate, ContactUpdate, UserCreate
from auth import hash_password, verify_password

def get_user_by_email(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()


def create_user(db: Session, user: UserCreate):
    db_user = get_user_by_email(db, user.email)
    if db_user:
        return None  

    new_user = User(
        email=user.email,
        password=hash_password(user.password)  
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


def authenticate_user(db: Session, email: str, password: str):
    user = get_user_by_email(db, email)
    if not user:
        return None
    
    if not verify_password(password, user.password):
        return None
        
    return user

def create_contact(db: Session, contact: ContactCreate, user_id: int):
   
    new_contact = Contact(**contact.model_dump(), user_id=user_id)
    db.add(new_contact)
    db.commit()
    db.refresh(new_contact)
    return new_contact


def get_contacts(db: Session, user_id: int):
   
    return db.query(Contact).filter(Contact.user_id == user_id).all()


def get_contact(db: Session, contact_id: int, user_id: int):
    
    return db.query(Contact).filter(Contact.id == contact_id, Contact.user_id == user_id).first()


def update_contact(db: Session, contact_id: int, contact_data: ContactUpdate, user_id: int):
    contact = get_contact(db, contact_id, user_id)
    if contact:
        for key, value in contact_data.model_dump().items():
            setattr(contact, key, value)
        db.commit()
        db.refresh(contact)
    return contact


def delete_contact(db: Session, contact_id: int, user_id: int):
    contact = get_contact(db, contact_id, user_id)
    if contact:
        db.delete(contact)
        db.commit()
    return contact


def search_contacts(
    db: Session,
    user_id: int,
    first_name: str = None,
    last_name: str = None,
    email: str = None
):
   
    query = db.query(Contact).filter(Contact.user_id == user_id)
    if first_name:
        query = query.filter(Contact.first_name.ilike(f"%{first_name}%"))
    if last_name:
        query = query.filter(Contact.last_name.ilike(f"%{last_name}%"))
    if email:
        query = query.filter(Contact.email.ilike(f"%{email}%"))
    return query.all()


def upcoming_birthdays(db: Session, user_id: int):
  
    contacts = db.query(Contact).filter(Contact.user_id == user_id).all()
    today = date.today()
    next_week = today + timedelta(days=7)
    result = []

    for contact in contacts:
        try:
            birthday_this_year = contact.birthday.replace(year=today.year)
        except ValueError:
            birthday_this_year = contact.birthday.replace(year=today.year, day=28)

        if today <= birthday_this_year <= next_week:
            result.append(contact)
            
    return result