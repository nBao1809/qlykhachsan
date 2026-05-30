"""Cập nhật tên dịch vụ/danh mục demo sang tiếng Việt có dấu (DB đã seed trước đó)."""

from django.core.management.base import BaseCommand

from apps.services.models import Service, ServiceCategory

CATEGORY_FIX = {
    'spa': 'Spa',
    'restaurant': 'Nhà hàng',
    'transport': 'Đưa đón',
    'nha-hang': 'Nhà hàng',
    'dua-don': 'Đưa đón',
}

SERVICE_FIX = {
    'Spa 60 phut': ('Spa 60 phút', 'Massage toàn thân'),
    'Buffet sang': ('Buffet sáng', 'Buffet sáng tại nhà hàng'),
    'Dua don san bay': ('Đưa đón sân bay', 'Xe đón/tiễn sân bay'),
}


class Command(BaseCommand):
    help = 'Sửa tên dịch vụ/danh mục không dấu sang tiếng Việt'

    def handle(self, *args, **options):
        for slug, name in CATEGORY_FIX.items():
            ServiceCategory.objects.filter(slug=slug).update(name=name)

        for old_name, (new_name, desc) in SERVICE_FIX.items():
            Service.objects.filter(name=old_name).update(name=new_name, description=desc)

        internal, _ = ServiceCategory.objects.get_or_create(
            slug='internal',
            defaults={'name': 'Nội bộ', 'is_active': True},
        )
        for name, desc, price, unit in (
            ('Tiền cọc', 'Thu tiền đặt cọc phòng', '1000000.00', 'per_booking'),
            ('Minibar', 'Tiêu thụ minibar trong phòng', '0.00', 'per_item'),
            ('Bồi thường hư hỏng', 'Phí hư hỏng tài sản khách sạn', '0.00', 'per_item'),
        ):
            Service.objects.update_or_create(
                category=internal,
                name=name,
                defaults={
                    'description': desc,
                    'price': price,
                    'unit': unit,
                    'is_staff_only': True,
                    'is_active': True,
                },
            )

        self.stdout.write(self.style.SUCCESS('Updated service/category Vietnamese labels.'))
