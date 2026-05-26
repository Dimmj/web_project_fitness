from flask import Flask, render_template, redirect, url_for, flash, request, session
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
from models import db, User, MuscleGroup, WorkoutPlan
from repositories import UserRepository, MuscleGroupRepository, WorkoutPlanRepository
from factories import WorkoutPlanFactory
from forms import RegistrationForm
from functools import wraps
import secrets

# Установка секретного ключа для Flask-WTF
app = Flask(__name__)
app.config.from_object(Config)
# Убедимся, что секретный ключ установлен
app.config['SECRET_KEY'] = secrets.token_hex(16)
db.init_app(app)


# Декоратор для проверки авторизации
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Пожалуйста, войдите в систему', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)

    return decorated_function


@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login = request.form.get('login')
        password = request.form.get('password')

        user = UserRepository.get_by_login(login)
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            session['user_name'] = user.name
            flash('Вход выполнен успешно!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Неверный логин или пароль', 'danger')

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()

    # Заполняем выбор muscle_groups из БД
    muscle_groups = MuscleGroupRepository.get_all()
    form.muscle_groups.choices = [(mg.muscle_group_id, mg.name) for mg in muscle_groups]

    if form.validate_on_submit():
        # Проверка уникальности логина
        if UserRepository.get_by_login(form.login.data):
            flash('Логин уже занят', 'danger')
            return render_template('register.html', form=form)

        # Хеширование пароля
        password_hash = generate_password_hash(form.password.data)
        user_data = {
            'name': form.name.data,
            'login': form.login.data,
            'password_hash': password_hash,
            'weight': form.weight.data,
            'height': form.height.data,
            'gender': form.gender.data,
            'weekly_frequency': form.weekly_frequency.data
        }
        user = UserRepository.create_user(user_data)
        UserRepository.add_muscle_groups(user, form.muscle_groups.data)

        # Автоматический вход после регистрации
        session['user_id'] = user.id
        session['user_name'] = user.name

        # Генерация плана тренировок
        WorkoutPlanRepository.delete_pending_plans(user.id)
        plan = WorkoutPlanFactory.create_plan(user)
        WorkoutPlanRepository.save(plan)

        flash('Регистрация успешна! План тренировок создан.', 'success')
        return redirect(url_for('plan_preview', plan_id=plan.plan_id))

    return render_template('register.html', form=form)


@app.route('/plan/<int:plan_id>')
@login_required
def plan_preview(plan_id):
    plan = WorkoutPlanRepository.get_by_id(plan_id)
    if not plan or plan.user_id != session['user_id']:
        flash('План не найден', 'danger')
        return redirect(url_for('dashboard'))

    # Подгружаем сессии и упражнения для отображения
    sessions = plan.sessions
    return render_template('plan_preview.html', plan=plan, sessions=sessions)


@app.route('/plan/respond/<int:plan_id>', methods=['POST'])
@login_required
def plan_respond(plan_id):
    plan = WorkoutPlanRepository.get_by_id(plan_id)
    if not plan or plan.user_id != session['user_id']:
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('dashboard'))

    action = request.form.get('action')
    if action == 'accept':
        WorkoutPlanRepository.update_status(plan_id, 'accepted')
        flash('План принят! Желаем успешных тренировок.', 'success')
    elif action == 'reject':
        WorkoutPlanRepository.update_status(plan_id, 'rejected')
        flash('План отклонён. Вы можете зарегистрироваться заново или изменить параметры.', 'info')
    else:
        flash('Неверное действие', 'danger')
    return redirect(url_for('dashboard'))


@app.route('/dashboard')
@login_required
def dashboard():
    # Показываем активный принятый план или сообщение, что плана нет
    active_plan = WorkoutPlan.query.filter_by(user_id=session['user_id'], status='accepted').first()
    return render_template('dashboard.html', active_plan=active_plan)


@app.route('/logout')
def logout():
    session.clear()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('login'))


# PWA манифест и сервис-воркер
@app.route('/manifest.json')
def manifest():
    return app.send_static_file('manifest.json')


@app.route('/sw.js')
def service_worker():
    return app.send_static_file('sw.js')


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)