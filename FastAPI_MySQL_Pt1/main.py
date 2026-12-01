# Import statements
from fastapi import FastAPI, HTTPException, Depends, status
from pydantic import BaseModel
from typing import Annotated
import models
from database import engine, SessionLocal, get_db
from sqlalchemy.orm import Session
from sqlalchemy import func

# Initialize a new FastAPI application
app = FastAPI()

# Create database tables
models.Base.metadata.create_all(bind=engine)

# Shortcut that provides database access when routes are created
db_dependency = Annotated[Session, Depends(get_db)]

# Model to represent table
class TodoBase(BaseModel):
    id: int
    task_body: str
    due_day: int
    due_month: str
    due_year: int
    user_id: int

# Model to represent user
class UserBase(BaseModel):
    id: int
    name: str
    age: int
    gender: str

# Endpoint to make todos
@app.post("/todos/", status_code=status.HTTP_201_CREATED)
async def create_todo(todo: TodoBase, db: db_dependency):
    db_todo = models.Todo(**todo.model_dump())
    db.add(db_todo)
    db.commit()
    return {"detail": "Todo added successfully"}

# Endpoint to display todos
@app.get("/todos/", status_code=status.HTTP_200_OK)
async def get_todos(db: db_dependency):
    return db.query(models.Todo).all()

# Endpoint to update todos
@app.post("/todos/{todo_id}", response_model=TodoBase, status_code=status.HTTP_200_OK)
async def update_todo(todo_id: int, todo_request: TodoBase, db: db_dependency):
    db_todo = db.query(models.Todo).filter(models.Todo.id == todo_id)
    if db_todo.first() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found")

    update_data = todo_request.model_dump(exclude_unset=True)

    # Update the database record with new data
    db_todo.update(update_data, synchronize_session=False)
    db.commit()

    return db_todo.first()

# Endpoint to delete todos
@app.delete("/todos/{todo_id}", response_model=TodoBase, status_code=status.HTTP_200_OK)
async def delete_todo(todo_id: int, db: db_dependency):
    db_todo = db.query(models.Todo).filter(models.Todo.id == todo_id).first()
    if db_todo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found")

    db.delete(db_todo)
    db.commit()

    return db_todo

# Endpoint to return users
@app.get("/users/", status_code=status.HTTP_200_OK, tags=["User"])
async def get_users (db: db_dependency):
    return db.query(models.User).all()

# Endpoint to create users
@app.post("/users/", status_code=status.HTTP_201_CREATED, tags=["User"])
async def create_user(user: UserBase, db: db_dependency):
    db_user = models.User(**user.model_dump())
    db.add (db_user)
    db.commit()
    return {"detail": "User added successfully"}

# Endpoint to get # of users
@app.get("/users_count/", status_code=status.HTTP_200_OK, tags=["User"])
async def get_users_count(db:db_dependency):
    count_result = db.query(func.count(models.User.id)).scalar()
    return {"user_count": count_result}

# Endpoint to get user todos by month
@app.get("/user_todo_by_month/", status_code=status.HTTP_200_OK, tags=["User-Todo"])
async def get_user_todo_by_month(user_name: str, month: str, db: db_dependency):
    db_user_todos = (
        db.query(models.Todo)
        .join(models.User)
        .filter(models.User.name == user_name, models.Todo.due_month == month)
        .all()
    )

    return db_user_todos

# Endpoint to get user
@app.get("/user_by_todo/", status_code=status.HTTP_200_OK, tags=["User-Todo"])
async def get_user_by_todo(todo: str, db: db_dependency):
    db_users = (
        db.query(models.User.name,
                 models.Todo.due_year,
                 models.Todo.due_month,
                 models.Todo.due_day)
        .join(models.Todo)
        .filter(models.Todo.task_body.like(f"%{todo}%"))
        .all()
    )

    return [
        {
            "user_name": user.name,
            "due_year": user.due_year,
            "due_month": user.due_month,
            "due_day": user.due_day,
        }
        for user in db_users
    ]