import tkinter as tk
from tkinter import ttk, messagebox
import pyodbc
from datetime import datetime

LOGGED_IN_USER = None

def get_connection():
    try:
        conn_str = (
            'DRIVER={SQL Server};'
            'SERVER=localhost\\SQLEXPRESS;'
            'DATABASE=SulamaProjesiVeritabanı;'
            'Trusted_Connection=yes;'
        )
        return pyodbc.connect(conn_str)
    except Exception as e:
        messagebox.showerror("Bağlantı Hatası", f"Hata: {e}")
        return None

def attempt_login():
    global LOGGED_IN_USER
    u_name = login_user_entry.get()
    u_pass = login_pass_entry.get()
    
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Yoneticiler WHERE KullaniciAdi = ? AND Sifre = ?", (u_name, u_pass))
        user = cursor.fetchone()
        
        if user:
            LOGGED_IN_USER = u_name
            login_window.destroy()
            open_main_dashboard()
        else:
            messagebox.showerror("Hata", "Kullanıcı adı veya şifre hatalı!")
        conn.close()

def open_main_dashboard():
    global live_tree, history_tree, sensor_entry, humidity_entry
    
    root = tk.Tk()
    root.title(f"Akıllı Sulama Sistemi - Yönetici: {LOGGED_IN_USER}")
    root.geometry("900x700")

    def refresh_all():
        for row in live_tree.get_children(): live_tree.delete(row)
        for row in history_tree.get_children(): history_tree.delete(row)
        
        conn = get_connection()
        if conn:
            cursor = conn.cursor()
            
            cursor.execute("SELECT TarlaID, TarlaAdi, AnlikNem, SulamaAktifMi FROM v_TarlaCanliDurum WHERE KullaniciAdi = ?", (LOGGED_IN_USER,))
            for row in cursor.fetchall():
                durum = "SULANIYOR" if row.SulamaAktifMi == 1 else "BEKLEMEDE"
                live_tree.insert("", tk.END, values=(row.TarlaID, row.TarlaAdi, f"%{row.AnlikNem}", durum))
            
            history_query = """
                SELECT T.TarlaAdi, G.BaslangicTarihi, G.BitisTarihi,
                DATEDIFF(MINUTE, G.BaslangicTarihi, ISNULL(G.BitisTarihi, GETDATE())) as SureDakika
                FROM SulamaGecmisi G
                JOIN Tarlalar T ON G.TarlaID = T.TarlaID
                JOIN Yoneticiler Y ON T.YoneticiID = Y.YoneticiID
                WHERE Y.KullaniciAdi = ?
                ORDER BY G.BaslangicTarihi DESC
            """
            cursor.execute(history_query, (LOGGED_IN_USER,))
            for row in cursor.fetchall():
                b_tarih = row.BaslangicTarihi.strftime("%d/%m %H:%M")
                bit_tarih = row.BitisTarihi.strftime("%d/%m %H:%M") if row.BitisTarihi else "DEVAM EDİYOR"
                history_tree.insert("", tk.END, values=(row.TarlaAdi, b_tarih, bit_tarih, f"{row.SureDakika} dk"))
            
            conn.close()

    def send_data():
        s_id = sensor_entry.get()
        n_val = humidity_entry.get()
        if s_id and n_val:
            conn = get_connection()
            if conn:
                try:
                    cursor = conn.cursor()
                    cursor.execute("INSERT INTO NemKayitlari (SensorID, NemOrani, KayitTarihi) VALUES (?, ?, ?)", 
                                   (int(s_id), float(n_val), datetime.now()))
                    conn.commit()
                    refresh_all()
                except Exception as e: messagebox.showerror("Hata", f"İşlem reddedildi: {e}")
                finally: conn.close()

    frame_live = tk.LabelFrame(root, text=" Canlı Tarla Durumu ", padx=10, pady=5)
    frame_live.pack(padx=15, pady=5, fill="both", expand=True)

    live_cols = ("ID", "Tarla Adı", "Nem", "Vana Durumu")
    live_tree = ttk.Treeview(frame_live, columns=live_cols, show="headings", height=5)
    for col in live_cols: live_tree.heading(col, text=col); live_tree.column(col, width=150, anchor="center")
    live_tree.pack(fill="both", expand=True)

    frame_hist = tk.LabelFrame(root, text=" Sulama Geçmişi ", padx=10, pady=5)
    frame_hist.pack(padx=15, pady=5, fill="both", expand=True)

    hist_cols = ("Tarla", "Başlangıç", "Bitiş", "Süre")
    history_tree = ttk.Treeview(frame_hist, columns=hist_cols, show="headings", height=8)
    for col in hist_cols: history_tree.heading(col, text=col); history_tree.column(col, width=150, anchor="center")
    history_tree.pack(fill="both", expand=True)

    frame_ctrl = tk.Frame(root)
    frame_ctrl.pack(pady=10)

    tk.Label(frame_ctrl, text="Sensör ID:").grid(row=0, column=0)
    sensor_entry = tk.Entry(frame_ctrl, width=10)
    sensor_entry.grid(row=0, column=1, padx=5)

    tk.Label(frame_ctrl, text="Nem (%):").grid(row=0, column=2)
    humidity_entry = tk.Entry(frame_ctrl, width=10)
    humidity_entry.grid(row=0, column=3, padx=5)

    tk.Button(frame_ctrl, text="VERİ GÖNDER", command=send_data, bg="#2980b9", fg="white").grid(row=0, column=4, padx=10)

    refresh_all()
    root.mainloop()

login_window = tk.Tk()
login_window.title("Sistem Girişi")
login_window.geometry("300x250")

tk.Label(login_window, text="AKILLI SULAMA SİSTEMİ", font=("Arial", 12, "bold")).pack(pady=10)
tk.Label(login_window, text="Kullanıcı Adı:").pack()
login_user_entry = tk.Entry(login_window); login_user_entry.pack()
tk.Label(login_window, text="Şifre:").pack()
login_pass_entry = tk.Entry(login_window, show="*"); login_pass_entry.pack()
tk.Button(login_window, text="Giriş Yap", command=attempt_login, bg="#2c3e50", fg="white", width=15).pack(pady=20)

login_window.mainloop()