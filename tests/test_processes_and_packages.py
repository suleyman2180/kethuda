"""
KETHUDA İşlem ve Paket Yönetimi Birim Testleri
"""

import os
import unittest
from kethuda.modules.processes import islem_listesi_al
from kethuda.modules.packages import _paket_adi_gecerli_mi


class TestProcessesAndPackages(unittest.TestCase):

    def test_islem_listesi_al(self):
        islemler = islem_listesi_al(sirala="cpu", limit=5)
        self.assertIsInstance(islemler, list)
        self.assertGreater(len(islemler), 0)
        p = islemler[0]
        self.assertIn("pid", p)
        self.assertIn("ad", p)
        self.assertIn("cpu", p)
        self.assertIn("ram", p)

    def test_timeout_declined_force_never_claims_process_stopped(self):
        from unittest.mock import Mock,patch
        from kethuda.modules import processes
        proc=Mock(); proc.name.return_value="fixture"
        db=Mock()
        with patch.object(processes,"get_database",return_value=db), patch.object(processes.psutil,"Process",return_value=proc), patch.object(processes.psutil,"wait_procs",return_value=([],[proc])), patch.object(processes,"kullanici_onayi_al",side_effect=[True,False]), patch.object(processes,"islem_kritik_mi",return_value=(False,"")):
            self.assertNotEqual(processes.islemi_sonlandir(99999),0)
        proc.kill.assert_not_called()
        self.assertNotEqual(db.kaydet.call_args.args[2],"BAŞARILI")

    def test_force_timeout_reports_failure(self):
        from unittest.mock import Mock,patch
        from kethuda.modules import processes
        proc=Mock(); proc.name.return_value="fixture"
        db=Mock()
        with patch.object(processes,"get_database",return_value=db), patch.object(processes.psutil,"Process",return_value=proc), patch.object(processes.psutil,"wait_procs",return_value=([],[proc])), patch.object(processes,"kullanici_onayi_al",return_value=True), patch.object(processes,"islem_kritik_mi",return_value=(False,"")):
            self.assertNotEqual(processes.islemi_sonlandir(99999,zorla=True),0)
        proc.kill.assert_called_once()
        self.assertNotEqual(db.kaydet.call_args.args[2],"BAŞARILI")

    def test_process_name_permission_denial_returns_error(self):
        from unittest.mock import Mock,patch
        from kethuda.modules import processes
        proc=Mock(); proc.name.side_effect=processes.psutil.AccessDenied(99999)
        with patch.object(processes,"get_database"), patch.object(processes.psutil,"Process",return_value=proc):
            self.assertNotEqual(processes.islemi_sonlandir(99999),0)
        proc.terminate.assert_not_called()

    def test_paket_adi_dogrulama(self):
        self.assertTrue(_paket_adi_gecerli_mi("python3"))
        self.assertTrue(_paket_adi_gecerli_mi("libssl-dev"))
        self.assertTrue(_paket_adi_gecerli_mi("g++"))
        self.assertTrue(_paket_adi_gecerli_mi("linux-headers-generic"))

        # Komut enjeksiyonu engelleme testleri
        self.assertFalse(_paket_adi_gecerli_mi("python; rm -rf /"))
        self.assertFalse(_paket_adi_gecerli_mi("paket | ls"))
        self.assertFalse(_paket_adi_gecerli_mi("paket & touch test"))
        self.assertFalse(_paket_adi_gecerli_mi("`whoami`"))
        self.assertFalse(_paket_adi_gecerli_mi("$(reboot)"))


if __name__ == "__main__":
    unittest.main()
