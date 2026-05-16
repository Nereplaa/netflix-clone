import os
import re
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify, Response
from models.user import User
from models.program import Program
from models.genre import Genre
from models.watch import WatchHistory
from models.favorite import Favorite
from models.db import execute_query

VIDEO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'animeler')


def _video_path(program_name, ep_num):
    """Return absolute path to video file if one exists for this program+episode."""
    if 'frieren' in program_name.lower():
        path = os.path.join(VIDEO_DIR, f'sousou-no-frieren-s1-e{ep_num}.mp4')
        if os.path.exists(path):
            return path
    return None


def _stream_file(path):
    """Serve a file with HTTP Range request support (required for video seeking)."""
    file_size = os.path.getsize(path)
    range_header = request.headers.get('Range')

    if not range_header:
        def _full():
            with open(path, 'rb') as f:
                while True:
                    chunk = f.read(65536)
                    if not chunk:
                        break
                    yield chunk
        return Response(_full(), 200, {
            'Content-Type': 'video/mp4',
            'Content-Length': file_size,
            'Accept-Ranges': 'bytes',
        })

    m = re.match(r'bytes=(\d+)-(\d*)', range_header)
    byte_start = int(m.group(1)) if m else 0
    byte_end   = int(m.group(2)) if m and m.group(2) else file_size - 1
    length = byte_end - byte_start + 1

    def _partial():
        with open(path, 'rb') as f:
            f.seek(byte_start)
            remaining = length
            while remaining > 0:
                chunk = f.read(min(65536, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk

    return Response(_partial(), 206, {
        'Content-Type': 'video/mp4',
        'Content-Range': f'bytes {byte_start}-{byte_end}/{file_size}',
        'Accept-Ranges': 'bytes',
        'Content-Length': length,
    })

user_bp = Blueprint('user', __name__)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Bu sayfayı görmek için giriş yapmalısınız.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def user_only(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        if session.get('is_admin'):
            return redirect(url_for('admin.panel'))
        return f(*args, **kwargs)
    return decorated


# ── Home ────────────────────────────────────────────────────────────────────

@user_bp.route('/home')
@user_only
def home():
    uid = session['user_id']
    q         = request.args.get('q', '').strip()
    tur_id    = request.args.get('tur_id', '').strip() or None
    tipi      = request.args.get('tipi', '').strip() or None
    yayin_yili= request.args.get('yayin_yili', '').strip() or None
    min_puan  = request.args.get('min_puan', '').strip() or None
    siralama  = request.args.get('siralama', '').strip() or None

    programs = Program.search(
        q=q, tur_id=tur_id, tipi=tipi, yayin_yili=yayin_yili,
        min_puan=min_puan, siralama=siralama, kullanici_id=uid
    )
    genres     = Genre.get_all()
    top_rated  = Program.get_top_rated(6)
    most_watch = Program.get_most_watched(6)
    recs       = Program.get_recommendations(uid)

    return render_template('home.html',
        programs=programs, genres=genres,
        top_rated=top_rated, most_watched=most_watch,
        recommendations=recs,
        filters={'q': q, 'tur_id': tur_id, 'tipi': tipi,
                 'yayin_yili': yayin_yili, 'min_puan': min_puan, 'siralama': siralama}
    )


# ── Content Detail ──────────────────────────────────────────────────────────

@user_bp.route('/content/<int:pid>')
@user_only
def detail(pid):
    uid = session['user_id']
    program = Program.find_by_id(pid, kullanici_id=uid)
    if not program:
        flash('İçerik bulunamadı.', 'error')
        return redirect(url_for('user.home'))

    episodes  = Program.get_episodes(pid)
    progress  = WatchHistory.get_progress(uid, pid)
    is_fav    = Favorite.is_favorite(uid, pid)

    return render_template('detail.html',
        program=program, episodes=episodes,
        progress=progress, is_fav=is_fav
    )


# ── Watch Screen ────────────────────────────────────────────────────────────

@user_bp.route('/watch/<int:pid>', methods=['GET', 'POST'])
@user_only
def watch(pid):
    uid = session['user_id']
    program = Program.find_by_id(pid, kullanici_id=uid)
    if not program:
        flash('İçerik bulunamadı.', 'error')
        return redirect(url_for('user.home'))

    episodes  = Program.get_episodes(pid)
    progress  = WatchHistory.get_progress(uid, pid)
    start_ep  = int(request.args.get('bolum', progress['son_bolum_no'] if progress else 1))

    if request.method == 'POST':
        action     = request.form.get('action')
        bolum_no   = int(request.form.get('bolum_no', 1))
        sure       = int(request.form.get('sure', 0))
        tamamlandi = action == 'complete'
        try:
            WatchHistory.save_progress(uid, pid, bolum_no, sure, tamamlandi)
            if tamamlandi:
                flash('İzleme tamamlandı! Puan vermek ister misiniz?', 'success')
            else:
                flash('İlerlemeniz kaydedildi.', 'success')
        except Exception as e:
            flash(str(e), 'error')
        return redirect(url_for('user.detail', pid=pid))

    has_video = _video_path(program['program_adi'], start_ep) is not None
    return render_template('watch.html',
        program=program, episodes=episodes,
        progress=progress, start_ep=start_ep,
        has_video=has_video,
    )


@user_bp.route('/video/<int:pid>/<int:ep_num>')
@login_required
def stream_video(pid, ep_num):
    program = Program.find_by_id(pid)
    if not program:
        return '', 404
    path = _video_path(program['program_adi'], ep_num)
    if not path:
        return '', 404
    return _stream_file(path)


@user_bp.route('/watch/autosave', methods=['POST'])
@user_only
def autosave_progress():
    """AJAX endpoint — silently updates KullaniciProgram without writing to IzlemeLog."""
    uid  = session['user_id']
    data = request.get_json(silent=True) or {}
    pid      = data.get('program_id')
    bolum_no = int(data.get('bolum_no', 1))
    sure     = int(data.get('sure', 0))
    if not pid:
        return jsonify({'ok': False}), 400
    existing = execute_query(
        "SELECT kullanici_program_id FROM KullaniciProgram WHERE kullanici_id=%s AND program_id=%s",
        (uid, pid), fetch_one=True
    )
    if existing:
        execute_query(
            "UPDATE KullaniciProgram SET son_bolum_no=%s, son_sure=%s, son_izleme=NOW() "
            "WHERE kullanici_id=%s AND program_id=%s",
            (bolum_no, sure, uid, pid)
        )
    else:
        execute_query(
            "INSERT INTO KullaniciProgram (kullanici_id, program_id, son_bolum_no, son_sure) "
            "VALUES (%s,%s,%s,%s)",
            (uid, pid, bolum_no, sure)
        )
        execute_query(
            "UPDATE Program SET toplam_izlenme = toplam_izlenme + 1 WHERE program_id=%s",
            (pid,)
        )
    return jsonify({'ok': True})


# ── Rating ──────────────────────────────────────────────────────────────────

@user_bp.route('/rate/<int:pid>', methods=['POST'])
@user_only
def rate(pid):
    uid  = session['user_id']
    puan = request.form.get('puan')
    try:
        WatchHistory.set_rating(uid, pid, int(puan))
        flash('Puanınız kaydedildi.', 'success')
    except ValueError as e:
        flash(str(e), 'error')
    return redirect(url_for('user.detail', pid=pid))


# ── Favorites ───────────────────────────────────────────────────────────────

@user_bp.route('/favorite/<int:pid>', methods=['POST'])
@user_only
def toggle_favorite(pid):
    uid = session['user_id']
    added = Favorite.toggle(uid, pid)
    msg = 'Favorilere eklendi.' if added else 'Favorilerden çıkarıldı.'
    flash(msg, 'success')
    next_url = request.form.get('next') or url_for('user.detail', pid=pid)
    return redirect(next_url)


@user_bp.route('/favorites')
@user_only
def favorites():
    uid    = session['user_id']
    tur_id = request.args.get('tur_id', '').strip() or None
    items  = Favorite.get_user_favorites(uid, tur_id=tur_id)
    genres = Genre.get_all()
    return render_template('favorites.html', items=items, genres=genres,
                           selected_tur=tur_id)


# ── Watch History ───────────────────────────────────────────────────────────

@user_bp.route('/history')
@user_only
def history():
    uid   = session['user_id']
    items = WatchHistory.get_history(uid)
    return render_template('history.html', items=items)


# ── Profile ─────────────────────────────────────────────────────────────────

@user_bp.route('/profile', methods=['GET', 'POST'])
@user_only
def profile():
    uid  = session['user_id']
    user = User.find_by_id(uid)
    genres       = Genre.get_all()
    fav_genres   = user.get_favorite_genres()
    fav_ids      = [g['tur_id'] for g in fav_genres]
    stats        = user.get_stats()

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'profile':
            ad   = request.form.get('ad', '').strip()
            soyad= request.form.get('soyad', '').strip()
            dob  = request.form.get('dogum_tarihi', '').strip()
            ulke = request.form.get('ulke', '').strip()
            if not all([ad, soyad, dob, ulke]):
                flash('Tüm alanları doldurunuz.', 'error')
            else:
                user.update_profile(ad, soyad, dob, ulke)
                session['user_name'] = f"{ad} {soyad}"
                flash('Profil güncellendi.', 'success')

        elif action == 'password':
            old    = request.form.get('old_sifre', '').strip()
            new_   = request.form.get('new_sifre', '').strip()
            new2   = request.form.get('new_sifre2', '').strip()
            if not user.check_password(old):
                flash('Mevcut şifre yanlış.', 'error')
            elif len(new_) < 6:
                flash('Yeni şifre en az 6 karakter olmalıdır.', 'error')
            elif new_ != new2:
                flash('Yeni şifreler eşleşmiyor.', 'error')
            else:
                user.update_password(new_)
                flash('Şifre güncellendi.', 'success')

        elif action == 'genres':
            selected = request.form.getlist('favori_turler')
            if len(selected) != 3:
                flash('Tam olarak 3 tür seçmelisiniz.', 'error')
            else:
                user.set_favorite_genres(selected)
                flash('Favori türler güncellendi.', 'success')

        return redirect(url_for('user.profile'))

    return render_template('profile.html',
        user=user, genres=genres, fav_ids=fav_ids, stats=stats
    )
