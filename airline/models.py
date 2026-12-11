from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Destination(models.Model):
    """Нислэгийн чиглэл (хот)."""
    city = models.CharField('Хот', max_length=80)
    country = models.CharField('Улс', max_length=80)
    slug = models.SlugField('Slug', max_length=90, unique=True, blank=True)
    airport_code = models.CharField('Нисэх буудлын код', max_length=3)
    description = models.TextField('Тайлбар', blank=True)
    tags = models.CharField(
        'Шинж тэмдэг', max_length=200, blank=True,
        help_text='Таслалаар тусгаарлана. Жишээ: далай, дулаан, гэр бүл. AI зөвлөмжид ашиглагдана.'
    )
    image = models.ImageField('Зураг', upload_to='destinations/', blank=True)
    price = models.PositiveIntegerField('Нэг талын үнэ (₮)')
    is_featured = models.BooleanField('Нүүр хуудсанд онцлох', default=False)
    created_at = models.DateTimeField('Үүсгэсэн', auto_now_add=True)

    class Meta:
        ordering = ['city']
        verbose_name = 'Чиглэл'
        verbose_name_plural = 'Чиглэлүүд'

    def __str__(self):
        return f'{self.city} ({self.airport_code})'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.airport_code)
        super().save(*args, **kwargs)

    def tag_list(self):
        return [t.strip() for t in self.tags.split(',') if t.strip()]

    def get_absolute_url(self):
        return reverse('airline:destination_detail', kwargs={'slug': self.slug})


class Flight(models.Model):
    """Тогтмол нислэг. Destination-тэй ForeignKey-ээр холбогдоно."""
    code = models.CharField('Нислэгийн код', max_length=10, unique=True)
    origin = models.CharField('Хаанаас', max_length=80, default='Улаанбаатар')
    destination = models.ForeignKey(
        Destination, on_delete=models.CASCADE, related_name='flights', verbose_name='Чиглэл'
    )
    departure_time = models.TimeField('Хөөрөх цаг')
    arrival_time = models.TimeField('Буух цаг')
    days = models.CharField('Нисэх гарагууд', max_length=50)
    price = models.PositiveIntegerField('Үнэ (₮)')
    seats = models.PositiveSmallIntegerField('Суудлын тоо', default=180)

    class Meta:
        ordering = ['departure_time']
        verbose_name = 'Нислэг'
        verbose_name_plural = 'Нислэгүүд'

    def __str__(self):
        return f'{self.code}: {self.origin} → {self.destination.city}'


class TravelPackage(models.Model):
    """Аяллын багц. Олон чиглэлтэй ManyToMany-аар холбогдоно."""
    name = models.CharField('Нэр', max_length=120)
    slug = models.SlugField('Slug', max_length=130, unique=True)
    destinations = models.ManyToManyField(Destination, related_name='packages', verbose_name='Чиглэлүүд')
    price = models.PositiveIntegerField('Үнэ (₮)')
    nights = models.PositiveSmallIntegerField('Хоног')
    features = models.TextField('Багтсан зүйлс', help_text='Мөр бүрт нэг зүйл бичнэ')
    description = models.TextField('Тайлбар', blank=True)
    featured = models.BooleanField('Онцлох', default=False)
    start_date = models.DateField('Эхлэх огноо', null=True, blank=True)

    class Meta:
        ordering = ['price']
        verbose_name = 'Аяллын багц'
        verbose_name_plural = 'Аяллын багцууд'

    def __str__(self):
        return self.name

    def feature_list(self):
        return [line.strip() for line in self.features.splitlines() if line.strip()]

    def get_absolute_url(self):
        return reverse('airline:package_detail', kwargs={'slug': self.slug})


class Booking(models.Model):
    """Хэрэглэгчийн захиалга. CRUD үйлдэл энэ model дээр хийгдэнэ."""
    SEAT_CLASSES = [('economy', 'Энгийн'), ('business', 'Бизнес')]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings', verbose_name='Хэрэглэгч'
    )
    flight = models.ForeignKey(Flight, on_delete=models.PROTECT, related_name='bookings', verbose_name='Нислэг')
    full_name = models.CharField('Зорчигчийн нэр', max_length=100)
    phone = models.CharField('Утас', max_length=20)
    travel_date = models.DateField('Нислэгийн огноо')
    passengers = models.PositiveSmallIntegerField('Зорчигчийн тоо', default=1)
    seat_class = models.CharField('Зэрэглэл', max_length=10, choices=SEAT_CLASSES, default='economy')
    note = models.TextField('Нэмэлт тэмдэглэл', blank=True)
    created_at = models.DateTimeField('Үүсгэсэн', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Захиалга'
        verbose_name_plural = 'Захиалгууд'

    def __str__(self):
        return f'{self.full_name}: {self.flight.code} ({self.travel_date})'

    @property
    def total_price(self):
        multiplier = 2 if self.seat_class == 'business' else 1
        return self.flight.price * self.passengers * multiplier


class ContactMessage(models.Model):
    """Холбоо барих хуудаснаас ирсэн зурвас."""
    name = models.CharField('Нэр', max_length=100)
    email = models.EmailField('И-мэйл')
    message = models.TextField('Зурвас')
    created_at = models.DateTimeField('Илгээсэн', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Холбоо барих зурвас'
        verbose_name_plural = 'Холбоо барих зурвасууд'

    def __str__(self):
        return f'{self.name} <{self.email}>'


class ChatMessage(models.Model):
    """AI аялал зөвлөхөд илгээсэн хүсэлт ба санал болгосон үр дүн."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='chat_messages', verbose_name='Хэрэглэгч'
    )
    session_key = models.CharField('Session', max_length=40, db_index=True)
    question = models.TextField('Хүсэлт')
    answer = models.TextField('Санал болгосон', blank=True)
    is_error = models.BooleanField('Алдаа гарсан', default=False)
    created_at = models.DateTimeField('Огноо', auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        verbose_name = 'AI зөвлөмжийн түүх'
        verbose_name_plural = 'AI зөвлөмжийн түүх'

    def __str__(self):
        return self.question[:50]
