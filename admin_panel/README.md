# Fitness Zali — Admin Panel

Fitness zallar uchun to‘liq boshqaruv tizimi (Web Admin Panel).

> Ushbu loyiha alohida, mustaqil loyiha sifatida `admin_panel/` papkasida joylashgan.
> Repo ildizidagi Telegram-bot (eski o‘quv markazi loyihasi) **o‘zgartirilmagan**.

---

## 1. Texnologiyalar

| Qatlam | Texnologiya |
|---|---|
| Backend | Python 3.11 + **FastAPI** (REST API) |
| ORM | **SQLAlchemy 2.0** |
| Ma'lumotlar bazasi | **SQLite** (fayl: `gym.db`) — serverda hech qanday qo‘shimcha sozlama talab qilmaydi |
| Migratsiyalar | **Alembic** |
| Validatsiya | **Pydantic v2** |
| Auth | **JWT** (HttpOnly cookie) + **bcrypt** parollar |
| Frontend | **Jinja2** server-rendered sahifalar + oniy interaktivlik uchun vanillа JS |
| Grafiklar | **Chart.js** (CDN) |
| API hujjatlar | Avtomatik: `/docs` (Swagger), `/redoc` |

---

## 2. Loyiha strukturasi

```
admin_panel/
├── app/
│   ├── main.py              # FastAPI ilova kirish nuqtasi
│   ├── config.py            # .env dan sozlamalar
│   ├── database.py          # SQLAlchemy engine, session, init_db
│   ├── models.py            # Database jadvallar (SQLAlchemy modellar)
│   ├── schemas.py           # Pydantic validatsiya schemalari
│   ├── security.py          # bcrypt + JWT
│   ├── deps.py              # Auth dependency (get_current_admin)
│   ├── services.py          # Hisob-kitob logikasi (qarz, revenue, status)
│   ├── seed.py              # Default admin + demo ma'lumotlar
│   ├── routers/
│   │   ├── auth.py          # Login / logout / me
│   │   ├── pages.py         # HTML sahifalar
│   │   ├── dashboard.py     # Dashboard statistika
│   │   ├── clients.py       # Mijozlar CRUD + qidiruv + filter (pagination)
│   │   ├── memberships.py   # Mijozga abonement biriktirish
│   │   ├── membership_types.py  # Abonement turlari CRUD
│   │   ├── payments.py      # To‘lovlar CRUD
│   │   ├── visits.py        # Tashriflar, check-in / check-out
│   │   ├── expiring.py      # Muddati tugayotganlar (bugun/3/7/expired)
│   │   ├── debtors.py       # Qarzdorlar ro‘yxati
│   │   ├── statistics.py    # Keng statistik hisobotlar
│   │   └── settings.py      # Zal nomi, parolni o‘zgartirish
│   ├── templates/           # Jinja2 HTML sahifalar
│   └── static/
│       ├── css/style.css    # Zamonaviy minimal dizayn
│       └── js/              # app.js, login.js
├── alembic/                 # Migratsiyalar (versions/)
├── alembic.ini
├── requirements.txt
├── .env.example             # Sozlamalar namunasi
├── run.py                   # Uvicorn developer starter
├── start.sh                 # Linux/server uchun installyatsiya + ishga tushirish
└── start.bat                # Windows uchun starter
```

---

## 3. Database struktura

```
admins            — admin foydalanuvchilar (login, bcrypt parol)
clients           — mijozlar (ism, familiya, telefon, tug'ilgan sana, jins, izoh, ro'yxat sanasi)
membership_types  — abonement turlari (nom, muddat-kun, narx, status)  [1 oy, 3 oy, 6 oy, 12 oy]
memberships       — mijoz abonementlari (client_id, type_id, boshlanish, tugash, narx)
                     → tugash sanasi = boshlanish + type.duration_days (avtomatik)
payments          — to'lovlar (client_id, membership_id?, summa, sana, turi, izoh)
                     → to'langan summa va qarz shu jadvaldan avtomatik hisoblanadi
visits            — tashriflar (client_id, sana, kirish vaqti, chiqish vaqti)
system_settings   — kalit/qiymat sozlamalar (zal nomi va h.k.)
```

**Relationships:**
- `clients 1—N memberships` (cascade delete)
- `membership_types 1—N memberships` (o‘chirish taqiqlangan, RESTRICT)
- `clients 1—N payments`, `memberships 1—N payments` (SET NULL)
- `clients 1—N visits` (cascade delete)
- `admins 1—N` (yolg‘iz tizim, JWT auth)

---

## 4. Ishga tushirish

### Lokal (Windows)
```bat
cd admin_panel
start.bat
:: yoki qo'lda:
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env        :: SECRET_KEY va parolni o'zgartiring
python -m alembic upgrade head
python run.py                 :: http://localhost:8000
```

### Server (Linux VPS)
```bash
cd admin_panel
chmod +x start.sh
./start.sh
```
yoki qo‘lda:
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m alembic upgrade head
gunicorn app.main:app -w 3 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
```

> Serverda doimiy ishlashi uchun **systemd** service misoli:
```ini
[Unit]
Description=Fitness Gym Admin Panel
After=network.target

[Service]
WorkingDirectory=/var/www/admin_panel
ExecStart=/var/www/admin_panel/.venv/bin/gunicorn app.main:app -w 3 -k uvicorn.workers.UvicornWorker -b 127.0.0.1:8000
Restart=always

[Install]
WantedBy=multi-user.target
```
Va tashqi dunyoga chiqarish uchun **Nginx** reverse-proxy + HTTPS (certbot) ishlatish tavsiya etiladi. HTTPS bo‘lsa `.env` da `COOKIE_SECURE=true` qiling.

---

## 5. Admin login ma'lumotlarini sozlash

Birinchi ishga tushishda `.env` dan default admin yaratiladi:

```ini
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
```

**MUHIM:** Login sahifadan ikkinchi admin yaratilmaydi — jadvalga to‘g‘ridan-to‘g‘ri qo‘shish kerak (xavfsizlik uchun). Parolni birinchi ishga tushirgandan so‘ng **Sozlamalar → Parolni o‘zgartirish** orqali almashtiring. `SECRET_KEY`ni albatta o‘zgartiring:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## 6. Bajarilgan funksiyalar

**Auth:** login/logout, JWT cookie, bcrypt, 5 ta muvaffaqiyatsiz urinishdan keyin 5 daqiqa blokirovka, barcha API himoyalangan.

**Dashboard:** jami mijozlar, aktiv/expired abonementlar, 3 va 7 kun ichida tugaydiganlar, bugungi tashriflar, bugungi va oylik tushum, qarzdorlar (soni + qarzi), 14 kunlik grafiklar (tushum bar-charti, tashriflar line-charti).

**Mijozlar:** qo‘shish/tahrirlash/o‘chirish, ism/telefon bo‘yicha qidiruv, abonement turi va status (aktiv/tugash arafasida/tugagan/qarzdor/abonementsiz) filtrlari, sahifalash, har bir mijoz sahifasida abonement tarixi, to‘lovlar, tashriflar va qarzdorlik to‘liq ko‘rinadi.

**Abonementlar (tariflar):** CRUD — nom, muddat, narx, izoh, faol/nofaol. Mijozga biriktirilganda tugash sanasi avtomatik hisoblanadi, to‘langan/dastlabki to‘lov orqali qarz darxol ko‘rinadi.

**Muddati tugayotganlar:** tablar — bugun tugaydi / 3 kun / 7 kun / tugagan; rang bilan ajratilgan statuslar; davlat kartalari.

**To‘lovlar:** qo‘shish (mijoz, summa, sana, abonement, naqd/karta/o‘tkazma, izoh), tahrirlash, o‘chirish; jami narx / to‘langan / qarz avtomatik; qidiruv va `payment_type` filtri.

**Tashriflar:** check-in (kirish vaqti avtomatik), check-out, sana/ mijoz filtrlari, "ichkarida" statusi, bugungi soni grafikda.

**Qarzdorlar:** alohida sahifa — mijoz, abonement, umumiy narx, to‘langan, qarz, muddat; jami qarz miqdori.

**Statistika:** bugungi/haftalik/oylik/yillik tushum, yangi mijozlar (oy/yil), aktiv va tugagan abonementlar, tashriflar — 6 ta grafik (oylik bar, kunlik line, yangi mijozlar bar, tashriflar line, haftalik bar, status donut).

**Sozlamalar:** zal nomi, parolni o‘zgartirish.

**API hujjatlari:** `/docs` (avtomatik Swagger), barcha CRUD endpointlar JSON.

**Xavfsizlik:** validatsiya (Pydantic `extra="forbid"`), JWT HttpOnly+SameSite=Strict cookie, bcrypt, SQL injection xavfsiz SQLAlchemy query, Jinja2 autoescape (XSS), brone/login blokirovkasi, `.env` dan maxfiy sozlamalar, `.env`/`*.db` gitignore’da.

---

## 7. Deployment (GitHub → Server)

```bash
git add admin_panel
git commit -m "Fitness gym admin panel"
git push origin main
```
Serverda:
```bash
git clone <repo-url>
cd repo/admin_panel
./start.sh
```
Port 8000. `/docs` — API hujjatlari.