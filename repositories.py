from models import db, User, MuscleGroup, ExerciseSample, WorkoutPlan
from sqlalchemy.exc import SQLAlchemyError


class UserRepository:
    @staticmethod
    def create_user(data):
        user = User(
            name=data['name'],
            login=data['login'],
            password_hash=data['password_hash'],
            weight=data['weight'],
            height=data['height'],
            gender=data['gender'],
            weekly_frequency=data['weekly_frequency']
        )
        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def get_by_login(login):
        return User.query.filter_by(login=login).first()

    @staticmethod
    def get_by_id(user_id):
        return User.query.get(user_id)

    @staticmethod
    def add_muscle_groups(user, muscle_group_ids):
        muscles = MuscleGroup.query.filter(MuscleGroup.muscle_group_id.in_(muscle_group_ids)).all()
        user.muscle_groups.extend(muscles)
        db.session.commit()


class MuscleGroupRepository:
    @staticmethod
    def get_all():
        return MuscleGroup.query.all()


class ExerciseSampleRepository:
    @staticmethod
    def get_all():
        return ExerciseSample.query.all()

    @staticmethod
    def get_by_muscle_group_ids(muscle_group_ids):
        # Возвращает упражнения, которые задействуют хотя бы одну из указанных групп
        return ExerciseSample.query.join(ExerciseSample.muscle_groups).filter(
            MuscleGroup.muscle_group_id.in_(muscle_group_ids)
        ).distinct().all()


class WorkoutPlanRepository:
    @staticmethod
    def delete_pending_plans(user_id):
        WorkoutPlan.query.filter_by(user_id=user_id, status='pending').delete()
        db.session.commit()

    @staticmethod
    def save(plan):
        db.session.add(plan)
        db.session.commit()

    @staticmethod
    def get_by_id(plan_id):
        return WorkoutPlan.query.get(plan_id)

    @staticmethod
    def update_status(plan_id, status):
        plan = WorkoutPlan.query.get(plan_id)
        if plan:
            plan.status = status
            db.session.commit()

    @staticmethod
    def replace_user_plans(user_id):
        """Помечает все активные планы пользователя как заменённые"""
        plans = WorkoutPlan.query.filter_by(user_id=user_id).filter(
            WorkoutPlan.status.in_(['pending', 'accepted'])
        ).all()
        for plan in plans:
            plan.status = 'replaced'
        db.session.commit()