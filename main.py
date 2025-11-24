from flask import Flask, render_template, url_for, flash, redirect
from flask_login import LoginManager,login_user, logout_user, login_required, current_user
from dotenv import load_dotenv
import os
from forms import RegistrationForm, LoginForm, AdForm
from models import User, db, Ads

load_dotenv()

app = Flask('my_app')
app.config['SQLALCHEMY_DATABASE_URI'] = f'postgresql://{os.getenv('USER_DB')}:{os.getenv('PASSWORD_DB')}@localhost:5432/{os.getenv('NAME_DB')}'
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@app.cli.command("init-db")
def init_db():
    db.create_all()
    print('БД создана')

@app.cli.command("del-db")
def del_all():
    db.drop_all()
    print('БД удалена')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
@app.route('/home')
def main_page():
    ads = Ads.query.order_by(Ads.date.desc()).all()
    return render_template('index.html', ads=ads)

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        existing_user = User.query.filter_by(email=form.email.data).first()
        if existing_user:
            flash('Пользователь с таким email уже существует', 'error')
            return redirect(url_for('register'))

        user = User(
            first_name=form.first_name.data,
            last_name=form.last_name.data,
            email=form.email.data
        )
        user.set_password(form.password.data)

        db.session.add(user)
        db.session.commit()

        flash('Регистрация успешна! Теперь вы можете войти.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()

        if user and user.check_password(form.password.data):
            login_user(user)
            flash('Вы успешно вошли!', 'success')
            return redirect(url_for('main_page'))
        else:
            flash('Неверный email или пароль', 'error')

    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('main_page'))

@app.route('/create', methods=['GET', 'POST'])
@login_required
def create_ad():
    form = AdForm()
    if form.validate_on_submit():
        ad = Ads(
            title=form.title.data,
            description=form.description.data,
            author=current_user
        )

        db.session.add(ad)
        db.session.commit()

        flash('Объявление успешно создано!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('create_ad.html', form=form)

@app.route('/dashboard')
@login_required
def dashboard():
    user_ads = Ads.query.filter_by(user_id=current_user.id).all()
    return render_template('dashboard.html', ads=user_ads)


@app.route('/delete_ad/<int:id>', methods=['POST'])
@login_required
def delete_ad(id):
    ad = Ads.query.get_or_404(id)

    if ad.author != current_user:
        flash('Вы можете удалять только свои объявления!', 'error')
        return redirect(url_for('main_page'))

    db.session.delete(ad)
    db.session.commit()

    flash('Объявление успешно удалено!', 'success')
    return redirect(url_for('main_page'))


if __name__ == '__main__':
    app.run(debug=True)