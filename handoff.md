# kethuda — Teknik devir ve iş planı

27 Aralık 2026 · İncelemeye hazır · [İncelenen main sürümü](https://github.com/suleyman2180/kethuda/commit/f077a9e6073cbeabc488a59477116cd25fe3b3f3) · Çalışma dalı `handoff/repo-review-20261227-7750`

## Mevcut durum ve kanıtlar

KETHUDA 1.0.0, Linux yönetimi için komut satırı ve etkileşimli kabuk sunuyor. `pyproject.toml` Python 3.8+ ve psutil 5.8+ tanımlıyor. Paket girişi `kethuda.main:main`. `install.sh` ayrıca kullanıcı kurulumu ve koşullu sistem bağlantısı oluşturuyor. İlk commit içinde Python 3.14 önbellekleri de bulunuyor.

## İlk adım

`git ls-files '*__pycache__*' '*.pyc'` ile üretilmiş dosyaları say. Ardından geçici sanal ortamda `python -m pip install .` çalıştırıp `command -v kethuda` ile seçilen giriş noktasını kaydet.

## Öncelikli işler ve kabul ölçütleri

- [ ] **P1 — Kurulum yollarını eşitle** `install.sh` içindeki psutil kurulumunu paket sürüm koşuluyla karşılaştır. İzole ortam ve kullanıcı kurulumunda aynı sürüm görünmeli. Kaldırma sırasında yalnızca bu kurulumun oluşturduğu bağlantılar kaldırılmalı.

- [ ] **P2 — Yetki sınırlarını test et** `kethuda/core/permissions.py` ve `command_router.py` için izin reddi ve iptal senaryoları ekle. `cleanup`, `services` ve `packages` gerçek sistemi değiştirmeden sahte komut yürütücüsüyle sınanmalı. Reddedilen işlem yan etki üretmemeli.

- [ ] **P3 — Paket temizliği** Önbellekleri Git takibinden çıkarıp yok sayma kurallarını ekle. Desteklenen en düşük Python ile güncel sürümde `tests/test_doctor_and_cli.py` dahil testleri koştur. Test sonrası izlenen dosyalar değişmemeli.

## Doğrulama ve teslim

Önce `bash -n install.sh` ve `bash -n uninstall.sh`, sonra `python3 -m unittest discover -s tests -v` çalıştır. Sistem bağlantısı denemelerini yalnızca atılabilir Linux ortamında yap. Kurulum ve kaldırma öncesi PATH sonuçlarını karşılaştır.

Bu devirde yalnızca belge değişti. Bulgular seçili dosyaların statik incelemesine dayanıyor. Çalışma zamanı testleri yapılmadı. İşleri kapatırken denenen sürümü, ortamı ve beklenen sonuçla gerçekleşen sonucu kaydet.

## 29 Aralık — Kurulum, sınır testleri ve paket temizliği

- P1: kullanıcıya özel işaretli `~/.local/lib/kethuda/venv` ortamı, `pyproject.toml` paket bağımlılıkları ve aynı paket giriş noktası. Sistem Python/sudo/kısayol değişikliği yok; yabancı başlatıcı ve kurulum dizini korunuyor, bozuk sahipli bağlantı kaldırılabiliyor, veri temizliği ayrı onaylı. 4 ilk regresyon baz sürümde başarısız; yeni toplam 7 kurulum testi geçti.
- Gerçek izole HOME/checkout kurulumu (Python 3.12.16): KETHUDA 1.0.0, psutil 7.2.2, paket koşulu psutil>=5.8.0, pip check başarılı; komut PATH'ten çalıştı, kaldırma sonrası bağlantı yok ve sahte yapılandırma korunmuş. Gerçek host kurulum/servis değişikliği yapılmadı.
- P2: izin reddi açık hata; başarısız paket kaldırma önizlemesi gerçek kaldırmayı başlatmaz; APT önbelleği izin reddi yerel temizlikten önce durdurur ve başarısız dosya işlemi başarı olarak kaydedilmez. 7 yönlendirici/izin regresyonu (4'ü bazda başarısız); mutating subprocess'ler mock, yerel dosyalar geçici HOME. /tmp yalnız bilgi amaçlı analiz.
- P3: 36 üretilmiş .pyc dosyası Git takibinden çıkarıldı, kaynaklar ve kullanıcı verisi korunuyor; .gitignore eklendi. Python 3.12.16 ortamında 54/54 test, shell syntax ve diff kontrolü başarılı. CI Python 3.8 ve 3.12 matrisi eklendi; uzak çalıştırma sonucu ayrıca doğrulanacak.
- Kalan: gerçek kullanıcının Ubuntu cihazı ve sudo/systemd/APT mutasyonları test edilmedi; bunlar bu kapsamın dışındadır. Ocak 6 oturumu yalnız kalan doğrulama için.

## 1 Ocak 2027 — Yerel güvenlik regresyonları

- Önceki P1/P2/P3 çalışma dalı 11a5a70 korunarak sürdürüldü. Eski onay/kritik koruma anahtarlarında yazım hatası veya bozuk JSON, artık korumayı sessizce kapatmıyor. Sayısal sınırlar doğrulanıyor. Ayar dosyası atomik yazılıyor; yazma reddedilirse eski dosya ve bellek durumu korunuyor.
- Temizlik kökü/ata dizini sembolik bağlantı ise işlem başlamadan duruyor. Çöp kutusu ve önbellek için bağlantılı test hedefindeki örnek belge korunuyor. Aktif filesystem yarışları ve farklı dosya sistemi/mount koşulları ayrıca sınanmalıdır; bu kontroller gerçek dosyalarda çalıştırılmadı.
- Süreç kapanması doğrulanmadan başarı yazılmıyor. Yetki reddi, SIGTERM sonrası zorla kapatmanın reddi ve SIGKILL zaman aşımı test edildi. Kendi PID'si ve ayrılmış sistem PID'leri korunuyor.
- Kritik servisin yeniden başlatılması engelleniyor; tam/kısa birim isimleri aynı koruma listesiyle eşleşiyor. Joker desen, komut seçeneği ve dosya yolu gibi servis adları ile geçersiz PID/eşik yönlendirmeye giremiyor.
- 70/70 yerel test, Python 3.8 ve 3.12 üzerinde 70'er başarılı test, paket bağımlılık kontrolü ve giriş noktası: [CI 53123448532](https://github.com/suleyman2180/kethuda/actions/runs/53123448532), kaynak 071c6887faaf3ecb5e0ad9e3a337bab00103c89c. Testler geçici HOME ve sahte sistem yürütücüleriyle yapıldı; gerçek sudo/APT/systemd, kullanıcı dosyaları ve kullanıcı cihazı etkilenmedi.
- Kalan gerçek iş: kullanıcı cihazında kurulum ve sistem araçlarının uyumluluğu ayrı yetkiyle doğrulanabilir. Main değişmedi. Tamamlanmış testleri yalnız commit hedefi için tekrarlamayın.
