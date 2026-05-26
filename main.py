from flask import Flask, render_template, redirect, url_for, flash, request, session
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
from models import db, WorkoutPlan, WorkoutSession, Exercise, ExerciseSample, MuscleGroup
from repositories import UserRepository, MuscleGroupRepository, WorkoutPlanRepository
from factories import MaleWorkoutPlanFactory, FemaleWorkoutPlanFactory
from forms import RegistrationForm, ProfileForm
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
        if user.gender == 'male':
            factory = MaleWorkoutPlanFactory()
        elif user.gender == 'female':
            factory = FemaleWorkoutPlanFactory()
        else:
            # Для других полов используем женскую фабрику (или можно создать отдельную)
            factory = FemaleWorkoutPlanFactory()

        # Создаём план
        plan = factory.create_plan(user)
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
    # Ищем активные планы (accepted или pending, но не replaced)
    active_plan = WorkoutPlan.query.filter_by(
        user_id=session['user_id'],
        status='accepted'
    ).first()

    if not active_plan:
        # Если нет принятого, ищем ожидающий
        active_plan = WorkoutPlan.query.filter_by(
            user_id=session['user_id'],
            status='pending'
        ).first()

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


@app.route('/plan/<int:plan_id>/edit')
@login_required
def edit_plan(plan_id):
    plan = WorkoutPlanRepository.get_by_id(plan_id)
    if not plan or plan.user_id != session['user_id']:
        flash('План не найден', 'danger')
        return redirect(url_for('dashboard'))

    # Группируем упражнения по сессиям
    sessions = plan.sessions
    all_exercises = ExerciseSample.query.all()

    return render_template('edit_plan.html', plan=plan, sessions=sessions, all_exercises=all_exercises)


@app.route('/plan/<int:plan_id>/update_exercise/<int:exercise_id>', methods=['POST'])
@login_required
def update_exercise(plan_id, exercise_id):
    exercise = Exercise.query.get_or_404(exercise_id)
    # Проверка прав: упражнение принадлежит плану текущего пользователя
    if exercise.session.plan.user_id != session['user_id']:
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('dashboard'))

    # Получаем данные из формы
    sets = request.form.get('sets', type=int)
    repetitions = request.form.get('repetitions', type=int)
    weight = request.form.get('weight', type=float)
    rest_seconds = request.form.get('rest_seconds', type=int)

    if sets:
        exercise.sets = sets
    if repetitions:
        exercise.repetitions_number = repetitions
    if weight is not None:
        exercise.weight = weight
    if rest_seconds:
        exercise.rest_seconds = rest_seconds

    db.session.commit()
    flash('Упражнение обновлено', 'success')
    return redirect(url_for('edit_plan', plan_id=plan_id))


@app.route('/plan/<int:plan_id>/delete_exercise/<int:exercise_id>', methods=['POST'])
@login_required
def delete_exercise(plan_id, exercise_id):
    exercise = Exercise.query.get_or_404(exercise_id)
    if exercise.session.plan.user_id != session['user_id']:
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('dashboard'))

    db.session.delete(exercise)
    db.session.commit()
    flash('Упражнение удалено', 'success')
    return redirect(url_for('edit_plan', plan_id=plan_id))


@app.route('/plan/<int:plan_id>/add_exercise', methods=['POST'])
@login_required
def add_exercise(plan_id):
    plan = WorkoutPlanRepository.get_by_id(plan_id)
    if not plan or plan.user_id != session['user_id']:
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('dashboard'))

    session_id = request.form.get('session_id', type=int)
    exercise_sample_id = request.form.get('exercise_sample_id', type=int)
    sets = request.form.get('sets', type=int, default=3)
    repetitions = request.form.get('repetitions', type=int, default=12)
    weight = request.form.get('weight', type=float)
    rest_seconds = request.form.get('rest_seconds', type=int, default=60)

    workout_session = WorkoutSession.query.get_or_404(session_id)
    if workout_session.plan_id != plan_id:
        flash('Несоответствие плана', 'danger')
        return redirect(url_for('edit_plan', plan_id=plan_id))

    exercise = Exercise(
        workout_session_id=session_id,
        exercise_sample_id=exercise_sample_id,
        sets=sets,
        repetitions_number=repetitions,
        weight=weight,
        rest_seconds=rest_seconds
    )
    db.session.add(exercise)
    db.session.commit()
    flash('Упражнение добавлено', 'success')
    return redirect(url_for('edit_plan', plan_id=plan_id))


@app.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    user = UserRepository.get_by_id(session['user_id'])

    form = ProfileForm()

    # Заполняем выбор muscle_groups из БД
    muscle_groups = MuscleGroupRepository.get_all()
    form.muscle_groups.choices = [(mg.muscle_group_id, mg.name) for mg in muscle_groups]

    if form.validate_on_submit():
        # Обновляем данные пользователя
        user.name = form.name.data
        user.weight = form.weight.data
        user.height = form.height.data
        user.gender = form.gender.data
        user.weekly_frequency = form.weekly_frequency.data

        # Обновляем группы мышц
        user.muscle_groups.clear()
        selected_muscles = MuscleGroup.query.filter(MuscleGroup.muscle_group_id.in_(form.muscle_groups.data)).all()
        user.muscle_groups.extend(selected_muscles)

        db.session.commit()

        # Обновляем сессию
        session['user_name'] = user.name

        # Пересоздаём план тренировок
        # Удаляем старый активный план (если есть)
        old_plans = WorkoutPlan.query.filter_by(user_id=user.id, status='accepted').all()
        for old_plan in old_plans:
            old_plan.status = 'replaced'

        # Удаляем старые pending планы
        WorkoutPlanRepository.delete_pending_plans(user.id)

        # Создаём новый план
        if user.gender == 'male':
            factory = MaleWorkoutPlanFactory()
        else:
            factory = FemaleWorkoutPlanFactory()

        plan = factory.create_plan(user)
        WorkoutPlanRepository.save(plan)

        flash('Профиль обновлён! Создан новый план тренировок.', 'success')
        return redirect(url_for('plan_preview', plan_id=plan.plan_id))

    # Заполняем форму текущими данными пользователя
    if request.method == 'GET':
        form.name.data = user.name
        form.weight.data = user.weight
        form.height.data = user.height
        form.gender.data = user.gender
        form.weekly_frequency.data = user.weekly_frequency
        form.muscle_groups.data = [mg.muscle_group_id for mg in user.muscle_groups]

    return render_template('edit_profile.html', form=form, user=user)


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)