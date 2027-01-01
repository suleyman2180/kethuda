"""
KETHUDA Yapılandırma Birim Testleri
"""

import os
import unittest
import tempfile
from pathlib import Path
from kethuda.config import ConfigManager, VARSAYILAN_AYARLAR


class TestConfigManager(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.config_path = os.path.join(self.temp_dir.name, "config.json")
        self.cfg = ConfigManager(custom_path=self.config_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_varsayilan_ayarlar_yuklenir(self):
        for k, v in VARSAYILAN_AYARLAR.items():
            self.assertEqual(self.cfg.getir(k), v)

    def test_ayar_degistirme_ve_kalicilik(self):
        self.assertTrue(self.cfg.belirle("renkler", False))
        self.assertFalse(self.cfg.getir("renkler"))

        # Yeniden yükle ve kalıcılığı test et
        yeni_cfg = ConfigManager(custom_path=self.config_path)
        self.assertFalse(yeni_cfg.getir("renkler"))

    def test_sayisal_ayar_dogrulama(self):
        self.assertTrue(self.cfg.belirle("buyuk_dosya_esigi_mb", "100"))
        self.assertEqual(self.cfg.getir("buyuk_dosya_esigi_mb"), 100)

        # Geçersiz sayısal değer
        self.assertFalse(self.cfg.belirle("buyuk_dosya_esigi_mb", "gecersiz_sayi"))

    def test_invalid_boolean_never_disables_confirmation(self):
        self.assertFalse(self.cfg.belirle("onay_istensin", "evte"))
        self.assertTrue(self.cfg.getir("onay_istensin"))
        self.assertTrue(self.cfg.belirle("onay_istensin", "hayır"))
        self.assertFalse(self.cfg.getir("onay_istensin"))

    def test_range_and_unknown_setting_validation(self):
        for key,value in (("disk_uyari_yuzdesi",101),("disk_uyari_yuzdesi",-1),("buyuk_dosya_esigi_mb",0),("buyuk_klasor_esigi_mb",-9),("bilinmeyen",123)):
            self.assertFalse(self.cfg.belirle(key,value))

    def test_invalid_persisted_values_restore_safe_defaults(self):
        import json
        Path(self.config_path).write_text(json.dumps({"onay_istensin":"maybe","kritik_islem_korumasi":None,"disk_uyari_yuzdesi":-9,"renkler":False}))
        loaded=ConfigManager(custom_path=self.config_path)
        self.assertTrue(loaded.getir("onay_istensin"))
        self.assertTrue(loaded.getir("kritik_islem_korumasi"))
        self.assertEqual(loaded.getir("disk_uyari_yuzdesi"),85)
        self.assertFalse(loaded.getir("renkler"))

    def test_gunluk_seviyesi_dogrulama(self):
        self.assertTrue(self.cfg.belirle("gunluk_seviyesi", "DEBUG"))
        self.assertEqual(self.cfg.getir("gunluk_seviyesi"), "DEBUG")
        self.assertFalse(self.cfg.belirle("gunluk_seviyesi", "YANLIS_SEVIYE"))

    def test_write_failure_preserves_file_and_in_memory_value(self):
        from unittest.mock import patch
        original=Path(self.config_path).read_bytes()
        with patch("kethuda.config.os.replace",side_effect=PermissionError("fixture denied")):
            self.assertFalse(self.cfg.belirle("disk_uyari_yuzdesi",95))
        self.assertEqual(self.cfg.getir("disk_uyari_yuzdesi"),85)
        self.assertEqual(Path(self.config_path).read_bytes(),original)
        self.assertEqual(list(Path(self.config_path).parent.iterdir()),[Path(self.config_path)])

    def test_ayarlari_sifirla(self):
        self.cfg.belirle("disk_uyari_yuzdesi", 95)
        self.assertEqual(self.cfg.getir("disk_uyari_yuzdesi"), 95)
        self.cfg.sifirla()
        self.assertEqual(self.cfg.getir("disk_uyari_yuzdesi"), VARSAYILAN_AYARLAR["disk_uyari_yuzdesi"])


if __name__ == "__main__":
    unittest.main()
