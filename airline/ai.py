"""
Хиймэл оюуны модуль: SkySteppe AI аялал зөвлөх (зөвлөмжийн систем).

Ашигласан арга: агуулгад суурилсан зөвлөмж (content-based recommendation)
  1. Чиглэл бүрийн хот, улс, шинж тэмдэг (tags), тайлбар, холбогдох багцыг
     нэг текст болгоно.
  2. scikit-learn-ий TfidfVectorizer-ээр текстийг тоон вектор болгоно.
     Монгол хэлний нөхцөл залгаварыг ("далай" / "далайн" / "далайд") тэсвэрлэхийн
     тулд үгийн оронд тэмдэгтийн n-gram (3-5 үсэг) ашиглана.
  3. Хэрэглэгчийн хүсэлт болон чиглэлүүдийн хоорондох cosine similarity-г
     тооцож, хамгийн өндөр оноотойг санал болгоно.

Гадны API, түлхүүр, интернэт шаардахгүй, бүрэн үнэгүй ажиллана.
"""
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .models import Destination

MIN_SCORE = 0.08        # үүнээс бага оноотой бол "тохирохгүй" гэж үзнэ
TEXT_WEIGHT = 0.85      # төстэй чиглэл олоход текстийн жин
PRICE_WEIGHT = 0.15     # төстэй чиглэл олоход үнийн ойролцоо байдлын жин


class AIServiceError(Exception):
    """Хэрэглэгчид харуулж болох найрсаг алдааны мессежтэй exception."""


def destination_document(dest):
    """Нэг чиглэлийг ML-д зориулсан нэг текст болгоно. Tags-ийг 2 дахин давтаж жинг нь өсгөнө."""
    packages = ' '.join(f'{p.name} {p.features} {p.description}' for p in dest.packages.all())
    return ' '.join([
        dest.city, dest.country, dest.airport_code,
        dest.tags, dest.tags,
        dest.description, packages,
    ]).lower()


def _build_model(destinations):
    vectorizer = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), sublinear_tf=True)
    matrix = vectorizer.fit_transform(destination_document(d) for d in destinations)
    return vectorizer, matrix


def parse_budget(text):
    """
    Хүсэлтээс төсвийг (₮) олно. Жишээ: "1 сая", "1.5 сая", "800 мянга", "900000".
    Олдохгүй бол None буцаана.
    """
    text = text.lower().replace(',', '')
    match = re.search(r'(\d+(?:\.\d+)?)\s*(сая|мянга|мян|k)?', text)
    if not match:
        return None
    value = float(match.group(1))
    unit = match.group(2)
    if unit == 'сая':
        value *= 1_000_000
    elif unit in ('мянга', 'мян', 'k'):
        value *= 1_000
    elif value < 10_000:  # "3 хоног", "2 хүн" гэх мэт жижиг тоог төсөв гэж үзэхгүй
        return None
    return int(value)


def _matched_tags(dest, query):
    """Хүсэлтэд аль шинж тэмдэг таарсныг тайлбарлана (үгийн эхний 4 үсгээр)."""
    q = query.lower()
    return [t for t in dest.tag_list() if t[:4].lower() in q]


def recommend(query, top_n=3):
    """
    Чөлөөт текстэн хүсэлтэд хамгийн тохирох чиглэлүүдийг буцаана.
    Буцаах утга: (тайлбар_текст, [{destination, score, reasons}, ...])
    """
    query = (query or '').strip()
    if len(query) < 3:
        raise AIServiceError('Хүсэлтээ арай дэлгэрэнгүй бичнэ үү. Жишээ: "далайн эрэгт дулаан газар".')

    destinations = list(Destination.objects.prefetch_related('packages'))
    if not destinations:
        raise AIServiceError('Одоогоор чиглэлийн мэдээлэл алга байна.')

    try:
        vectorizer, matrix = _build_model(destinations)
        scores = cosine_similarity(vectorizer.transform([query.lower()]), matrix)[0]
    except ValueError:
        raise AIServiceError('Хүсэлтийг боловсруулж чадсангүй. Өөрөөр бичээд үзнэ үү.')

    budget = parse_budget(query)
    ranked = sorted(zip(destinations, scores), key=lambda pair: pair[1], reverse=True)
    if budget:
        ranked = [(d, s) for d, s in ranked if d.price <= budget]
        if not ranked:
            return f'₮{budget:,}-ийн төсөвт багтах нислэг олдсонгүй. Төсвөө нэмээд үзээрэй.', []

    results = [
        {'destination': d, 'score': float(s), 'reasons': _matched_tags(d, query)}
        for d, s in ranked[:top_n] if s >= MIN_SCORE
    ]

    # Текст таараагүй ч төсөв өгсөн бол хамгийн хямдаас нь санал болгоно
    if not results and budget:
        cheapest = sorted((d for d, _ in ranked), key=lambda d: d.price)[:top_n]
        results = [{'destination': d, 'score': 0.0, 'reasons': ['төсөвт багтана']} for d in cheapest]

    if not results:
        return ('Таны хүсэлтэд тохирох чиглэл олдсонгүй. "Далай", "соёл", "шоппинг", '
                '"гэр бүл", "хямд" гэх мэт үгээр хайж үзээрэй.'), []

    intro = f'Таны хүсэлтэд хамгийн тохирох {len(results)} чиглэл'
    if budget:
        intro += f' (₮{budget:,}-ийн төсөвт)'
    return intro + ':', results


def similar_destinations(dest, top_n=3):
    """
    Тухайн чиглэлтэй хамгийн төстэй чиглэлүүд ("Танд бас таалагдаж магадгүй").
    Оноо = 0.85 × текстийн төстэй байдал + 0.15 × үнийн ойролцоо байдал.
    """
    destinations = list(Destination.objects.prefetch_related('packages'))
    if len(destinations) < 2:
        return []
    _, matrix = _build_model(destinations)
    index = next(i for i, d in enumerate(destinations) if d.pk == dest.pk)
    text_scores = cosine_similarity(matrix[index], matrix)[0]

    max_price = max(d.price for d in destinations) or 1
    scored = []
    for i, other in enumerate(destinations):
        if i == index:
            continue
        price_score = 1 - abs(other.price - dest.price) / max_price
        scored.append((other, TEXT_WEIGHT * text_scores[i] + PRICE_WEIGHT * price_score))
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return [d for d, _ in scored[:top_n]]
