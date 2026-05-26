from flask_sqlalchemy import SQLAlchemy
from datetime import date

db = SQLAlchemy()

# Ассоциативная таблица user_muscle_group (многие-ко-многим)
user_muscle_group = db.Table('user_muscle_group',
                             db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
                             db.Column('muscle_group_id', db.Integer, db.ForeignKey('muscle_group.muscle_group_id'),
                                       primary_key=True)
                             )

# Ассоциативная таблица exercise_muscle_group
exercise_muscle_group = db.Table('exercise_muscle_group',
                                 db.Column('exercise_sample_id', db.Integer,
                                           db.ForeignKey('exercise_sample.exercise_sample_id'), primary_key=True),
                                 db.Column('muscle_group_id', db.Integer, db.ForeignKey('muscle_group.muscle_group_id'),
                                           primary_key=True)
                                 )


class User(db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    login = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    weight = db.Column(db.Numeric(5, 2))
    height = db.Column(db.Numeric(5, 2))
    gender = db.Column(db.String(10))
    weekly_frequency = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=db.func.now())

    # Отношения
    muscle_groups = db.relationship('MuscleGroup', secondary=user_muscle_group, backref='users')
    workout_plans = db.relationship('WorkoutPlan', backref='user', lazy=True)


class MuscleGroup(db.Model):
    __tablename__ = 'muscle_group'
    muscle_group_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(255))


class ExerciseSample(db.Model):
    __tablename__ = 'exercise_sample'
    exercise_sample_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(250))
    load_calculation_type = db.Column(db.String(100))
    muscle_groups = db.relationship('MuscleGroup', secondary=exercise_muscle_group, backref='exercises')


class WorkoutPlan(db.Model):
    __tablename__ = 'workout_plan'
    plan_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(50), default='pending')  # pending, accepted, rejected
    sessions = db.relationship('WorkoutSession', backref='plan', lazy=True)


class WorkoutSession(db.Model):
    __tablename__ = 'workout_session'
    workout_session_id = db.Column(db.Integer, primary_key=True)
    plan_id = db.Column(db.Integer, db.ForeignKey('workout_plan.plan_id'), nullable=False)
    day_number = db.Column(db.Integer, nullable=False)
    scheduled_date = db.Column(db.Date)
    status = db.Column(db.String(50), default='planned')
    exercises = db.relationship('Exercise', backref='session', lazy=True)


class Exercise(db.Model):
    __tablename__ = 'exercise'
    exercise_id = db.Column(db.Integer, primary_key=True)
    workout_session_id = db.Column(db.Integer, db.ForeignKey('workout_session.workout_session_id'), nullable=False)
    exercise_sample_id = db.Column(db.Integer, db.ForeignKey('exercise_sample.exercise_sample_id'), nullable=False)
    sets = db.Column(db.Integer, nullable=False)
    repetitions_number = db.Column(db.Integer, nullable=False)
    weight = db.Column(db.Numeric(5, 2))
    rest_seconds = db.Column(db.Integer)
    exercise_sample = db.relationship('ExerciseSample')


class WorkoutHistory(db.Model):
    __tablename__ = 'workout_history'
    history_id = db.Column(db.Integer, primary_key=True)
    workout_session_id = db.Column(db.Integer, db.ForeignKey('workout_session.workout_session_id'), nullable=False)
    completion_percentage = db.Column(db.Integer)
    completed_at = db.Column(db.DateTime, default=db.func.now())
    notes = db.Column(db.Text)