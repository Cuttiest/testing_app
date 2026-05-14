from datetime import datetime
from typing import List
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from sqlalchemy import Integer, String, Text, Boolean, ForeignKey, DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from werkzeug.security import generate_password_hash, check_password_hash

# Инициализация декларативной базы для SQLAlchemy 2.0+
class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id_user: Mapped[int] = mapped_column(Integer, primary_key=True)
    login: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default='сотрудник')
    
    # Двунаправленная связь с результатами тестов
    test_results: Mapped[List["TestResult"]] = relationship("TestResult", back_populates="user", lazy=True)

    def set_password(self, password):
        """Создает хэш пароля."""
        self.password = generate_password_hash(password)

    def check_password(self, password):
        """Проверяет пароль."""
        return check_password_hash(self.password, password)

    def get_id(self):
        return str(self.id_user)


class DifficultyLevel(db.Model):
    __tablename__ = 'difficulty_levels'
    
    id_difficulty: Mapped[int] = mapped_column(Integer, primary_key=True)
    difficulty_value: Mapped[int] = mapped_column(Integer)
    
    questions: Mapped[List["Question"]] = relationship("Question", back_populates="difficulty", lazy=True)


class Question(db.Model):
    __tablename__ = 'questions'
    
    id_question: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    id_difficulty: Mapped[int] = mapped_column(Integer, ForeignKey('difficulty_levels.id_difficulty'))
    
    difficulty: Mapped["DifficultyLevel"] = relationship("DifficultyLevel", back_populates="questions")
    answers: Mapped[List["Answer"]] = relationship("Answer", back_populates="question", lazy=True, cascade="all, delete-orphan")


class Answer(db.Model):
    __tablename__ = 'answers'
    
    id_answer: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_question: Mapped[int] = mapped_column(Integer, ForeignKey('questions.id_question'))
    answer_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    
    question: Mapped["Question"] = relationship("Question", back_populates="answers")


class TestResult(db.Model):
    __tablename__ = 'test_results'
    
    # Добавьте эту строчку внутрь класса TestResult:
    logs: Mapped[List["QuestionLog"]] = relationship("QuestionLog", backref="test_result", cascade="all, delete-orphan")

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # ИСПРАВЛЕНО: Явно добавлен внешний ключ на таблицу users (id_user)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id_user'), nullable=True)
    
    user_login: Mapped[str] = mapped_column(String(100))
    correct_answers: Mapped[int] = mapped_column(Integer)
    total_questions: Mapped[int] = mapped_column(Integer)
    date: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    
    # Обратная связь к пользователю
    user: Mapped["User"] = relationship("User", back_populates="test_results")


class QuestionLog(db.Model):
    __tablename__ = 'question_logs'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    test_result_id: Mapped[int] = mapped_column(Integer, ForeignKey('test_results.id'))
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    time_spent: Mapped[float] = mapped_column(db.Float, nullable=False) # Секунды
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
