"""
KETHUDA Komut Yönlendirici Birim Testleri
"""

import unittest
from kethuda.core.command_router import CommandRouter, turkce_normalize


class TestCommandRouter(unittest.TestCase):

    def test_turkce_normalize(self):
        self.assertEqual(turkce_normalize("İŞLEM"), "islem")
        self.assertEqual(turkce_normalize("Geçmiş"), "gecmis")
        self.assertEqual(turkce_normalize("yardım"), "yardim")
        self.assertEqual(turkce_normalize("SÜRÜM"), "surum")
        self.assertEqual(turkce_normalize("çıkış"), "cikis")
        self.assertEqual(turkce_normalize("güncelle"), "guncelle")
        self.assertEqual(turkce_normalize("devre-dışı"), "devre-disi")

    def test_router_bos_arguman_yardim_doner(self):
        kod = CommandRouter.calistir([])
        self.assertEqual(kod, 0)

    def test_router_surum(self):
        kod = CommandRouter.calistir(["surum"])
        self.assertEqual(kod, 0)

    def test_router_yardim(self):
        kod = CommandRouter.calistir(["yardim"])
        self.assertEqual(kod, 0)

    def test_router_gecersiz_komut(self):
        kod = CommandRouter.calistir(["olmayan_komut_xyz"])
        self.assertEqual(kod, 1)

    def test_invalid_pid_never_reaches_process_executor(self):
        from unittest.mock import patch
        for command,callee in (("detay","islem_detayi_goster"),("sonlandir","islemi_sonlandir")):
            with patch("kethuda.core.command_router."+callee) as handler:
                for invalid in ("²","0","-1","9"*5000,"2147483648"):
                    self.assertEqual(CommandRouter.calistir(["islem",command,invalid]),1)
                handler.assert_not_called()

    def test_invalid_file_threshold_does_not_trigger_default_scan(self):
        from unittest.mock import patch
        with patch("kethuda.core.command_router.buyuk_dosyalari_bul") as scan:
            for invalid in ("²","0","-1","gecersiz","9"*5000):
                self.assertEqual(CommandRouter.calistir(["disk","buyuk-dosyalar","/tmp",invalid]),1)
            scan.assert_not_called()

    def test_router_turkce_karakterli_komutlar(self):
        self.assertEqual(CommandRouter.calistir(["sürüm"]), 0)
        self.assertEqual(CommandRouter.calistir(["yardım"]), 0)


if __name__ == "__main__":
    unittest.main()
