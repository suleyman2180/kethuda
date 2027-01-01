"""
KETHUDA Yapılandırma Yöneticisi
Kullanıcı tercihlerini kalıcı olarak saklar ve yönetir.
"""

import os
import json
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional

VARSAYILAN_AYARLAR: Dict[str, Any] = {
    "renkler": True,
    "cikti_bicimi": "standart",
    "gunluk_seviyesi": "INFO",
    "onay_istensin": True,
    "buyuk_dosya_esigi_mb": 50,
    "buyuk_klasor_esigi_mb": 100,
    "disk_uyari_yuzdesi": 85,
    "kritik_islem_korumasi": True,
    "kritik_servis_korumasi": True,
    "gelistirici_notu": "KETHUDA Ubuntu Sistem Yöneticisi",
}


def _dogrula_ayar(anahtar: str, deger: Any) -> Any:
    """Convert only recognized, valid values; invalid values fail closed."""
    if anahtar not in VARSAYILAN_AYARLAR:
        raise ValueError("Bilinmeyen ayar")
    default=VARSAYILAN_AYARLAR[anahtar]
    if isinstance(default,bool):
        if isinstance(deger,bool):
            return deger
        if isinstance(deger,(str,int)):
            text=str(deger).strip().lower()
            if text in ("1","true","evet","e","acik","açık","aktif","on"):
                return True
            if text in ("0","false","hayir","hayır","h","kapali","kapalı","pasif","off"):
                return False
        raise ValueError("Geçersiz boolean")
    if isinstance(default,int):
        if isinstance(deger,bool) or not isinstance(deger,(int,str)):
            raise ValueError("Tam sayı gerekli")
        deger=int(deger)
        if anahtar=="disk_uyari_yuzdesi":
            if not 1 <= deger <= 100:
                raise ValueError("Yüzde 1-100 arası olmalı")
        elif deger <= 0:
            raise ValueError("Pozitif eşik gerekli")
        return deger
    if not isinstance(deger,str):
        raise ValueError("Metin gerekli")
    if anahtar=="gunluk_seviyesi":
        deger=deger.upper()
        if deger not in ("DEBUG","INFO","WARNING","ERROR","CRITICAL"):
            raise ValueError("Geçersiz günlük seviyesi")
    elif anahtar=="cikti_bicimi":
        deger=deger.lower()
        if deger not in ("standart","tablo","sade"):
            raise ValueError("Geçersiz biçim")
    return deger


class ConfigManager:
    """KETHUDA merkezi yapılandırma yöneticisi."""

    def __init__(self, custom_path: Optional[str] = None):
        if custom_path:
            self.config_file = Path(custom_path)
            self.config_dir = self.config_file.parent
        else:
            home = Path.home()
            self.config_dir = home / ".config" / "kethuda"
            self.config_file = self.config_dir / "config.json"

        self.data_dir = Path.home() / ".local" / "share" / "kethuda"
        self.state_dir = Path.home() / ".local" / "state" / "kethuda"

        self._ayarlar: Dict[str, Any] = dict(VARSAYILAN_AYARLAR)
        self._dizinleri_olustur()
        self.yukle()

    def _dizinleri_olustur(self) -> None:
        """Gereken kullanıcı dizinlerini güvenli izinlerle oluşturur."""
        for d in (self.config_dir, self.data_dir, self.state_dir):
            try:
                d.mkdir(parents=True, exist_ok=True, mode=0o700)
            except OSError:
                pass

    def yukle(self) -> None:
        """Yapılandırma dosyasını yükler, yoksa varsayılanları kaydeder."""
        if not self.config_file.exists():
            self.kaydet()
            return

        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                veriler = json.load(f)
                if isinstance(veriler, dict):
                    # Eksik anahtarları varsayılanlarla tamamla
                    for k, v in VARSAYILAN_AYARLAR.items():
                        try:
                            self._ayarlar[k] = _dogrula_ayar(k,veriler.get(k,v))
                        except (ValueError,TypeError):
                            self._ayarlar[k] = v
        except Exception:
            # Okuma hatasında varsayılanlara dön
            self._ayarlar = dict(VARSAYILAN_AYARLAR)

    def kaydet(self) -> bool:
        """Mevcut ayarları JSON dosyasına yazar."""
        gecici = None
        try:
            self._dizinleri_olustur()
            with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=self.config_dir,
                                             prefix=".config-",delete=False) as f:
                gecici = Path(f.name)
                json.dump(self._ayarlar,f,ensure_ascii=False,indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(gecici,self.config_file)
            return True
        except (OSError,ValueError,TypeError):
            return False
        finally:
            if gecici is not None and gecici.exists():
                try:
                    gecici.unlink()
                except OSError:
                    pass

    def getir(self, anahtar: str, varsayilan: Any = None) -> Any:
        """Belirtilen ayar değerini döndürür."""
        return self._ayarlar.get(anahtar, varsayilan)

    def belirle(self, anahtar: str, deger: Any) -> bool:
        """Bir ayarı günceller ve kaydeder."""
        try:
            deger=_dogrula_ayar(anahtar,deger)
        except (ValueError,TypeError):
            return False
        eski = self._ayarlar[anahtar]
        self._ayarlar[anahtar] = deger
        if self.kaydet():
            return True
        self._ayarlar[anahtar] = eski
        return False

    def sifirla(self) -> bool:
        """Ayarları varsayılan değerlere döndürür."""
        eski = self._ayarlar
        self._ayarlar = dict(VARSAYILAN_AYARLAR)
        if self.kaydet():
            return True
        self._ayarlar = eski
        return False

    def tumunu_al(self) -> Dict[str, Any]:
        """Tüm ayarların bir kopyasını döndürür."""
        return dict(self._ayarlar)

    @property
    def config_path(self) -> str:
        return str(self.config_file)

    @property
    def db_path(self) -> str:
        return str(self.data_dir / "kethuda.db")

    @property
    def log_path(self) -> str:
        return str(self.state_dir / "kethuda.log")


# Global konfigürasyon tekil örneği (singleton)
_global_config: Optional[ConfigManager] = None


def get_config() -> ConfigManager:
    """Merkezi yapılandırma nesnesini döndürür."""
    global _global_config
    if _global_config is None:
        _global_config = ConfigManager()
    return _global_config
