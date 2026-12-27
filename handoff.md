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
