import re
from datetime import datetime, date
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models.user import User
from models.genre import Genre
from models.db import execute_query

auth_bp = Blueprint('auth', __name__)


def _valid_email(email):
    return re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email)


@auth_bp.route('/')
def index():
    if 'user_id' in session:
        if session.get('is_admin'):
            return redirect(url_for('admin.panel'))
        return redirect(url_for('user.home'))
    return redirect(url_for('auth.login'))


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('auth.index'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        sifre = request.form.get('sifre', '').strip()

        if not email or not sifre:
            flash('Tüm alanları doldurunuz.', 'error')
            return render_template('login.html')

        if not _valid_email(email):
            flash('Geçersiz e-mail formatı.', 'error')
            return render_template('login.html')

        user = User.find_by_email(email)

        if not user:
            flash('Bu e-mail ile kayıtlı kullanıcı bulunamadı.', 'error')
            return render_template('login.html')

        if not user.aktif:
            flash('Hesabınız pasif hale getirilmiştir. Yönetici ile iletişime geçin.', 'error')
            return render_template('login.html')

        if not user.check_password(sifre):
            flash('Şifre yanlış.', 'error')
            return render_template('login.html')

        session.clear()
        session['user_id'] = user.id
        session['user_name'] = user.tam_ad
        session['is_admin'] = user.is_admin()

        oturum_id = execute_query(
            "INSERT INTO OturumLog (kullanici_id, ip_adresi) VALUES (%s, %s)",
            (user.id, request.remote_addr)
        )
        session['oturum_id'] = oturum_id

        if user.is_admin():
            return redirect(url_for('admin.panel'))
        return redirect(url_for('user.home'))

    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('auth.index'))

    genres = Genre.get_all()

    if request.method == 'POST':
        ad             = request.form.get('ad', '').strip()
        soyad          = request.form.get('soyad', '').strip()
        email          = request.form.get('email', '').strip()
        sifre          = request.form.get('sifre', '').strip()
        sifre_tekrar   = request.form.get('sifre_tekrar', '').strip()
        dogum_tarihi   = request.form.get('dogum_tarihi', '').strip()
        cinsiyet       = request.form.get('cinsiyet', '').strip()
        ulke           = request.form.get('ulke', '').strip()
        favori_turler  = request.form.getlist('favori_turler')

        errors = []

        if not all([ad, soyad, email, sifre, sifre_tekrar, dogum_tarihi, cinsiyet, ulke]):
            errors.append('Tüm alanları doldurunuz.')
        if email and not _valid_email(email):
            errors.append('Geçersiz e-mail formatı.')
        if sifre and len(sifre) < 6:
            errors.append('Şifre en az 6 karakter olmalıdır.')
        if sifre and sifre != sifre_tekrar:
            errors.append('Şifre ve şifre tekrar eşleşmiyor.')
        if len(favori_turler) != 3:
            errors.append('Tam olarak 3 farklı favori tür seçmelisiniz.')
        if dogum_tarihi:
            try:
                dob = datetime.strptime(dogum_tarihi, '%Y-%m-%d').date()
                if dob >= date.today():
                    errors.append('Doğum tarihi bugünden büyük olamaz.')
            except ValueError:
                errors.append('Geçersiz doğum tarihi formatı.')
        if email and not errors:
            if User.find_by_email(email):
                errors.append('Bu e-mail adresi zaten kayıtlı.')

        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template('register.html', genres=genres)

        user_id = User.create(ad, soyad, email, sifre, dogum_tarihi, cinsiyet, ulke)

        for tid in favori_turler:
            execute_query(
                "INSERT IGNORE INTO KullaniciTur (kullanici_id, tur_id) VALUES (%s, %s)",
                (user_id, int(tid))
            )

        flash('Kayıt başarılı! Giriş yapabilirsiniz.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('register.html', genres=genres)


@auth_bp.route('/logout')
def logout():
    if 'oturum_id' in session:
        execute_query(
            "UPDATE OturumLog SET cikis_zamani=NOW() WHERE oturum_id=%s",
            (session['oturum_id'],)
        )
    session.clear()
    return redirect(url_for('auth.login'))
