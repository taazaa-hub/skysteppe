from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from django.contrib.humanize.templatetags.humanize import intcomma

from .ai import AIServiceError, recommend, similar_destinations
from .forms import BookingForm, ChatForm, ContactForm, SignUpForm
from .models import Booking, ChatMessage, Destination, Flight, TravelPackage


# ---------- Нийтийн хуудсууд (Function-based views) ----------

def index(request):
    return render(request, 'airline/index.html', {
        'destinations': Destination.objects.filter(is_featured=True)[:3],
        'recommended': Flight.objects.select_related('destination').order_by('price')[:6],
        'featured_package': TravelPackage.objects.filter(featured=True).first(),
        'contact_form': ContactForm(),
    })


def about(request):
    return render(request, 'airline/about.html', {
        'destination_count': Destination.objects.count(),
        'flight_count': Flight.objects.count(),
    })


def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            msg = form.save()
            messages.success(request, f'Баярлалаа, {msg.name}! Таны зурвасыг хүлээн авлаа.')
            return redirect('airline:contact')
        messages.error(request, 'Маягтын алдааг засна уу.')
    return render(request, 'airline/contact.html', {'form': form})


def package_detail(request, slug):
    package = get_object_or_404(TravelPackage.objects.prefetch_related('destinations'), slug=slug)
    return render(request, 'airline/package_detail.html', {'package': package})


def signup(request):
    form = SignUpForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f'Тавтай морил, {user.username}!')
        return redirect('airline:index')
    return render(request, 'registration/signup.html', {'form': form})


# ---------- Class-based views ----------

class FlightListView(ListView):
    """Нислэгийн жагсаалт + хайлт/шүүлт (хот, дээд үнэ)."""
    model = Flight
    template_name = 'airline/flights.html'
    context_object_name = 'flights'

    def get_queryset(self):
        qs = super().get_queryset().select_related('destination')
        query = self.request.GET.get('to', '').strip()
        city = query.split('·')[0].strip()  # "Сөүл · ICN" → "Сөүл"
        if city:
            qs = qs.filter(Q(destination__city__icontains=city) | Q(destination__airport_code__iexact=city))
        max_price = self.request.GET.get('max_price', '')
        if max_price.isdigit():
            qs = qs.filter(price__lte=int(max_price))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['query'] = self.request.GET.get('to', '')
        ctx['max_price'] = self.request.GET.get('max_price', '')
        return ctx


class DestinationListView(ListView):
    model = Destination
    template_name = 'airline/destinations.html'
    context_object_name = 'destinations'
    paginate_by = 6

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(Q(city__icontains=q) | Q(country__icontains=q))
        country = self.request.GET.get('country', '')
        if country:
            qs = qs.filter(country=country)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['country'] = self.request.GET.get('country', '')
        ctx['countries'] = Destination.objects.order_by('country').values_list('country', flat=True).distinct()
        return ctx


class DestinationDetailView(DetailView):
    model = Destination
    template_name = 'airline/destination_detail.html'
    context_object_name = 'destination'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['flights'] = self.object.flights.all()
        ctx['packages'] = self.object.packages.all()
        ctx['similar'] = similar_destinations(self.object)  # AI: төстэй чиглэлүүд
        return ctx


class PackageListView(ListView):
    model = TravelPackage
    template_name = 'airline/packages.html'
    context_object_name = 'packages'


# ---------- Захиалгын CRUD (зөвхөн нэвтэрсэн хэрэглэгч) ----------

class UserBookingMixin(LoginRequiredMixin):
    """Хэрэглэгч зөвхөн өөрийн захиалгыг харах/засах/устгах эрхтэй."""
    model = Booking

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).select_related('flight__destination')


class BookingListView(UserBookingMixin, ListView):
    template_name = 'airline/booking_list.html'
    context_object_name = 'bookings'


class BookingCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Booking
    form_class = BookingForm
    template_name = 'airline/booking_form.html'
    success_url = reverse_lazy('airline:booking_list')
    success_message = 'Захиалга амжилттай үүслээ.'

    def get_initial(self):
        initial = super().get_initial()
        flight_id = self.request.GET.get('flight')
        if flight_id and flight_id.isdigit():
            initial['flight'] = flight_id
        full_name = self.request.user.get_full_name()
        initial['full_name'] = full_name or self.request.user.username
        return initial

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class BookingUpdateView(UserBookingMixin, SuccessMessageMixin, UpdateView):
    form_class = BookingForm
    template_name = 'airline/booking_form.html'
    success_url = reverse_lazy('airline:booking_list')
    success_message = 'Захиалга шинэчлэгдлээ.'


class BookingDeleteView(UserBookingMixin, DeleteView):
    template_name = 'airline/booking_confirm_delete.html'
    success_url = reverse_lazy('airline:booking_list')

    def form_valid(self, form):
        messages.success(self.request, 'Захиалга цуцлагдлаа.')
        return super().form_valid(form)


# ---------- Хиймэл оюун: AI аялал зөвлөх ----------

def _session_key(request):
    if not request.session.session_key:
        request.session.save()
    return request.session.session_key


def ai_chat(request):
    """AI аялал зөвлөхийн хуудас. Өмнөх хүсэлтүүдийг DB-ээс харуулна."""
    history = ChatMessage.objects.filter(session_key=_session_key(request))
    return render(request, 'airline/ai_chat.html', {'history': history})


def _serialize(item):
    d = item['destination']
    return {
        'city': d.city,
        'country': d.country,
        'code': d.airport_code,
        'price': f'₮ {intcomma(d.price)}',
        'url': d.get_absolute_url(),
        'image': d.image.url if d.image else '',
        'match': round(item['score'] * 100),
        'reasons': item['reasons'],
    }


@require_POST
def ai_ask(request):
    """AJAX endpoint: хүсэлтийг хүлээн авч, scikit-learn зөвлөмжийг JSON-оор буцаана."""
    form = ChatForm(request.POST)
    if not form.is_valid():
        return JsonResponse({'ok': False, 'answer': 'Хүсэлтээ бичнэ үү (1000 тэмдэгтээс ихгүй).'}, status=400)

    question = form.cleaned_data['question']
    try:
        answer, results = recommend(question)
        is_error = False
    except AIServiceError as exc:
        answer, results, is_error = str(exc), [], True

    summary = ', '.join(r['destination'].city for r in results)
    ChatMessage.objects.create(
        user=request.user if request.user.is_authenticated else None,
        session_key=_session_key(request),
        question=question,
        answer=f'{answer} {summary}'.strip(),
        is_error=is_error,
    )
    return JsonResponse({'ok': not is_error, 'answer': answer, 'results': [_serialize(r) for r in results]})


@require_POST
def ai_clear(request):
    ChatMessage.objects.filter(session_key=_session_key(request)).delete()
    messages.success(request, 'Хайлтын түүх цэвэрлэгдлээ.')
    return redirect('airline:ai_chat')
