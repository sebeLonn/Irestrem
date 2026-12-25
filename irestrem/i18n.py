"""Interface texts in Turkish and English."""

TEXTS = {
    # key: (Turkish, English)
    'today': ('Bugün', 'Today'),
    'history': ('Geçmiş', 'History'),
    'settings': ('Ayarlar', 'Settings'),
    'next_break': ('sonraki molaya', 'until next break'),
    'paused': ('duraklatıldı', 'paused'),
    'away': ('masada değilsin', 'you are away'),
    'break_now': ('Şimdi mola ver', 'Take a break now'),
    'pause': ('Duraklat', 'Pause'),
    'resume': ('Devam et', 'Resume'),
    'open': ("Irestrem'i aç", 'Open Irestrem'),
    'quit': ("Irestrem'den çık", 'Quit Irestrem'),

    'distance': ('Ekrana uzaklık', 'Screen distance'),
    'blink': ('Göz kırpma', 'Blinking'),
    'posture': ('Duruş', 'Posture'),
    'too_close': ('Çok yakın, biraz geriye çekil', 'Too close, move back a little'),
    'close': ('Biraz yakın', 'Slightly close'),
    'good': ('İyi mesafe', 'Good distance'),
    'far': ('Rahat mesafe', 'Comfortable distance'),
    'no_face': ('Yüz görünmüyor', 'No face in view'),
    'approximate': ('Yaklaşık değer. Doğru ölçüm için kalibre et.',
                    'Approximate. Calibrate for an accurate reading.'),
    'per_min': ('{n} / dk', '{n} / min'),
    'blink_measuring': ('Ölçülüyor', 'Measuring'),
    'blink_low': ('Az kırpıyorsun, gözlerin kuruyabilir',
                  'You blink rarely, your eyes may dry out'),
    'blink_ok': ('Son bir dakikanın hızı', 'Rate over the last minute'),
    'posture_good': ('Dik', 'Upright'),
    'posture_tilted': ('Başın yana eğik', 'Head tilted'),
    'posture_slouched': ('Öne çökmüşsün', 'Slouching'),
    'posture_unknown': ('Kalibrasyon gerekli', 'Needs calibration'),
    'posture_hint': ('Dik otururken kalibre edersen duruşun da izlenir.',
                     'Calibrate while sitting upright to track posture.'),
    'posture_ok': ('Kalibre ettiğin duruşa göre', 'Compared with your calibrated pose'),

    'cam_off': ('Kamera kapalı. Molalar yalnızca süreye göre verilir.',
                'Camera is off. Breaks follow the clock only.'),
    'cam_starting': ('Kamera açılıyor…', 'Starting the camera…'),
    'cam_denied': ('Kamera izni yok. Sistem Ayarları > Gizlilik ve Güvenlik > Kamera bölümünden izin ver.',
                   'No camera access. Allow it in System Settings > Privacy & Security > Camera.'),
    'cam_error': ('Kameraya ulaşılamıyor. Yeniden deneniyor.',
                  'Cannot reach the camera. Trying again.'),

    'screen_time': ('Ekran süresi', 'Screen time'),
    'breaks': ('Molalar', 'Breaks'),
    'close_time': ('Yakın oturma', 'Sitting close'),
    'avg_distance': ('Ortalama uzaklık', 'Average distance'),
    'avg_blink': ('Ortalama göz kırpma', 'Average blinking'),
    'day': ('Gün', 'Day'),
    'hours_short': ('{h} sa {m} dk', '{h} h {m} min'),
    'minutes_short': ('{m} dk', '{m} min'),
    'this_week': ('Son 7 gün', 'Last 7 days'),
    'earlier': ('Önceki hafta', 'Earlier week'),
    'later': ('Sonraki hafta', 'Later week'),
    'no_history': ('Bu günlere ait kayıt yok. Irestrem çalıştıkça burası dolar.',
                   'Nothing recorded for these days. This fills up as Irestrem runs.'),
    'chart_minutes': ('dakika', 'minutes'),
    'chart_count': ('mola', 'breaks'),
    'chart_cm': ('cm', 'cm'),
    'chart_blinks': ('kırpma / dk', 'blinks / min'),

    'calibration': ('Kalibrasyon', 'Calibration'),
    'calibrate': ('Kalibre et', 'Calibrate'),
    'calibrated': ('Kalibre edildi', 'Calibrated'),
    'not_calibrated': ('Henüz kalibre edilmedi', 'Not calibrated yet'),
    'cal_steps': ('Dik otur, yüzünü ekrana dön ve gözlerinle ekran arasını 60 cm yap. '
                  'Bu, yaklaşık bir kol boyudur.',
                  'Sit upright, face the screen and keep your eyes 60 cm from it. '
                  'That is about an arm\'s length.'),
    'cal_save': ('Bu duruşu kaydet', 'Save this pose'),
    'cal_failed': ('Yüzün görünmüyor. Işığı ve kameranın açısını kontrol et.',
                   'Your face is not visible. Check the light and the camera angle.'),
    'preview_wait': ('Kamera görüntüsü bekleniyor', 'Waiting for the camera'),
    'cancel': ('Vazgeç', 'Cancel'),
    'interval': ('Mola aralığı', 'Break interval'),
    'interval_help': ('İyi mesafede geçerlidir. Yakın oturursan mola daha erken gelir.',
                      'Applies at a good distance. Sitting close brings the break sooner.'),
    'break_length': ('Mola süresi', 'Break length'),
    'min_unit': (' dk', ' min'),
    'sec_unit': (' sn', ' s'),
    'use_camera': ('Kamera ile ölç', 'Measure with the camera'),
    'camera_help': ('Görüntü yalnızca bu bilgisayarda işlenir ve kaydedilmez.',
                    'Video is processed on this computer only and never saved.'),
    'camera': ('Kamera', 'Camera'),
    'camera_n': ('Kamera {n}', 'Camera {n}'),
    'sound': ('Mola sesi', 'Break sound'),
    'hints': ('Küçük uyarılar', 'Gentle hints'),
    'hints_help': ('Uzun süre yakın oturursan, az göz kırparsan veya duruşun bozulursa haber verir.',
                   'Lets you know when you sit close, blink rarely or slouch for a while.'),
    'language': ('Dil', 'Language'),
    'clear_history': ('Geçmişi sil', 'Delete history'),
    'clear_confirm': ('Tüm ölçüm ve mola kayıtları silinsin mi? Bu işlem geri alınamaz.',
                      'Delete all measurements and breaks? This cannot be undone.'),
    'delete': ('Sil', 'Delete'),
    'data': ('Kayıtlar', 'Records'),

    'rest_title': ('Uzağa bak', 'Look far away'),
    'rest_body': ('En az 6 metre uzaktaki bir noktaya bak ve gözlerini yavaşça kırp.',
                  'Focus on something at least 6 metres away and blink slowly.'),
    'skip': ('Atla', 'Skip'),
    'snooze': ('5 dakika ertele', 'Snooze 5 minutes'),

    'hint_close': ('Ekrana çok yakınsın. Biraz geriye yaslan.',
                   'You are very close to the screen. Lean back a little.'),
    'hint_blink': ('Az göz kırpıyorsun. Birkaç kez yavaşça kırp.',
                   'You are blinking rarely. Blink slowly a few times.'),
    'hint_posture': ('Duruşun bozuldu. Omuzlarını geri al, başını dikleştir.',
                     'Your posture has slipped. Shoulders back, head up.'),
}

MONTHS = {
    'tr': 'Oca Şub Mar Nis May Haz Tem Ağu Eyl Eki Kas Ara'.split(),
    'en': 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(),
}
WEEKDAYS = {
    'tr': 'Pzt Sal Çar Per Cum Cmt Paz'.split(),
    'en': 'Mon Tue Wed Thu Fri Sat Sun'.split(),
}

_language = 'tr'


def set_language(language: str) -> None:
    global _language
    _language = language


def tr(key: str, **values) -> str:
    text = TEXTS[key][0 if _language == 'tr' else 1]
    return text.format(**values) if values else text


def format_day(day) -> str:
    return f'{day.day} {MONTHS[_language][day.month - 1]}'


def format_weekday(day) -> str:
    return WEEKDAYS[_language][day.weekday()]


def format_duration(seconds: float) -> str:
    minutes = int(seconds // 60)
    if minutes >= 60:
        return tr('hours_short', h=minutes // 60, m=minutes % 60)
    return tr('minutes_short', m=minutes)
