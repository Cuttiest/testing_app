import os
from flask import Flask, request, jsonify, render_template, session, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, TestResult

app = Flask(__name__)
# В продакшене используйте уникальный ключ, сохраненный в переменных окружения
app.secret_key = os.environ.get('SECRET_KEY', 'aes_secret_key_123') 
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///aes_testing.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Инициализация и настройка менеджера авторизации персонала
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = "Для получения доступа к системе необходимо авторизоваться."

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

@app.route('/')
@login_required
def index():
    """Главный пульт управления тестированием персоналом."""
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        login_val = request.form.get('login', '').strip()
        password_val = request.form.get('password', '').strip()
        # Извлекаем роль из селекта (если пусто — ставим 'сотрудник')
        role_val = request.form.get('role', 'сотрудник').strip() 
        
        if not login_val or not password_val:
            flash('Заполните все обязательные поля формуляра.')
            return render_template('register.html')
            
        user_exists = db.session.execute(db.select(User).where(User.login == login_val)).scalar()
        if user_exists:
            flash('Сотрудник с данным логином уже зарегистрирован.')
            return render_template('register.html')
            
        # Явно передаем роль в модель
        new_user = User(login=login_val, role=role_val)
        new_user.set_password(password_val)
        
        db.session.add(new_user)
        db.session.commit()
        
        # Защита: сбрасываем состояние старой сессии перед логином нового администратора
        session.clear() 
        login_user(new_user)
        return redirect(url_for('index'))
        
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Авторизация и проверка прав доступа."""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        login_val = request.form.get('login', '').strip()
        password_val = request.form.get('password', '').strip()
        
        user = db.session.execute(db.select(User).where(User.login == login_val)).scalar()
        
        if user and user.check_password(password_val):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('Ошибка аутентификации. Неверный логин или пароль.')
            
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    """Завершение защищенной сессии сотрудника."""
    logout_user()
    return redirect(url_for('login'))

@app.route('/api/v1/questions/all', methods=['GET'])
@login_required
def get_all_questions():
    """Выгрузка банка вопросов с передачей роли текущего пользователя."""
    from models import Question
    questions = db.session.execute(db.select(Question)).scalars().all()
    
    return jsonify({
        "status": "success", 
        "user_role": current_user.role, # Передаем роль на фронтенд
        "questions": [
            {
                "id": q.id_question, "text": q.question_text, "difficulty": q.id_difficulty,
                "answers": [{"id": a.id_answer, "text": a.answer_text, "is_correct": a.is_correct} for a in q.answers]
            } for q in questions
        ]
    })


@app.route('/api/v1/results/save', methods=['POST'])
@login_required
def save_results():
    """Фиксация результатов в базу данных с привязкой к текущей учетной записи."""
    data = request.json or {}
    correct = data.get('correct', 0)
    total = data.get('total', 30)
    
    res = TestResult(
        user_id=current_user.id_user,
        user_login=current_user.login,
        correct_answers=correct,
        total_questions=total
    )
    db.session.add(res)
    db.session.commit()
    return jsonify({"status": "saved"})

# ДОБАВЛЕНО: Эндпоинт для извлечения истории прохождений текущего сотрудника
@app.route('/api/v1/results/history', methods=['GET'])
@login_required
def get_results_history():
    """Извлекает из архива верификации всю историю тестов авторизованного пользователя."""
    try:
        stmt = db.select(TestResult).where(
            TestResult.user_id == current_user.id_user
        ).order_by(TestResult.date.desc()) # Свежие результаты будут сверху
        
        results = db.session.execute(stmt).scalars().all()
        
        history_data = []
        for r in results:
            history_data.append({
                "id": r.id,
                "correct": r.correct_answers,
                "total": r.total_questions,
                # Преобразуем объект даты в читаемую строку формата ДД.ММ.ГГГГ ЧЧ:ММ
                "date": r.date.strftime("%d.%m.%Y %H:%M")
            })
            
        return jsonify({"status": "success", "history": history_data})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/admin')
@login_required
def admin_panel():
    """Защищенная панель администратора для диплома."""
    if current_user.role != 'admin':
        return "Доступ запрещен. Требуются права Администратора.", 403
    return render_template('admin.html')

if __name__ == '__main__':
    # Очищено от деструктивного db.create_all(), стирающего данные при перезапуске!
    app.run(debug=True, port=5050)
