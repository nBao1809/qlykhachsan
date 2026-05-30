"""Kiểm tra chữ ký VNPay với cấu hình .env hiện tại."""

from django.core.management.base import BaseCommand
from django.conf import settings

from apps.payments.services.vnpay_service import VNPayService


class Command(BaseCommand):
    help = 'In sign_data và vnp_SecureHash mẫu (đối chiếu Merchant Admin / SIT VNPay)'

    def handle(self, *args, **options):
        tmn = settings.VNPAY_TMN_CODE
        secret = settings.VNPAY_HASH_SECRET
        return_url = settings.VNPAY_RETURN_URL

        params = {
            'vnp_Version': '2.1.0',
            'vnp_Command': 'pay',
            'vnp_TmnCode': tmn,
            'vnp_Amount': '250000000',
            'vnp_CurrCode': 'VND',
            'vnp_TxnRef': '250530160000a1b2c3d4',
            'vnp_OrderInfo': 'ThanhtoanBK202605300001',
            'vnp_OrderType': 'other',
            'vnp_Locale': 'vn',
            'vnp_ReturnUrl': return_url,
            'vnp_IpAddr': '127.0.0.1',
            'vnp_CreateDate': '20260530160000',
            'vnp_ExpireDate': '20260530161500',
        }

        sign_data = VNPayService.build_sign_data(params)
        secure_hash = VNPayService.create_secure_hash(params, secret)

        self.stdout.write(self.style.SUCCESS('TMN: ' + tmn))
        self.stdout.write('Return URL: ' + return_url)
        self.stdout.write('sign_data:\n' + sign_data)
        self.stdout.write('vnp_SecureHash:\n' + secure_hash)
        self.stdout.write(
            '\nDang ky Return URL tren Merchant Admin phai TRUNG: ' + return_url
        )
