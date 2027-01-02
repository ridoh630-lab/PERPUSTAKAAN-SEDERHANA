from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = 'kunci_rahasia_perpustakaan'
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def get_db():
    conn = sqlite3.connect(os.path.join(BASE_DIR, 'perpustakaan.db'))
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS PETUGAS (
            id_petugas INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            nama_petugas TEXT NOT NULL,
            no_hp TEXT,
            alamat TEXT
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ANGGOTA (
            id_anggota INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            nama_anggota TEXT NOT NULL,
            no_hp TEXT,
            alamat TEXT
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS BUKU (
            id_buku INTEGER PRIMARY KEY AUTOINCREMENT,
            judul_buku TEXT NOT NULL,
            penulis TEXT NOT NULL,
            stok INTEGER NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS PEMINJAMAN (
            id_peminjaman INTEGER PRIMARY KEY AUTOINCREMENT,
            id_anggota INTEGER,
            id_buku INTEGER,
            id_petugas INTEGER,
            tanggal_pinjam DATE,
            tanggal_jatuh_tempo DATE,
            status TEXT,
            FOREIGN KEY (id_anggota) REFERENCES ANGGOTA(id_anggota),
            FOREIGN KEY (id_buku) REFERENCES BUKU(id_buku),
            FOREIGN KEY (id_petugas) REFERENCES PETUGAS(id_petugas)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS PENGEMBALIAN (
            id_pengembalian INTEGER PRIMARY KEY AUTOINCREMENT,
            id_peminjaman INTEGER UNIQUE,
            id_petugas INTEGER,
            tanggal_kembali DATE,
            denda INTEGER DEFAULT 0,
            FOREIGN KEY (id_peminjaman) REFERENCES PEMINJAMAN(id_peminjaman),
            FOREIGN KEY (id_petugas) REFERENCES PETUGAS(id_petugas)
        )
    ''')
    cursor.execute("SELECT * FROM PETUGAS WHERE username = 'admin'")
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO PETUGAS (username, password, nama_petugas, no_hp, alamat) VALUES (?, ?, ?, ?, ?)",
            ('admin', 'admin123', 'Administrator', '08123456789', 'Perpustakaan')
        )
    conn.commit()
    conn.close()

@app.route('/', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db()
        petugas = conn.execute("SELECT * FROM PETUGAS WHERE username = ? AND password = ?", (username, password)).fetchone()
        if petugas:
            conn.close()
            session['user_id'] = petugas['id_petugas']
            session['nama'] = petugas['nama_petugas']
            session['role'] = 'petugas'
            return redirect(url_for('dashboard_petugas'))
            
        anggota = conn.execute("SELECT * FROM ANGGOTA WHERE username = ? AND password = ?", (username, password)).fetchone()
        conn.close()
        if anggota:
            session['user_id'] = anggota['id_anggota']
            session['nama'] = anggota['nama_anggota']
            session['role'] = 'anggota'
            return redirect(url_for('dashboard_anggota'))
            
        error = "Username atau Password salah!"
    return render_template('login.html', error=error)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        conn = get_db()
        conn.execute("INSERT INTO ANGGOTA (username, password, nama_anggota, no_hp, alamat) VALUES (?, ?, ?, ?, ?)",
                     (request.form['username'], request.form['password'], request.form['nama_anggota'], request.form['no_hp'], request.form['alamat']))
        conn.commit()
        conn.close()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/petugas')
def dashboard_petugas():
    if session.get('role') != 'petugas':
        return redirect(url_for('login'))
    conn = get_db()
    jml_buku = conn.execute("SELECT COUNT(*) FROM BUKU").fetchone()[0]
    jml_anggota = conn.execute("SELECT COUNT(*) FROM ANGGOTA").fetchone()[0]
    jml_pinjam = conn.execute("SELECT COUNT(*) FROM PEMINJAMAN WHERE status != 'Dikembalikan'").fetchone()[0]
    conn.close()
    return render_template('dashboard_petugas.html', nama=session.get('nama'), jml_buku=jml_buku, jml_anggota=jml_anggota, jml_pinjam=jml_pinjam)

@app.route('/petugas/buku')
def menu_buku():
    if session.get('role') != 'petugas':
        return redirect(url_for('login'))
    conn = get_db()
    buku = conn.execute("SELECT * FROM BUKU").fetchall()
    conn.close()
    return render_template('menu_buku.html', daftar_buku=buku, nama=session.get('nama'))
@app.route('/buku/tambah', methods=['POST'])
def tambah_buku():
    if session.get('role') == 'petugas':
        conn = get_db()
        conn.execute("INSERT INTO BUKU (judul_buku, penulis, stok) VALUES (?, ?, ?)",
                     (request.form['judul_buku'], request.form['penulis'], request.form['stok']))
        conn.commit()
        conn.close()
    return redirect(url_for('menu_buku'))

@app.route('/buku/edit/<int:id_buku>', methods=['GET', 'POST'])
def edit_buku(id_buku):
    if session.get('role') != 'petugas':
        return redirect(url_for('login'))
    conn = get_db()
    if request.method == 'POST':
        conn.execute("UPDATE BUKU SET judul_buku = ?, penulis = ?, stok = ? WHERE id_buku = ?",
                     (request.form['judul_buku'], request.form['penulis'], request.form['stok'], id_buku))
        conn.commit()
        conn.close()
        return redirect(url_for('menu_buku'))
    buku = conn.execute("SELECT * FROM BUKU WHERE id_buku = ?", (id_buku,)).fetchone()
    conn.close()
    return render_template('edit_buku.html', buku=buku)

@app.route('/buku/hapus/<int:id_buku>')
def hapus_buku(id_buku):
    if session.get('role') == 'petugas':
        conn = get_db()
        conn.execute("DELETE FROM BUKU WHERE id_buku = ?", (id_buku,))
        conn.commit()
        conn.close()
    return redirect(url_for('menu_buku'))

@app.route('/petugas/anggota')
def menu_anggota():
    if session.get('role') != 'petugas':
        return redirect(url_for('login'))
    conn = get_db()
    anggota = conn.execute("SELECT * FROM ANGGOTA").fetchall()
    conn.close()
    return render_template('menu_anggota.html', daftar_anggota=anggota, nama=session.get('nama'))

@app.route('/anggota/tambah', methods=['POST'])
def tambah_anggota():
    if session.get('role') == 'petugas':
        conn = get_db()
        conn.execute("INSERT INTO ANGGOTA (username, password, nama_anggota, no_hp, alamat) VALUES (?, ?, ?, ?, ?)",
                     (request.form['username'], request.form['password'], request.form['nama_anggota'], request.form['no_hp'], request.form['alamat']))
        conn.commit()
        conn.close()
    return redirect(url_for('menu_anggota'))

@app.route('/anggota/edit/<int:id_anggota>', methods=['GET', 'POST'])
def edit_anggota(id_anggota):
    if session.get('role') != 'petugas':
        return redirect(url_for('login'))
    conn = get_db()
    if request.method == 'POST':
        conn.execute("UPDATE ANGGOTA SET nama_anggota = ?, username = ?, password = ?, no_hp = ?, alamat = ? WHERE id_anggota = ?",
                     (request.form['nama_anggota'], request.form['username'], request.form['password'], request.form['no_hp'], request.form['alamat'], id_anggota))
        conn.commit()
        conn.close()
        return redirect(url_for('menu_anggota'))
    anggota = conn.execute("SELECT * FROM ANGGOTA WHERE id_anggota = ?", (id_anggota,)).fetchone()
    conn.close()
    return render_template('edit_anggota.html', anggota=anggota)

@app.route('/anggota/hapus/<int:id_anggota>')
def hapus_anggota(id_anggota):
    if session.get('role') == 'petugas':
        conn = get_db()
        conn.execute("DELETE FROM ANGGOTA WHERE id_anggota = ?", (id_anggota,))
        conn.commit()
        conn.close()
    return redirect(url_for('menu_anggota'))

@app.route('/petugas/transaksi')
def menu_transaksi():
    if session.get('role') != 'petugas':
        return redirect(url_for('login'))
    conn = get_db()
    peminjaman = conn.execute('''
        SELECT P.*, A.nama_anggota, B.judul_buku, K.tanggal_kembali, K.denda 
        FROM PEMINJAMAN P
        JOIN ANGGOTA A ON P.id_anggota = A.id_anggota
        JOIN BUKU B ON P.id_buku = B.id_buku
        LEFT JOIN PENGEMBALIAN K ON P.id_peminjaman = K.id_peminjaman
    ''').fetchall()
    conn.close()
    return render_template('menu_transaksi.html', daftar_pinjam=peminjaman, nama=session.get('nama'))

@app.route('/pinjam/konfirmasi/<int:id_peminjaman>')
def konfirmasi_pinjam(id_peminjaman):
    if session.get('role') == 'petugas':
        conn = get_db()
        pinjam = conn.execute("SELECT * FROM PEMINJAMAN WHERE id_peminjaman = ?", (id_peminjaman,)).fetchone()
        if pinjam and pinjam['status'] == 'Menunggu Konfirmasi':
            conn.execute("UPDATE PEMINJAMAN SET status = 'Dipinjam', id_petugas = ? WHERE id_peminjaman = ?",
                         (session['user_id'], id_peminjaman))
            conn.execute("UPDATE BUKU SET stok = stok - 1 WHERE id_buku = ?", (pinjam['id_buku'],))
            conn.commit()
        conn.close()
    return redirect(url_for('menu_transaksi'))

@app.route('/kembali/proses/<int:id_peminjaman>')
def proses_kembali(id_peminjaman):
    if session.get('role') == 'petugas':
        conn = get_db()
        pinjam = conn.execute("SELECT * FROM PEMINJAMAN WHERE id_peminjaman = ?", (id_peminjaman,)).fetchone()
        if pinjam and pinjam['status'] != 'Dikembalikan':
            tgl_kembali = datetime.now().strftime('%Y-%m-%d')
            jatuh_tempo = datetime.strptime(pinjam['tanggal_jatuh_tempo'], '%Y-%m-%d')
            hari_telat = (datetime.now() - jatuh_tempo).days
            denda = hari_telat * 2000 if hari_telat > 0 else 0
            
            conn.execute("UPDATE PEMINJAMAN SET status = 'Dikembalikan' WHERE id_peminjaman = ?", (id_peminjaman,))
            conn.execute("INSERT INTO PENGEMBALIAN (id_peminjaman, id_petugas, tanggal_kembali, denda) VALUES (?, ?, ?, ?)",
                         (id_peminjaman, session['user_id'], tgl_kembali, denda))
            conn.execute("UPDATE BUKU SET stok = stok + 1 WHERE id_buku = ?", (pinjam['id_buku'],))
            conn.commit()
        conn.close()
    return redirect(url_for('menu_transaksi'))

@app.route('/anggota')
def dashboard_anggota():
    if session.get('role') != 'anggota':
        return redirect(url_for('login'))
    conn = get_db()
    jml_buku = conn.execute("SELECT COUNT(*) FROM BUKU").fetchone()[0]
    pinjam_aktif = conn.execute("SELECT COUNT(*) FROM PEMINJAMAN WHERE id_anggota = ? AND status != 'Dikembalikan'", (session['user_id'],)).fetchone()[0]
    conn.close()
    return render_template('dashboard_anggota.html', nama=session.get('nama'), jml_buku=jml_buku, pinjam_aktif=pinjam_aktif)

@app.route('/anggota/katalog')
def katalog_buku():
    if session.get('role') != 'anggota':
        return redirect(url_for('login'))
    conn = get_db()
    buku = conn.execute("SELECT * FROM BUKU").fetchall()
    conn.close()
    return render_template('katalog_buku.html', daftar_buku=buku, nama=session.get('nama'))

@app.route('/anggota/riwayat')
def riwayat_anggota():
    if session.get('role') != 'anggota':
        return redirect(url_for('login'))
    conn = get_db()
    riwayat = conn.execute('''
        SELECT P.*, B.judul_buku, K.tanggal_kembali, K.denda 
        FROM PEMINJAMAN P
        JOIN BUKU B ON P.id_buku = B.id_buku
        LEFT JOIN PENGEMBALIAN K ON P.id_peminjaman = K.id_peminjaman
        WHERE P.id_anggota = ?
    ''', (session['user_id'],)).fetchall()
    conn.close()
    return render_template('riwayat_anggota.html', riwayat_pinjam=riwayat, nama=session.get('nama'))

@app.route('/anggota/pinjam/<int:id_buku>')
def ajukan_pinjam(id_buku):
    if session.get('role') == 'anggota':
        conn = get_db()
        tgl_pinjam = datetime.now().strftime('%Y-%m-%d')
        tgl_tempo = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')
        conn.execute("INSERT INTO PEMINJAMAN (id_anggota, id_buku, id_petugas, tanggal_pinjam, tanggal_jatuh_tempo, status) VALUES (?, ?, NULL, ?, ?, 'Menunggu Konfirmasi')",
                     (session['user_id'], id_buku, tgl_pinjam, tgl_tempo))
        conn.commit()
        conn.close()
    return redirect(url_for('riwayat_anggota'))

@app.route('/anggota/kembali/<int:id_peminjaman>')
def ajukan_kembali(id_peminjaman):
    if session.get('role') == 'anggota':
        conn = get_db()
        conn.execute("UPDATE PEMINJAMAN SET status = 'Pengajuan Kembali' WHERE id_peminjaman = ?", (id_peminjaman,))
        conn.commit()
        conn.close()
    return redirect(url_for('riwayat_anggota'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)