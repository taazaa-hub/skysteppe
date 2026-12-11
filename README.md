# SkySteppe Travel: Django + AI

F.CSM344 Бие даалт №2. Статик Figma/HTML загварыг Django дээр динамик сайт болгосон, хиймэл оюуны туслахтай.

## Суулгах

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env         # дараа нь .env доторх утгуудыг бөглөнө
python manage.py migrate
python manage.py loaddata initial_data
python manage.py createsuperuser
python manage.py runserver
```

`initial_data` fixture-т 12 чиглэл, 14 нислэг, 6 аяллын багц бий. Fixture-т заасан зургууд `media/destinations/` хавтаст байх ёстой.

## Supabase (PostgreSQL)

1. Supabase дээр **Connect → Session pooler** холболтын мөрийг хуулж, `.env` доторх `DATABASE_URL`-д тавина.
2. `python manage.py migrate`, `python manage.py loaddata initial_data`, `python manage.py createsuperuser` ажиллуулна.
3. Сайт Supabase-ийн Data API ашигладаггүй тул түүнийг унтраана. Эс бөгөөс Django-ийн хүснэгтүүд API-аар ил гарч болзошгүй.

`DATABASE_URL` хоосон бол локал `db.sqlite3` ашиглана.

## Vercel

1. Vercel дээр **Add New → Project** сонгож GitHub repo-г import хийнэ.
2. Environment Variables: `DJANGO_SECRET_KEY`, `DATABASE_URL` (Supabase **Transaction pooler**, port 6543).
3. Deploy. Дараа нь `main` руу push хийх бүрт автоматаар шинэчлэгдэнэ.

Шинэ migration-ийг локал дээрээс `python manage.py migrate` гэж ажиллуулна. Vercel-д файл хадгалагддаггүй тул
чиглэлийн шинэ зургийг локал дээр `media/destinations/`-д нэмээд push хийнэ.

## Бүтэц

| Хэсэг | Файл |
|---|---|
| Models (6): Destination, Flight (FK), TravelPackage (M2M), Booking (FK→User, Flight), ContactMessage, ChatMessage | `airline/models.py` |
| Forms (ModelForm + validation) | `airline/forms.py` |
| Views: FBV + CBV (List/Detail/Create/Update/Delete) | `airline/views.py` |
| URL (`app_name`, `<slug:slug>`, `<int:pk>`) | `airline/urls.py` |
| AI модуль | `airline/ai.py`, `airline/static/airline/js/chat.js` |
| Templates (`base.html` + `partials/` include) | `airline/templates/` |
| Тест (21) | `airline/tests.py`, `python manage.py test` |

## Хуудсууд

`/`, `/flights/` (хайлт, үнээр шүүх), `/destinations/` (хайлт, улсаар шүүх, хуудаслалт), `/destinations/<slug>/`,
`/packages/`, `/packages/<slug>/`, `/about/`, `/contact/`, `/ai/`, `/bookings/` (CRUD, нэвтэрсэн хэрэглэгч),
`/accounts/login/`, `/signup/`, `/admin/`.

## Хиймэл оюун: AI аялал зөвлөх (зөвлөмжийн систем)

**Сонголт:** Зөвлөмж өгөх (recommendation) + чөлөөт текстээр хайх. Гадны API, түлхүүр шаардахгүй, бүрэн үнэгүй.

**Хоёр газар ажиллана:**
1. `/ai/`: Хэрэглэгч "далайн эрэгт дулаан газар", "1 саяас доош шоппинг" гэх мэтээр бичихэд хамгийн тохирох 3 чиглэлийг тохирлын хувь, шалтгаантай нь харуулна.
2. Чиглэлийн дэлгэрэнгүй хуудас: "Танд бас таалагдаж магадгүй" хэсэгт хамгийн төстэй 3 чиглэлийг харуулна.

**Арга (`airline/ai.py`):**
- Чиглэл бүрийн хот, улс, шинж тэмдэг (`tags`), тайлбар, холбогдох багцыг нэг текст болгоно.
- `scikit-learn`-ий `TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5))`-ээр вектор болгоно. Үгийн оронд 3-5 үсгийн хэсэг ашигласан тул монгол хэлний нөхцөл залгавар ("далай", "далайн", "далайд") таарна.
- `cosine_similarity`-гаар хүсэлт болон чиглэлүүдийн төстэй байдлыг тооцно.
- Төстэй чиглэл = 0.85 × текстийн төстэй байдал + 0.15 × үнийн ойролцоо байдал.
- Хүсэлтээс төсвийг ("1 сая", "800 мянга") regex-ээр таньж, үнээр шүүнэ.

**Хадгалалт:** Хүсэлт бүр болон санал болгосон чиглэлүүд `ChatMessage` model-д хадгалагдана (admin → "AI зөвлөмжийн түүх").

**Алдааны боловсруулалт:** Хоосон эсвэл хэт богино хүсэлт, тохирох үр дүн байхгүй, DB хоосон зэрэг үед найрсаг мессеж харуулна, сайт унахгүй.

**Хязгаарлалт:** Загвар утгыг "ойлгодоггүй", зөвхөн үсгийн давхцлаар ажилладаг. "Наран шарлагын газар" гэвэл "далай" tag-тай чиглэлийг олохгүй байж болно. Үр дүнгийн чанар нь admin дээр оруулсан `tags`, тайлбараас шууд хамаарна.
