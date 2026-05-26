from models import db, User, MuscleGroup, ExerciseSample, WorkoutPlan, WorkoutSession, Exercise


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

    @staticmethod
    def update_user(user, data):
        """Обновляет данные пользователя"""
        user.name = data.get('name', user.name)
        user.weight = data.get('weight', user.weight)
        user.height = data.get('height', user.height)
        user.gender = data.get('gender', user.gender)
        user.weekly_frequency = data.get('weekly_frequency', user.weekly_frequency)
        db.session.commit()
        return user

    @staticmethod
    def update_muscle_groups(user, muscle_group_ids):
        """Обновляет группы мышц пользователя"""
        user.muscle_groups.clear()
        muscles = MuscleGroup.query.filter(MuscleGroup.muscle_group_id.in_(muscle_group_ids)).all()
        user.muscle_groups.extend(muscles)
        db.session.commit()


class MuscleGroupRepository:
    @staticmethod
    def get_all():
        return MuscleGroup.query.all()

    @staticmethod
    def get_by_ids(ids):
        return MuscleGroup.query.filter(MuscleGroup.muscle_group_id.in_(ids)).all()


class ExerciseSampleRepository:
    @staticmethod
    def get_by_muscle_group_ids(muscle_group_ids):
        return ExerciseSample.query.join(ExerciseSample.muscle_groups).filter(
            MuscleGroup.muscle_group_id.in_(muscle_group_ids)
        ).distinct().all()

    @staticmethod
    def get_all():
        return ExerciseSample.query.all()

    @staticmethod
    def get_by_id(exercise_id):
        return ExerciseSample.query.get(exercise_id)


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
    def get_active_plan_by_user(user_id):
        """Получает активный план пользователя (accepted или pending)"""
        plan = WorkoutPlan.query.filter_by(user_id=user_id, status='accepted').first()
        if not plan:
            plan = WorkoutPlan.query.filter_by(user_id=user_id, status='pending').first()
        return plan

    @staticmethod
    def replace_user_plans(user_id):
        """Помечает все старые планы как заменённые"""
        plans = WorkoutPlan.query.filter_by(user_id=user_id).filter(
            WorkoutPlan.status.in_(['pending', 'accepted'])
        ).all()
        for plan in plans:
            plan.status = 'replaced'
        db.session.commit()


class WorkoutSessionRepository:
    @staticmethod
    def get_by_id(session_id):
        return WorkoutSession.query.get(session_id)

    @staticmethod
    def get_sessions_by_plan(plan_id):
        return WorkoutSession.query.filter_by(plan_id=plan_id).all()


class ExerciseRepository:
    @staticmethod
    def get_by_id(exercise_id):
        return Exercise.query.get(exercise_id)

    @staticmethod
    def update_exercise(exercise_id, sets=None, repetitions=None, weight=None, rest_seconds=None):
        exercise = Exercise.query.get(exercise_id)
        if not exercise:
            return None
        if sets is not None:
            exercise.sets = sets
        if repetitions is not None:
            exercise.repetitions_number = repetitions
        if weight is not None:
            exercise.weight = weight
        if rest_seconds is not None:
            exercise.rest_seconds = rest_seconds
        db.session.commit()
        return exercise

    @staticmethod
    def delete_exercise(exercise_id):
        exercise = Exercise.query.get(exercise_id)
        if exercise:
            db.session.delete(exercise)
            db.session.commit()
            return True
        return False

    @staticmethod
    def create_exercise(workout_session_id, exercise_sample_id, sets, repetitions, weight=None, rest_seconds=60):
        exercise = Exercise(
            workout_session_id=workout_session_id,
            exercise_sample_id=exercise_sample_id,
            sets=sets,
            repetitions_number=repetitions,
            weight=weight,
            rest_seconds=rest_seconds
        )
        db.session.add(exercise)
        db.session.commit()
        return exercise
