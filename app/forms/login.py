"""Administrator login form."""

from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Length


class LoginForm(FlaskForm):
    """Validates administrator login credentials."""

    identifier = StringField(
        "Username or Email",
        validators=[
            DataRequired(message="Please enter your username or email address."),
            Length(min=2, max=120),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(message="Please enter your password.")],
    )
    remember_me = BooleanField("Keep me signed in")
    submit = SubmitField("Sign In")
