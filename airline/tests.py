from datetime import date, time, timedelta
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Booking, ChatMessage, ContactMessage, Destination, Flight, TravelPackage


class BaseData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.seoul = Destination.objects.create(
            city='Сөүл', country='Өмнөд Солонгос', airport_code='ICN', price=890000, is_featured=True
        )
        cls.tokyo = Destination.objects.create(city='Токио', country='Япон', airport_code='NRT', price=1250000)
        cls.f1 = Flight.objects.create(
            code='SS101', destination=cls.seoul, departure_time=time(7, 40),
            arrival_time=time(11, 55), days='Да', price=890000,
        )
        cls.f2 = Flight.objects.create(
            code='SS203', destination=cls.tokyo, departure_time=time(8, 15),
            arrival_time=time(13, 40), days='Мя', price=1250000,
        )
        cls.pkg = TravelPackage.objects.create(
            name='Сөүл аялал', slug='seoul-tour', price=1690000, nights=4, features='Нислэг\nБуудал'
        )
        cls.pkg.destinations.add(cls.seoul)
        cls.user = User.objects.create_user('bat', password='Test-pass-123')
        cls.other = User.objects.create_user('dorj', password='Test-pass-123')


class ModelTests(BaseData):
    def test_slug_auto_generated(self):
        self.assertEqual(self.seoul.slug, 'icn')

    def test_str_methods(self):
        self.assertEqual(str(self.seoul), 'Сөүл (ICN)')
        self.assertIn('SS101', str(self.f1))

    def test_package_feature_list(self):
        self.assertEqual(self.pkg.feature_list(), ['Нислэг', 'Буудал'])

    def test_booking_total_price(self):
        b = Booking(flight=self.f1, passengers=2, seat_class='business')
        self.assertEqual(b.total_price, 890000 * 2 * 2)


class PublicPageTests(BaseData):
    def test_pages_return_200(self):
        for name in ['index', 'flights', 'destinations', 'packages', 'about', 'contact', 'ai_chat']:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(f'airline:{name}')).status_code, 200)

    def test_destination_detail(self):
        res = self.client.get(reverse('airline:destination_detail', kwargs={'slug': 'icn'}))
        self.assertContains(res, 'SS101')

    def test_detail_404(self):
        res = self.client.get(reverse('airline:destination_detail', kwargs={'slug': 'xxx'}))
        self.assertEqual(res.status_code, 404)
        res = self.client.get(reverse('airline:package_detail', kwargs={'slug': 'xxx'}))
        self.assertEqual(res.status_code, 404)

    def test_flight_search(self):
        res = self.client.get(reverse('airline:flights'), {'to': 'Токио'})
        self.assertContains(res, 'SS203')
        self.assertNotContains(res, 'SS101')

    def test_flight_price_filter(self):
        res = self.client.get(reverse('airline:flights'), {'max_price': '1000000'})
        self.assertContains(res, 'SS101')
        self.assertNotContains(res, 'SS203')

    def test_destination_search(self):
        res = self.client.get(reverse('airline:destinations'), {'q': 'Япон'})
        self.assertContains(res, 'Токио')
        self.assertNotContains(res, 'Сөүл</h3>')

    def test_contact_form_saves(self):
        res = self.client.post(reverse('airline:contact'), {
            'name': 'Бат', 'email': 'bat@example.com', 'message': 'Сөүл рүү нислэгийн талаар асуух гэсэн юм.'
        })
        self.assertRedirects(res, reverse('airline:contact'))
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_contact_form_validation(self):
        res = self.client.post(reverse('airline:contact'), {'name': 'Бат', 'email': 'буруу', 'message': 'богино'})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)


class BookingCrudTests(BaseData):
    def booking_data(self, **extra):
        data = {
            'flight': self.f1.pk, 'full_name': 'Бат Болд', 'phone': '99112233',
            'travel_date': (date.today() + timedelta(days=10)).isoformat(),
            'passengers': 1, 'seat_class': 'economy', 'note': '',
        }
        data.update(extra)
        return data

    def test_login_required(self):
        res = self.client.get(reverse('airline:booking_create'))
        self.assertRedirects(res, f"{reverse('login')}?next={reverse('airline:booking_create')}")

    def test_create_update_delete(self):
        self.client.login(username='bat', password='Test-pass-123')
        self.client.post(reverse('airline:booking_create'), self.booking_data())
        booking = Booking.objects.get()
        self.assertEqual(booking.user, self.user)

        self.client.post(reverse('airline:booking_update', args=[booking.pk]), self.booking_data(passengers=3))
        booking.refresh_from_db()
        self.assertEqual(booking.passengers, 3)

        self.client.post(reverse('airline:booking_delete', args=[booking.pk]))
        self.assertFalse(Booking.objects.exists())

    def test_past_date_rejected(self):
        self.client.login(username='bat', password='Test-pass-123')
        past = (date.today() - timedelta(days=1)).isoformat()
        res = self.client.post(reverse('airline:booking_create'), self.booking_data(travel_date=past))
        self.assertEqual(res.status_code, 200)
        self.assertFalse(Booking.objects.exists())

    def test_cannot_edit_others_booking(self):
        booking = Booking.objects.create(
            user=self.other, flight=self.f1, full_name='Дорж', phone='99001122', travel_date=date.today()
        )
        self.client.login(username='bat', password='Test-pass-123')
        res = self.client.get(reverse('airline:booking_update', args=[booking.pk]))
        self.assertEqual(res.status_code, 404)


class AITests(BaseData):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.seoul.tags = 'хот, шоппинг, соёл'
        cls.seoul.save()
        cls.phuket = Destination.objects.create(
            city='Пхукет', country='Тайланд', airport_code='HKT', price=1190000,
            tags='далай, эрэг, дулаан, амралт', description='Цэлмэг далай, цагаан элсэн эрэг.'
        )

    def test_recommend_matches_tags(self):
        from .ai import recommend
        _, results = recommend('далайн эрэгт дулаан газар')
        self.assertEqual(results[0]['destination'], self.phuket)
        self.assertIn('далай', results[0]['reasons'])

    def test_parse_budget(self):
        from .ai import parse_budget
        self.assertEqual(parse_budget('1 сая төгрөг'), 1_000_000)
        self.assertEqual(parse_budget('800 мянга'), 800_000)
        self.assertEqual(parse_budget('1,500,000'), 1_500_000)
        self.assertIsNone(parse_budget('3 хоног амрах'))

    def test_budget_filter(self):
        from .ai import recommend
        _, results = recommend('900 мянгаас доош хот шоппинг')
        self.assertTrue(results)
        self.assertTrue(all(r['destination'].price <= 900_000 for r in results))

    def test_no_match(self):
        from .ai import recommend
        _, results = recommend('qwxzqwxz')
        self.assertEqual(results, [])

    def test_short_query_error(self):
        from .ai import AIServiceError, recommend
        with self.assertRaises(AIServiceError):
            recommend('а')

    def test_similar_destinations(self):
        from .ai import similar_destinations
        similar = similar_destinations(self.seoul)
        self.assertNotIn(self.seoul, similar)
        self.assertEqual(len(similar), 2)

    def test_ai_ask_endpoint_saves_history(self):
        res = self.client.post(reverse('airline:ai_ask'), {'question': 'далайн эрэгт амрах'})
        data = res.json()
        self.assertTrue(data['ok'])
        self.assertEqual(data['results'][0]['city'], 'Пхукет')
        self.assertIn('Пхукет', ChatMessage.objects.get().answer)

    def test_empty_question_rejected(self):
        res = self.client.post(reverse('airline:ai_ask'), {'question': ''})
        self.assertEqual(res.status_code, 400)

    def test_detail_page_shows_similar(self):
        res = self.client.get(reverse('airline:destination_detail', kwargs={'slug': 'icn'}))
        self.assertContains(res, 'Танд бас таалагдаж магадгүй')
