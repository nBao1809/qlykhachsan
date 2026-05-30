from django.core.management.base import BaseCommand
from apps.accounts.constants import UserRole
from apps.accounts.models import StaffProfile, User
from apps.rooms.models import Amenity, Room, RoomType
from apps.services.models import Service, ServiceCategory


class Command(BaseCommand):
    help = 'Seed demo data'

    def _seed_services(self):
        categories = [
            ('spa', 'Spa'),
            ('restaurant', 'Nhà hàng'),
            ('transport', 'Đưa đón'),
            ('internal', 'Nội bộ'),
        ]
        cat_by_slug = {}
        for slug, name in categories:
            cat, _ = ServiceCategory.objects.update_or_create(
                slug=slug,
                defaults={'name': name, 'is_active': True},
            )
            cat_by_slug[slug] = cat

        services = [
            ('spa', 'Spa 60 phút', 'Massage toàn thân', '800000.00', 'per_person', False),
            ('restaurant', 'Buffet sáng', 'Buffet sáng tại nhà hàng', '350000.00', 'per_person', False),
            ('transport', 'Đưa đón sân bay', 'Xe đón/tiễn sân bay', '500000.00', 'per_trip', False),
            ('internal', 'Tiền cọc', 'Thu tiền đặt cọc phòng', '1000000.00', 'per_booking', True),
            ('internal', 'Minibar', 'Tiêu thụ minibar trong phòng', '0.00', 'per_item', True),
            ('internal', 'Bồi thường hư hỏng', 'Phí hư hỏng tài sản khách sạn', '0.00', 'per_item', True),
        ]
        for cat_slug, name, desc, price, unit, staff_only in services:
            Service.objects.update_or_create(
                category=cat_by_slug[cat_slug],
                name=name,
                defaults={
                    'description': desc,
                    'price': price,
                    'unit': unit,
                    'is_staff_only': staff_only,
                    'is_active': True,
                },
            )
        self.stdout.write(self.style.SUCCESS('Dịch vụ & danh mục (tiếng Việt) đã cập nhật'))

    def handle(self, *args, **options):
        if not User.objects.filter(email='admin@hotel.com').exists():
            User.objects.create_superuser(
                email='admin@hotel.com',
                username='admin@hotel.com',
                password='Admin@123',
                full_name='Super Admin',
                role=UserRole.MANAGER,
            )
            self.stdout.write(self.style.SUCCESS('Admin: admin@hotel.com / Admin@123'))

        if not User.objects.filter(email='manager@hotel.com').exists():
            m = User.objects.create_user(
                email='manager@hotel.com',
                username='manager@hotel.com',
                password='Admin@123',
                full_name='Hotel Manager',
                role=UserRole.MANAGER,
                is_staff=True,
            )
            StaffProfile.objects.create(user=m, employee_code='MGR-001', department='Management')

        if not User.objects.filter(email='reception@hotel.com').exists():
            r = User.objects.create_user(
                email='reception@hotel.com',
                username='reception@hotel.com',
                password='Admin@123',
                full_name='Le Tan',
                role=UserRole.RECEPTIONIST,
                is_staff=True,
            )
            StaffProfile.objects.create(user=r, employee_code='REC-001', department='Front Desk')

        if not User.objects.filter(email='housekeeping@hotel.com').exists():
            hk = User.objects.create_user(
                email='housekeeping@hotel.com',
                username='housekeeping@hotel.com',
                password='Admin@123',
                full_name='Nhan Vien Don Phong',
                role=UserRole.HOUSEKEEPING,
                is_staff=True,
            )
            StaffProfile.objects.create(user=hk, employee_code='HK-001', department='Housekeeping')
            self.stdout.write(self.style.SUCCESS('Housekeeping: housekeeping@hotel.com'))

        if not User.objects.filter(email='customer@hotel.com').exists():
            User.objects.create_user(
                email='customer@hotel.com',
                username='customer@hotel.com',
                password='Admin@123',
                full_name='Khach Hang Demo',
                role=UserRole.CUSTOMER,
            )

        if not RoomType.objects.exists():
            wifi, _ = Amenity.objects.get_or_create(name='WiFi', defaults={'icon': 'wifi'})
            breakfast, _ = Amenity.objects.get_or_create(name='Breakfast', defaults={'icon': 'food'})
            rt = RoomType.objects.create(
                name='Deluxe Double',
                description='Phong doi view thanh pho',
                max_occupancy=2,
                base_price='2500000.00',
            )
            rt.amenities.set([wifi, breakfast])
            Room.objects.create(room_number='101', floor=1, room_type=rt, status='available')
            Room.objects.create(room_number='102', floor=1, room_type=rt, status='available')
            Room.objects.create(room_number='201', floor=2, room_type=rt, status='available')
            self.stdout.write(self.style.SUCCESS('Rooms seeded'))

        self._seed_services()

        self.stdout.write(self.style.SUCCESS('Seed completed. Password: Admin@123'))
