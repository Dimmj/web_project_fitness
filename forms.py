from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, IntegerField, DecimalField, SelectField, SelectMultipleField, validators, SubmitField
from wtforms.widgets import ListWidget, CheckboxInput


class RegistrationForm(FlaskForm):
    name = StringField('Имя', validators=[validators.InputRequired(), validators.Length(max=100)])
    login = StringField('Логин', validators=[validators.InputRequired(), validators.Length(max=100)])
    password = PasswordField('Пароль', validators=[validators.InputRequired(), validators.Length(min=4)])
    weight = DecimalField('Вес (кг)', validators=[validators.InputRequired(), validators.NumberRange(min=20, max=300)])
    height = DecimalField('Рост (см)', validators=[validators.InputRequired(), validators.NumberRange(min=100, max=250)])
    gender = SelectField('Пол', choices=[('male', 'Мужской'), ('female', 'Женский'), ('other', 'Другой')])
    weekly_frequency = SelectField('Тренировок в неделю', choices=[(2,'2'), (3,'3'), (4,'4'), (5,'5'), (6,'6'), (7,'7')], coerce=int)
    muscle_groups = SelectMultipleField('Целевые группы мышц', coerce=int, widget=ListWidget(prefix_label=False), option_widget=CheckboxInput())


class ExerciseForm(FlaskForm):
    sets = IntegerField('Подходы', validators=[validators.NumberRange(min=1, max=10)])
    repetitions_number = IntegerField('Повторения', validators=[validators.NumberRange(min=1, max=50)])
    weight = DecimalField('Вес (кг)', validators=[validators.Optional()])
    rest_seconds = IntegerField('Отдых (сек)', validators=[validators.NumberRange(min=10, max=300)])
    submit = SubmitField('Сохранить')


class ProfileForm(FlaskForm):
    name = StringField('Имя', validators=[validators.InputRequired(), validators.Length(max=100)])
    weight = DecimalField('Вес (кг)', validators=[validators.InputRequired(), validators.NumberRange(min=20, max=300)])
    height = DecimalField('Рост (см)', validators=[validators.InputRequired(), validators.NumberRange(min=100, max=250)])
    gender = SelectField('Пол', choices=[('male', 'Мужской'), ('female', 'Женский'), ('other', 'Другой')])
    weekly_frequency = SelectField('Тренировок в неделю', choices=[(2,'2'), (3,'3'), (4,'4'), (5,'5'), (6,'6'), (7,'7')], coerce=int)
    muscle_groups = SelectMultipleField('Целевые группы мышц', coerce=int, widget=ListWidget(prefix_label=False), option_widget=CheckboxInput())
    submit = SubmitField('Сохранить изменения')