# factories.py
import random
from datetime import date, timedelta
from abc import ABC, abstractmethod
from models import WorkoutPlan, WorkoutSession, Exercise, MuscleGroup, db
from repositories import ExerciseSampleRepository


class BaseWorkoutPlanFactory(ABC):
    def create_plan(self, user, start_date=None):
        if start_date is None:
            start_date = date.today()
        end_date = start_date + timedelta(days=30)

        plan = WorkoutPlan(
            user_id=user.id,
            start_date=start_date,
            end_date=end_date,
            status='pending'
        )
        db.session.add(plan)
        db.session.flush()

        training_weekdays = self._select_training_days(user.weekly_frequency)
        training_dates = self._get_training_dates(start_date, end_date, training_weekdays)
        muscle_group_ids = self._get_muscle_group_ids(user)

        for day_num, day_date in enumerate(training_dates, start=1):
            session_obj = WorkoutSession(
                plan_id=plan.plan_id,
                day_number=day_num,
                scheduled_date=day_date,
                status='planned'
            )
            db.session.add(session_obj)
            db.session.flush()

            exercises = ExerciseSampleRepository.get_by_muscle_group_ids(muscle_group_ids)
            if not exercises:
                continue
            chosen_exercises = random.sample(exercises, min(4, len(exercises)))

            for ex in chosen_exercises:
                weight = self._calculate_weight(user, ex)
                exercise = Exercise(
                    workout_session_id=session_obj.workout_session_id,
                    exercise_sample_id=ex.exercise_sample_id,
                    sets=3,
                    repetitions_number=12,
                    weight=weight,
                    rest_seconds=60
                )
                db.session.add(exercise)

        return plan

    @abstractmethod
    def _calculate_weight(self, user, exercise_sample):
        pass

    def _select_training_days(self, frequency):
        """Выбор дней тренировок в зависимости от частоты"""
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

    def _get_training_dates(self, start_date, end_date, weekdays):
        """Получение списка дат тренировок"""
        dates = []
        cur = start_date
        while cur <= end_date:
            if cur.weekday() in weekdays:
                dates.append(cur)
            cur += timedelta(days=1)
        return dates

    def _get_muscle_group_ids(self, user):
        """Получение ID групп мышц пользователя"""
        muscle_group_ids = [mg.muscle_group_id for mg in user.muscle_groups]
        if not muscle_group_ids:
            all_muscles = MuscleGroup.query.all()
            muscle_group_ids = [mg.muscle_group_id for mg in all_muscles]
        return muscle_group_ids

    def _get_muscle_group_name(self, exercise_sample):
        """Получение названия группы мышц упражнения"""
        if exercise_sample.muscle_groups:
            return exercise_sample.muscle_groups[0].name
        return None


class MaleWorkoutPlanFactory(BaseWorkoutPlanFactory):
    """Фабрика для создания плана тренировок для мужчин"""

    def _calculate_weight(self, user, exercise_sample):
        """
        Расчёт веса для мужчин.
        Коэффициенты подобраны для оптимальной нагрузки.
        """
        if not user.weight:
            return None

        user_weight = float(user.weight)
        muscle_name = self._get_muscle_group_name(exercise_sample)

        # Коэффициенты для мужчин (в процентах от веса тела)
        coefficients = {
            'Ноги': 0.8,  # 80% от веса тела
            'Грудь': 0.7,  # 70%
            'Спина': 0.7,  # 70%
            'Плечи': 0.5,  # 50%
            'Трицепс': 0.3,  # 30%
            'Бицепс': 0.3,  # 30%
            'Пресс': None  # упражнения без веса
        }

        coefficient = coefficients.get(muscle_name, 0.4)

        if coefficient is None:
            return None

        weight = round(user_weight * coefficient, 1)
        # Ограничиваем максимальный вес для безопасности
        return min(weight, 120.0)


class FemaleWorkoutPlanFactory(BaseWorkoutPlanFactory):
    """Фабрика для создания плана тренировок для женщин"""

    def _calculate_weight(self, user, exercise_sample):
        """
        Расчёт веса для женщин.
        Коэффициенты ниже, чем для мужчин.
        """
        if not user.weight:
            return None

        user_weight = float(user.weight)
        muscle_name = self._get_muscle_group_name(exercise_sample)

        # Коэффициенты для женщин (в процентах от веса тела)
        coefficients = {
            'Ноги': 0.6,  # 60% от веса тела
            'Грудь': 0.5,  # 50%
            'Спина': 0.5,  # 50%
            'Плечи': 0.35,  # 35%
            'Трицепс': 0.2,  # 20%
            'Бицепс': 0.2,  # 20%
            'Пресс': None  # упражнения без веса
        }

        coefficient = coefficients.get(muscle_name, 0.3)

        if coefficient is None:
            return None

        weight = round(user_weight * coefficient, 1)
        # Ограничиваем максимальный вес для безопасности
        return min(weight, 80.0)