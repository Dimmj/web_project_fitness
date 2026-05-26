import random
from datetime import date, timedelta
from models import WorkoutPlan, WorkoutSession, Exercise, MuscleGroup, db
from repositories import ExerciseSampleRepository


class WorkoutPlanFactory:
    @staticmethod
    def create_plan(user, start_date=None):
        """
        Создаёт план тренировок на 30 дней на основе параметров пользователя.
        Возвращает объект WorkoutPlan (ещё не сохранённый в БД).
        """
        if start_date is None:
            start_date = date.today()
        end_date = start_date + timedelta(days=30)

        plan = WorkoutPlan(
            user_id=user.id,
            start_date=start_date,
            end_date=end_date,
            status='pending'
        )
        # Сохраняем временно, чтобы получить plan_id (позже сохраним окончательно)
        db.session.add(plan)
        db.session.flush()

        # Определяем дни тренировок на основе weekly_frequency
        training_weekdays = WorkoutPlanFactory._select_training_days(user.weekly_frequency)
        training_dates = []
        cur = start_date
        while cur <= end_date:
            if cur.weekday() in training_weekdays:
                training_dates.append(cur)
            cur += timedelta(days=1)

        # Получаем ID групп мышц пользователя
        muscle_group_ids = [mg.muscle_group_id for mg in user.muscle_groups]
        if not muscle_group_ids:
            # Если не выбраны – используем все группы (через репозиторий)
            all_muscles = MuscleGroup.query.all()
            muscle_group_ids = [mg.muscle_group_id for mg in all_muscles]

        # Для каждого тренировочного дня создаём сессию и упражнения
        for day_num, day_date in enumerate(training_dates, start=1):
            session_obj = WorkoutSession(
                plan_id=plan.plan_id,
                day_number=day_num,
                scheduled_date=day_date,
                status='planned'
            )
            db.session.add(session_obj)
            db.session.flush()

            # Выбираем 3-5 упражнений, связанных с группами мышц пользователя
            exercises = ExerciseSampleRepository.get_by_muscle_group_ids(muscle_group_ids)
            if not exercises:
                continue
            chosen_exercises = random.sample(exercises, min(4, len(exercises)))

            for ex in chosen_exercises:
                exercise = Exercise(
                    workout_session_id=session_obj.workout_session_id,
                    exercise_sample_id=ex.exercise_sample_id,
                    sets=3,
                    repetitions_number=12,
                    weight=None,  # Можно рассчитать на основе веса пользователя
                    rest_seconds=60
                )
                db.session.add(exercise)

        return plan

    @staticmethod
    def _select_training_days(frequency):
        """
        Возвращает список дней недели (0=пн ... 6=вс) в зависимости от частоты.
        Упрощённо: равномерно распределяем по неделе.
        """
        if frequency == 2:
            return [0, 3]  # ПН, ЧТ
        elif frequency == 3:
            return [0, 2, 4]  # ПН, СР, ПТ
        elif frequency == 4:
            return [0, 1, 3, 4]  # ПН, ВТ, ЧТ, ПТ
        elif frequency == 5:
            return [0, 1, 2, 3, 4]
        elif frequency == 6:
            return [0, 1, 2, 3, 4, 5]
        elif frequency == 7:
            return list(range(7))
        else:  # по умолчанию 3 дня
            return [0, 2, 4]