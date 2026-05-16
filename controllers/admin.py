from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models.user import User
from models.program import Program
from models.genre import Genre
from models.watch import WatchHistory
from models.db import execute_query

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session or not session.get('is_admin'):
            flash('Bu sayfaya erişim yetkiniz yok.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


# ── Panel ────────────────────────────────────────────────────────────────────

@admin_bp.route('/')
@admin_required
def panel():
    stats = execute_query("""
        SELECT
            (SELECT COUNT(*) FROM Kullanici WHERE rol_id=2)        AS kullanici_sayisi,
            (SELECT COUNT(*) FROM Program)                          AS program_sayisi,
            (SELECT COALESCE(SUM(toplam_izlenme),0) FROM Program)  AS toplam_izlenme,
            (SELECT COUNT(*) FROM KullaniciProgram WHERE puan IS NOT NULL) AS toplam_puan
    """, fetch_one=True)
    return render_template('admin/panel.html', stats=stats)


# ── Content Management ────────────────────────────────────────────────────────

@admin_bp.route('/content')
@admin_required
def content_list():
    programs = Program.search()
    return render_template('admin/content.html', programs=programs)


@admin_bp.route('/content/add', methods=['GET', 'POST'])
@admin_required
def content_add():
    genres = Genre.get_all()
    if request.method == 'POST':
        try:
            tur_ids = request.form.getlist('tur_ids')
            if not tur_ids:
                flash('En az bir tür seçmelisiniz.', 'error')
                return render_template('admin/content_form.html', genres=genres, program=None)

            Program.create(
                request.form['program_adi'].strip(),
                request.form.get('aciklama', '').strip(),
                request.form['program_tipi'],
                int(request.form.get('bolum_sayisi', 1)),
                int(request.form.get('bolum_uzunlugu', 90)),
                int(request.form.get('yayin_yili', 2024)),
                tur_ids
            )
            flash('İçerik başarıyla eklendi.', 'success')
            return redirect(url_for('admin.content_list'))
        except Exception as e:
            flash(f'Hata: {e}', 'error')

    return render_template('admin/content_form.html', genres=genres, program=None)


@admin_bp.route('/content/<int:pid>/edit', methods=['GET', 'POST'])
@admin_required
def content_edit(pid):
    program = Program.find_by_id(pid)
    genres  = Genre.get_all()

    current_tur_ids = [r['tur_id'] for r in execute_query(
        "SELECT tur_id FROM ProgramTur WHERE program_id=%s", (pid,), fetch=True
    )]

    if request.method == 'POST':
        try:
            tur_ids = request.form.getlist('tur_ids')
            if not tur_ids:
                flash('En az bir tür seçmelisiniz.', 'error')
            else:
                Program.update(
                    pid,
                    request.form['program_adi'].strip(),
                    request.form.get('aciklama', '').strip(),
                    request.form['program_tipi'],
                    int(request.form.get('bolum_sayisi', 1)),
                    int(request.form.get('bolum_uzunlugu', 90)),
                    int(request.form.get('yayin_yili', 2024)),
                    tur_ids
                )
                flash('İçerik güncellendi.', 'success')
                return redirect(url_for('admin.content_list'))
        except Exception as e:
            flash(f'Hata: {e}', 'error')

    return render_template('admin/content_form.html',
                           genres=genres, program=program,
                           current_tur_ids=current_tur_ids)


@admin_bp.route('/content/<int:pid>/delete', methods=['POST'])
@admin_required
def content_delete(pid):
    try:
        Program.delete(pid)
        flash('İçerik silindi.', 'success')
    except Exception as e:
        flash(f'Hata: {e}', 'error')
    return redirect(url_for('admin.content_list'))


# ── Genre Management ──────────────────────────────────────────────────────────

@admin_bp.route('/genres')
@admin_required
def genre_list():
    genres = execute_query("""
        SELECT t.*, COUNT(pt.program_id) AS program_sayisi
        FROM Tur t
        LEFT JOIN ProgramTur pt ON t.tur_id = pt.tur_id
        GROUP BY t.tur_id
        ORDER BY t.tur_adi
    """, fetch=True)
    return render_template('admin/genres.html', genres=genres)


@admin_bp.route('/genres/add', methods=['POST'])
@admin_required
def genre_add():
    tur_adi = request.form.get('tur_adi', '').strip()
    if not tur_adi:
        flash('Tür adı boş olamaz.', 'error')
    else:
        try:
            Genre.create(tur_adi)
            flash(f'"{tur_adi}" türü eklendi.', 'success')
        except Exception as e:
            flash(f'Hata: {e}', 'error')
    return redirect(url_for('admin.genre_list'))


@admin_bp.route('/genres/<int:tid>/update', methods=['POST'])
@admin_required
def genre_update(tid):
    tur_adi = request.form.get('tur_adi', '').strip()
    if not tur_adi:
        flash('Tür adı boş olamaz.', 'error')
    else:
        Genre.update(tid, tur_adi)
        flash('Tür güncellendi.', 'success')
    return redirect(url_for('admin.genre_list'))


@admin_bp.route('/genres/<int:tid>/delete', methods=['POST'])
@admin_required
def genre_delete(tid):
    try:
        Genre.delete(tid)
        flash('Tür silindi.', 'success')
    except ValueError as e:
        flash(str(e), 'error')
    return redirect(url_for('admin.genre_list'))


# ── User Management ───────────────────────────────────────────────────────────

@admin_bp.route('/users')
@admin_required
def user_list():
    users = User.get_all()
    return render_template('admin/users.html', users=users)


@admin_bp.route('/users/<int:uid>')
@admin_required
def user_detail(uid):
    user    = User.find_by_id(uid)
    if not user:
        flash('Kullanıcı bulunamadı.', 'error')
        return redirect(url_for('admin.user_list'))
    history = WatchHistory.get_user_history_for_admin(uid)
    stats   = user.get_stats()
    return render_template('admin/user_detail.html', user=user, history=history, stats=stats)


@admin_bp.route('/users/<int:uid>/deactivate', methods=['POST'])
@admin_required
def user_deactivate(uid):
    user = User.find_by_id(uid)
    if user:
        user.deactivate()
        flash('Kullanıcı pasif hale getirildi.', 'success')
    return redirect(url_for('admin.user_list'))


# ── Reports ───────────────────────────────────────────────────────────────────

@admin_bp.route('/reports')
@admin_required
def reports():
    top_watched = execute_query("""
        SELECT p.program_adi, p.program_tipi, p.toplam_izlenme
        FROM Program p ORDER BY p.toplam_izlenme DESC LIMIT 10
    """, fetch=True)

    top_rated = execute_query("""
        SELECT p.program_adi, p.program_tipi,
               ROUND(AVG(kp.puan), 2) AS avg_puan, COUNT(kp.puan) AS puan_sayisi
        FROM Program p
        JOIN KullaniciProgram kp ON p.program_id = kp.program_id AND kp.puan IS NOT NULL
        GROUP BY p.program_id
        ORDER BY avg_puan DESC LIMIT 10
    """, fetch=True)

    top_genres = execute_query("""
        SELECT t.tur_adi, COUNT(il.izleme_log_id) AS izlenme
        FROM Tur t
        JOIN ProgramTur pt ON t.tur_id = pt.tur_id
        JOIN IzlemeLog il  ON pt.program_id = il.program_id
        GROUP BY t.tur_id ORDER BY izlenme DESC
    """, fetch=True)

    active_users = execute_query("""
        SELECT k.ad, k.soyad, k.email,
               COUNT(DISTINCT il.program_id)  AS program_sayisi,
               COALESCE(SUM(il.izleme_suresi), 0) AS toplam_sure
        FROM Kullanici k
        JOIN IzlemeLog il ON k.kullanici_id = il.kullanici_id
        GROUP BY k.kullanici_id
        ORDER BY toplam_sure DESC LIMIT 10
    """, fetch=True)

    recent = execute_query("""
        SELECT DISTINCT p.program_adi, p.program_tipi,
               il.izleme_tarihi, k.ad, k.soyad
        FROM IzlemeLog il
        JOIN Program p    ON il.program_id = p.program_id
        JOIN Kullanici k  ON il.kullanici_id = k.kullanici_id
        WHERE il.izleme_tarihi >= DATE_SUB(NOW(), INTERVAL 7 DAY)
        ORDER BY il.izleme_tarihi DESC LIMIT 50
    """, fetch=True)

    summary = execute_query("""
        SELECT
            (SELECT COUNT(*) FROM Kullanici WHERE rol_id=2)        AS kullanici_sayisi,
            (SELECT COALESCE(SUM(toplam_izlenme),0) FROM Program)  AS toplam_izlenme,
            (SELECT COUNT(*) FROM KullaniciProgram WHERE puan IS NOT NULL) AS toplam_puan
    """, fetch_one=True)

    return render_template('admin/reports.html',
        top_watched=top_watched, top_rated=top_rated,
        top_genres=top_genres, active_users=active_users,
        recent=recent, summary=summary
    )
