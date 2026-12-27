// Turkish and English texts for both pages.

const TEXT = {
  tr: {
    lang_switch: 'English',
    // Join page
    join_title: 'Derse katıl',
    join_lead: 'Kurulum yok. Kod ve adınla gir, kamerana izin ver.',
    code: 'Sınıf kodu', name: 'Adın',
    name_hint: 'Öğretmenin seni bu adla görür.',
    consent: 'Okudum. Kameramla ölçüm yapılmasını ve sonucu öğretmenimin görmesini kabul ediyorum.',
    join: 'Derse katıl',
    know_title: 'Katılmadan önce bil',
    know_measured: 'Ne ölçülüyor?',
    know_measured_text: 'Başının ve gözlerinin yönü. Bundan ekrana bakıp bakmadığın tahmin edilir. Tahmin yanlış olabilir.',
    know_seen: 'Öğretmenin ne görüyor?',
    know_seen_text: 'Adını, şu anki durumunu ve ders boyunca ekrana baktığın sürenin oranını. Kartın böyle görünür:',
    know_not: 'Ne gönderilmiyor?',
    know_not_text: 'Görüntü ve ses. Kamera görüntüsü yalnızca bu bilgisayarda işlenir ve kaydedilmez.',
    know_kept: 'Ne kadar saklanıyor?',
    know_kept_text: 'Dersten ayrılırsan kaydın hemen silinir. Yoksa ders bittikten sonra en geç bir saat içinde silinir.',
    know_choice: 'Katılmak gönüllüdür. İstediğin an duraklatabilir veya ayrılabilirsin.',
    example_name: 'Elif',
    insecure: 'Bu adres güvenli bağlantı (HTTPS) kullanmadığı için tarayıcı kamerayı açmaz. Öğretmeninden https ile başlayan bir bağlantı iste.',
    // Class page, student
    preparing: 'Kamera hazırlanıyor',
    preparing_hint: 'Tarayıcı sorarsa kameraya izin ver. İlk açılış biraz sürebilir.',
    ready: 'Gözlerine göre ayarla',
    ready_hint: 'Ekran dolacak ve bir nokta köşelere gidecek. Normal oturuşunla, başını çevirmeden noktayı gözlerinle izle. 9 saniye sürer.',
    adjust: 'Başla',
    calibrate_unfollowed: 'Gözlerinin noktayı izlediği görülemedi. Yeniden dene ve nokta her köşeye gittiğinde ona bak.',
    calibrate_failed: 'Yüzün net görünmüyor. Işığı ve kameranın yönünü düzelt, sonra yeniden dene.',
    retry: 'Yeniden dene',
    teacher_sees: 'Öğretmenin şu an bunu görüyor',
    pause: 'Duraklat', resume: 'Devam et', leave: 'Dersten ayrıl', recalibrate: 'Yeniden ayarla',
    keep_open: 'Başka bir sekmeye geçebilirsin, ölçüm sürer. Bu sekmeyi kapatırsan ölçüm durur.',
    connection_lost: 'Sunucuya ulaşılamıyor, yeniden deneniyor.',
    left_title: 'Dersten ayrıldın', left_text: 'Kamera kapandı ve kaydın silindi.',
    left_pending_text: 'Kamera kapandı. Sunucuya ulaşılamadığı için kaydın henüz silinmedi, ders bittikten sonra en geç bir saat içinde silinir.',
    ended_title: 'Ders bitti', ended_text: 'Kamera kapandı. Kaydın en geç bir saat içinde silinir.',
    removed_title: 'Bu derste kaydın yok', removed_text: 'Kamera kapandı. Öğretmenin seni çıkarmış veya ders kapanmış olabilir.',
    join_again: 'Katılma sayfasına dön',
    camera_denied: 'Kamera izni verilmedi. Adres çubuğundaki kamera simgesinden izin ver, sonra yeniden dene.',
    camera_missing: 'Kamera bulunamadı. Bir kamera bağla, sonra yeniden dene.',
    camera_busy: 'Kamera açılamadı. Başka bir uygulama kullanıyor olabilir. Onu kapat, sonra yeniden dene.',
    model_failed: 'Yüz algılama yüklenemedi. Bağlantını kontrol et, sonra yeniden dene.',
    // States
    looking: 'Ekrana bakıyor', away: 'Başka yöne bakıyor', absent: 'Yüz görünmüyor',
    paused: 'Ölçüm duraklatıldı', unknown: 'Ölçülemiyor', offline: 'Bağlantı yok',
    score: 'son 1 dk', no_score: 'henüz ölçüm yok',
    minute_strip: 'Son 20 dakika', minute_value: '{n}. dakika: %{p}', percent: '%{p}',
    for_time: '{t}',
    // Teacher
    app_name: 'Sınıf Takibi',
    login_title: 'Öğretmen girişi',
    login_lead: 'Parola, sunucuyu başlattığın pencerede yazar. Kendin belirlediysen onu kullan.',
    password: 'Parola', login: 'Giriş yap', logout: 'Çıkış yap',
    classes_title: 'Derslerin', new_class: 'Yeni ders', class_title: 'Dersin adı',
    class_placeholder: 'Örneğin 9-B Matematik', start_class: 'Dersi başlat',
    no_classes: 'Henüz ders yok. Bir ders başlatınca öğrencilerin gireceği kod oluşur.',
    class_line: '{n} öğrenci, {t}', class_line_ended: '{n} öğrenci, bitti', open: 'Aç',
    back: 'Dersler', class_code: 'Sınıf kodu', copy_code: 'Kodu kopyala', copy_link: 'Bağlantıyı kopyala', copied: 'Kopyalandı',
    copy_failed: 'Kopyalanamadı. Elle kopyala: {text}',
    end_class: 'Dersi bitir', delete_class: 'Dersi sil',
    end_confirm: 'Ders bitsin mi? Öğrencilerin kamerası kapanır.',
    delete_confirm: 'Bu dersin tüm verisi silinsin mi? Geri alınamaz.',
    ended_banner: 'Ders bitti. Bu özet en geç bir saat içinde silinir.',
    local_only: 'Bu bağlantı yalnızca bu bilgisayarda açılır. Başka bilgisayarlar için README dosyasındaki HTTPS adımını uygula.',
    now_looking: 'ölçülen öğrenci ekrana bakıyor', now_none: 'Şu an ölçülen öğrenci yok',
    timeline: 'Sınıfın ekrana bakma oranı', timeline_empty: 'Grafik, ilk dakikanın ölçümüyle başlar.',
    timeline_label: 'Ekrana bakma oranı, dakika dakika. Son değer %{p}.',
    minute_axis: '{n}. dk',
    students: 'Öğrenciler', sort: 'Sırala', sort_name: 'Ada göre', sort_attention: 'Önce bakmayanlar',
    nobody: 'Öğrenciler bekleniyor',
    nobody_hint: 'Bağlantıyı paylaş veya kodu söyle. Katılanlar burada görünür.',
    remove: 'Çıkar', remove_confirm: '{name} dersten çıkarılsın mı? Kaydı silinir.',
    caveat: 'Bu bir tahmindir. Not alan veya ikinci ekrana bakan öğrenci de "başka yöne bakıyor" görünür. Not vermek için kullanma.',
    server_lost: 'Sunucuya ulaşılamıyor. Gösterilenler eski olabilir.',
    // Errors
    wrong_password: 'Parola yanlış.', class_not_found: 'Bu kodla açık bir ders yok. Kodu kontrol et.',
    name_required: 'Adını yaz.', title_required: 'Dersin adını yaz.', class_full: 'Bu ders dolu.',
    too_many_classes: 'Çok fazla ders var. Önce eskilerden birini sil.',
    consent_required: 'Katılmak için onay kutusunu işaretle.',
    login_required: 'Oturumun kapandı. Yeniden giriş yap.',
    network: 'Sunucuya ulaşılamıyor. Bağlantını kontrol et.', other: 'Bir şey ters gitti. Yeniden dene.',
    s: '{n} sn', m: '{n} dk', h: '{h} sa {m} dk',
  },
  en: {
    lang_switch: 'Türkçe',
    join_title: 'Join the class',
    join_lead: 'Nothing to install. Enter the code and your name, then allow your camera.',
    code: 'Class code', name: 'Your name',
    name_hint: 'Your teacher sees you under this name.',
    consent: 'I have read this. I agree to be measured with my camera and to my teacher seeing the result.',
    join: 'Join the class',
    know_title: 'Know this before you join',
    know_measured: 'What is measured?',
    know_measured_text: 'The direction of your head and eyes. From this we estimate whether you look at the screen. The estimate can be wrong.',
    know_seen: 'What does your teacher see?',
    know_seen_text: 'Your name, your current state, and the share of the lesson you spent looking at the screen. Your card looks like this:',
    know_not: 'What is not sent?',
    know_not_text: 'Video and sound. The camera picture is processed on this computer only and is not saved.',
    know_kept: 'How long is it kept?',
    know_kept_text: 'If you leave the class, your record is deleted at once. Otherwise it is deleted within an hour after the class ends.',
    know_choice: 'Joining is voluntary. You can pause or leave at any time.',
    example_name: 'Elif',
    insecure: 'This address does not use a secure connection (HTTPS), so the browser will not open the camera. Ask your teacher for a link that starts with https.',
    preparing: 'Getting the camera ready',
    preparing_hint: 'Allow the camera if the browser asks. The first start can take a moment.',
    ready: 'Adjust to your eyes',
    ready_hint: 'The page fills the screen and a dot moves to the corners. Sit as you normally do, keep your head still and follow the dot with your eyes. It takes 9 seconds.',
    adjust: 'Start',
    calibrate_unfollowed: 'Your eyes did not seem to follow the dot. Try again and look at it in every corner.',
    calibrate_failed: 'Your face is not clearly visible. Adjust the light and the camera, then try again.',
    retry: 'Try again',
    teacher_sees: 'Your teacher sees this right now',
    pause: 'Pause', resume: 'Resume', leave: 'Leave the class', recalibrate: 'Adjust again',
    keep_open: 'You can switch to another tab, measuring goes on. Closing this tab stops it.',
    connection_lost: 'Cannot reach the server, trying again.',
    left_title: 'You left the class', left_text: 'The camera is off and your record is deleted.',
    left_pending_text: 'The camera is off. The server could not be reached, so your record is not deleted yet. It will be deleted within an hour after the class ends.',
    ended_title: 'The class has ended', ended_text: 'The camera is off. Your record is deleted within an hour.',
    removed_title: 'You are not in this class', removed_text: 'The camera is off. Your teacher may have removed you or closed the class.',
    join_again: 'Back to the join page',
    camera_denied: 'Camera access was not allowed. Allow it from the camera icon in the address bar, then try again.',
    camera_missing: 'No camera found. Connect one, then try again.',
    camera_busy: 'The camera did not open. Another app may be using it. Close that app, then try again.',
    model_failed: 'Face detection did not load. Check your connection, then try again.',
    looking: 'Looking at screen', away: 'Looking elsewhere', absent: 'No face visible',
    paused: 'Measuring paused', unknown: 'Cannot measure', offline: 'No connection',
    score: 'last min', no_score: 'no measurement yet',
    minute_strip: 'Last 20 minutes', minute_value: 'Minute {n}: {p}%', percent: '{p}%',
    for_time: '{t}',
    app_name: 'Class Monitor',
    login_title: 'Teacher sign-in',
    login_lead: 'The password is shown in the window where you started the server. If you set your own, use that.',
    password: 'Password', login: 'Sign in', logout: 'Sign out',
    classes_title: 'Your classes', new_class: 'New class', class_title: 'Class name',
    class_placeholder: 'For example 9-B Maths', start_class: 'Start the class',
    no_classes: 'No classes yet. Starting one creates the code your students enter.',
    class_line: '{n} students, {t}', class_line_ended: '{n} students, ended', open: 'Open',
    back: 'Classes', class_code: 'Class code', copy_code: 'Copy code', copy_link: 'Copy link', copied: 'Copied',
    copy_failed: 'Could not copy. Copy it by hand: {text}',
    end_class: 'End the class', delete_class: 'Delete the class',
    end_confirm: 'End the class? This turns off the students\' cameras.',
    delete_confirm: 'Delete all data of this class? This cannot be undone.',
    ended_banner: 'The class has ended. This summary is deleted within an hour.',
    local_only: 'This link only opens on this computer. For other computers, follow the HTTPS step in the README.',
    now_looking: 'measured students look at the screen', now_none: 'No student is being measured right now',
    timeline: 'Share of the class looking at the screen', timeline_empty: 'The chart starts with the first minute of measurements.',
    timeline_label: 'Share looking at the screen, minute by minute. Latest value {p}%.',
    minute_axis: 'min {n}',
    students: 'Students', sort: 'Sort', sort_name: 'By name', sort_attention: 'Not looking first',
    nobody: 'Waiting for students',
    nobody_hint: 'Share the link or read out the code. Everyone who joins appears here.',
    remove: 'Remove', remove_confirm: 'Remove {name} from the class? Their record is deleted.',
    caveat: 'This is an estimate. Someone taking notes or using a second screen also shows as "looking elsewhere". Do not use it for grading.',
    server_lost: 'Cannot reach the server. What you see may be out of date.',
    wrong_password: 'Wrong password.', class_not_found: 'No open class has this code. Check the code.',
    name_required: 'Enter your name.', title_required: 'Enter a class name.', class_full: 'This class is full.',
    too_many_classes: 'There are too many classes. Delete an old one first.',
    consent_required: 'Tick the box to join.',
    login_required: 'Your session ended. Sign in again.',
    network: 'Cannot reach the server. Check your connection.', other: 'Something went wrong. Try again.',
    s: '{n} s', m: '{n} min', h: '{h} h {m} min',
  },
};

let stored = null;
try { stored = localStorage.getItem('lang'); } catch { /* storage may be blocked */ }
let lang = stored in TEXT ? stored : navigator.language.startsWith('tr') ? 'tr' : 'en';
const listeners = [];

export function t(key, values = {}) {
  return (TEXT[lang][key] ?? key).replace(/\{(\w+)\}/g, (_, name) => values[name]);
}

export const locale = () => lang;
export const errorText = (key) => (key in TEXT[lang] ? t(key) : t('other'));

export function duration(seconds) {
  if (seconds < 60) return t('s', { n: Math.round(seconds) });
  const minutes = Math.floor(seconds / 60);
  return minutes < 60 ? t('m', { n: minutes }) : t('h', { h: Math.floor(minutes / 60), m: minutes % 60 });
}

function apply() {
  document.documentElement.lang = lang;
  for (const el of document.querySelectorAll('[data-t]')) el.textContent = t(el.dataset.t);
  for (const el of document.querySelectorAll('[data-t-placeholder]')) el.placeholder = t(el.dataset.tPlaceholder);
  if (document.body.dataset.title) document.title = t(document.body.dataset.title);
  for (const listener of listeners) listener();
}

/** Translate the page and wire its language button. `listener` redraws live parts. */
export function startI18n(listener = () => {}) {
  listeners.push(listener);
  for (const button of document.querySelectorAll('[data-lang-switch]')) {
    button.addEventListener('click', () => {
      lang = lang === 'tr' ? 'en' : 'tr';
      try { localStorage.setItem('lang', lang); } catch { /* fine, just not remembered */ }
      apply();
    });
  }
  apply();
}
