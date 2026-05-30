"""
VNPay payment URL & signature (HMAC-SHA512).

Chuẩn VNPay/PHP:
- sort key alphabet
- sign_data = key1=urlencode(val1)&key2=urlencode(val2)...  (key KHÔNG encode)
- hash = hmac_sha512(sign_data, secret)  -> hex lowercase
- URL query = sign_data + '&vnp_SecureHash=' + hash
"""
import hashlib
import hmac
import logging
import secrets
import unicodedata
from decimal import Decimal
from datetime import timedelta
from urllib.parse import parse_qsl, quote
from zoneinfo import ZoneInfo

from django.conf import settings
from django.utils import timezone

from apps.core.exceptions import BusinessException

logger = logging.getLogger(__name__)
VN_TZ = ZoneInfo('Asia/Ho_Chi_Minh')


class VNPayService:
    VERSION = '2.1.0'
    COMMAND_PAY = 'pay'
    CURR_CODE = 'VND'
    ORDER_TYPE_HOTEL = 'other'

    @staticmethod
    def _config(name):
        return str(getattr(settings, name, '') or '').strip()

    @staticmethod
    def vnpay_urlencode(value):
        """Giống PHP urlencode(): space -> '+', ký tự đặc biệt -> %XX."""
        return quote(str(value), safe='').replace('%20', '+')

    @staticmethod
    def _now_local():
        return timezone.now().astimezone(VN_TZ)

    @staticmethod
    def generate_txn_ref():
        return timezone.now().strftime('%y%m%d%H%M%S') + secrets.token_hex(4)

    @staticmethod
    def txn_ref_from_payment_id(payment_id):
        return str(payment_id).replace('-', '')

    @staticmethod
    def payment_id_from_txn_ref(txn_ref):
        txn_ref = str(txn_ref or '').strip()
        if len(txn_ref) == 32:
            return (
                f'{txn_ref[:8]}-{txn_ref[8:12]}-{txn_ref[12:16]}'
                f'-{txn_ref[16:20]}-{txn_ref[20:]}'
            )
        return txn_ref

    @staticmethod
    def sanitize_order_info(text):
        """VNPay: tiếng Việt không dấu, không ký tự đặc biệt."""
        text = unicodedata.normalize('NFD', text)
        text = ''.join(c for c in text if unicodedata.category(c) != 'Mn')
        cleaned = ''.join(c for c in text if c.isalnum())
        return cleaned[:100] or 'Thanhtoandatphong'

    @staticmethod
    def _params_for_sign(params):
        """Chỉ tham số vnp_* có giá trị, sắp xếp A-Z (không gồm SecureHash)."""
        items = []
        for key, val in params.items():
            k = str(key)
            if not k.startswith('vnp_'):
                continue
            if k in ('vnp_SecureHash', 'vnp_SecureHashType'):
                continue
            if val is None:
                continue
            sval = str(val).strip()
            if sval == '':
                continue
            items.append((k, sval))
        return sorted(items, key=lambda x: x[0])

    @staticmethod
    def build_sign_data(params):
        parts = []
        for key, val in VNPayService._params_for_sign(params):
            parts.append(f'{key}={VNPayService.vnpay_urlencode(val)}')
        return '&'.join(parts)

    @staticmethod
    def hmac_sha512(sign_data, secret):
        return hmac.new(
            secret.encode('utf-8'),
            sign_data.encode('utf-8'),
            hashlib.sha512,
        ).hexdigest()

    @staticmethod
    def create_secure_hash(params, secret):
        return VNPayService.hmac_sha512(VNPayService.build_sign_data(params), secret)

    @staticmethod
    def _normalize_query_value(value):
        if isinstance(value, (list, tuple)):
            return str(value[0]) if value else ''
        return str(value)

    @staticmethod
    def verify_return_params(query_params):
        params = {
            k: VNPayService._normalize_query_value(v)
            for k, v in query_params.items()
            if str(k).startswith('vnp_')
        }
        received_hash = params.pop('vnp_SecureHash', None)
        params.pop('vnp_SecureHashType', None)
        secret = VNPayService._config('VNPAY_HASH_SECRET')
        if not received_hash or not secret:
            return False, params
        calculated = VNPayService.create_secure_hash(params, secret)
        return hmac.compare_digest(calculated.upper(), str(received_hash).upper()), params

    @staticmethod
    def verify_return_from_request(request):
        return VNPayService.verify_return_params(request.GET)

    @staticmethod
    def get_client_ip(request):
        forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        if forwarded:
            ip = forwarded.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', '127.0.0.1')
        if ':' in ip:
            return '127.0.0.1'
        return ip

    _PLACEHOLDER_VALUES = frozenset({
        '',
        'your_tmn_code',
        'your_hash_secret',
        'changeme',
        'change-me',
    })

    @staticmethod
    def _is_configured(value):
        normalized = (value or '').strip().lower()
        return normalized and normalized not in VNPayService._PLACEHOLDER_VALUES

    @staticmethod
    def _validate_config():
        tmn = VNPayService._config('VNPAY_TMN_CODE')
        secret = VNPayService._config('VNPAY_HASH_SECRET')
        return_url = VNPayService._config('VNPAY_RETURN_URL')
        if not VNPayService._is_configured(tmn) or not VNPayService._is_configured(secret):
            raise BusinessException(
                'Chưa cấu hình VNPay. Điền VNPAY_TMN_CODE và VNPAY_HASH_SECRET trong .env.',
                code='VNPAY_CONFIG',
                status_code=503,
            )
        if not return_url or not return_url.startswith('http'):
            raise BusinessException(
                'VNPAY_RETURN_URL không hợp lệ',
                code='VNPAY_CONFIG',
                status_code=503,
            )

    @staticmethod
    def build_payment_url(payment, booking, request=None, bank_code=None, locale='vn'):
        VNPayService._validate_config()
        tmn_code = VNPayService._config('VNPAY_TMN_CODE')
        secret = VNPayService._config('VNPAY_HASH_SECRET')
        pay_url = VNPayService._config('VNPAY_PAY_URL').rstrip('?')
        return_url = VNPayService._config('VNPAY_RETURN_URL')
        ip_addr = VNPayService.get_client_ip(request) if request else '127.0.0.1'

        txn_ref = payment.transaction_ref or VNPayService.generate_txn_ref()
        amount_int = int(Decimal(payment.amount) * 100)
        if amount_int <= 0:
            raise BusinessException('Số tiền thanh toán phải lớn hơn 0', code='INVALID_AMOUNT')

        now = VNPayService._now_local()
        order_info = VNPayService.sanitize_order_info(
            f'Thanhtoan {booking.booking_code}',
        )

        params = {
            'vnp_Version': VNPayService.VERSION,
            'vnp_Command': VNPayService.COMMAND_PAY,
            'vnp_TmnCode': tmn_code,
            'vnp_Amount': str(amount_int),
            'vnp_CurrCode': VNPayService.CURR_CODE,
            'vnp_TxnRef': txn_ref,
            'vnp_OrderInfo': order_info,
            'vnp_OrderType': VNPayService.ORDER_TYPE_HOTEL,
            'vnp_Locale': locale if locale in ('vn', 'en') else 'vn',
            'vnp_ReturnUrl': return_url,
            'vnp_IpAddr': ip_addr,
            'vnp_CreateDate': now.strftime('%Y%m%d%H%M%S'),
            'vnp_ExpireDate': (now + timedelta(minutes=15)).strftime('%Y%m%d%H%M%S'),
        }
        if bank_code:
            params['vnp_BankCode'] = str(bank_code).strip()

        sign_data = VNPayService.build_sign_data(params)
        secure_hash = VNPayService.hmac_sha512(sign_data, secret)
        payment_url = f'{pay_url}?{sign_data}&vnp_SecureHash={secure_hash}'

        if settings.DEBUG:
            logger.info('VNPay sign_data: %s', sign_data)
            logger.info('VNPay hash (first 16): %s...', secure_hash[:16])

        return payment_url

    @staticmethod
    def is_payment_success(vnp_params):
        return (
            str(vnp_params.get('vnp_ResponseCode', '')) == '00'
            and str(vnp_params.get('vnp_TransactionStatus', '')) == '00'
        )

    @staticmethod
    def vnp_amount_to_decimal(vnp_amount):
        return Decimal(str(vnp_amount)) / Decimal('100')
