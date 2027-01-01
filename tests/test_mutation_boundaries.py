"""Router integration with fake system executors; never mutates host services."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from kethuda.core.command_router import CommandRouter
from kethuda.core import permissions
from kethuda.modules import cleanup, services, packages


class MutationBoundaries(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.db = Mock()
        for module in (cleanup, services, packages):
            p = patch.object(module, "get_database", return_value=self.db)
            p.start()
            self.addCleanup(p.stop)
        p = patch.object(Path, "home", return_value=self.home)
        p.start()
        self.addCleanup(p.stop)
        self.output = io.StringIO()
        p = contextlib.redirect_stdout(self.output)
        p.__enter__()
        self.addCleanup(p.__exit__, None, None, None)

    def test_missing_sudo_never_launches(self):
        with patch.object(permissions, "root_mu", return_value=False), \
             patch.object(permissions, "sudo_mevcut_mu", return_value=False), \
             patch.object(permissions.subprocess, "run") as run:
            code, _, message = permissions.guvenli_komut_calistir(["systemctl", "start", "fixture.service"], sudo_kullan=True)
        self.assertNotEqual(code, 0)
        self.assertIn("sudo", message)
        run.assert_not_called()

    def test_permissionerror_reports_permission_failure(self):
        with patch.object(permissions.subprocess, "run", side_effect=PermissionError("denied")):
            code, _, message = permissions.guvenli_komut_calistir(["fixture"])
        self.assertNotEqual(code, 0)
        self.assertIn("izin", message.lower())

    def test_service_decline_and_denial(self):
        with patch.object(services, "servis_kritik_mi", return_value=(False, "")), \
             patch.object(services, "kullanici_onayi_al", return_value=False), \
             patch.object(services, "guvenli_komut_calistir") as run:
            CommandRouter.calistir(["servis", "durdur", "fixture"])
            run.assert_not_called()
        with patch.object(services, "servis_kritik_mi", return_value=(False, "")), \
             patch.object(services, "kullanici_onayi_al", return_value=True), \
             patch.object(services, "guvenli_komut_calistir", return_value=(1, "", "permission denied")) as run:
            self.assertNotEqual(CommandRouter.calistir(["servis", "durdur", "fixture"]), 0)
            run.assert_called_once()
        self.assertIn("permission denied", self.output.getvalue())

    def test_restart_of_critical_service_is_blocked_before_executor(self):
        with patch.object(services,"servis_kritik_mi",return_value=(True,"critical")), patch.object(services,"kullanici_onayi_al",return_value=True), patch.object(services,"guvenli_komut_calistir") as run:
            self.assertNotEqual(CommandRouter.calistir(["servis","yeniden-baslat","ssh"]),0)
            run.assert_not_called()

    def test_service_pattern_and_option_arguments_rejected(self):
        with patch.object(services,"systemctl_mevcut_mu",return_value=True), patch.object(services,"kullanici_onayi_al",return_value=True), patch.object(services,"guvenli_komut_calistir",return_value=(0,"","")) as run:
            for action in ("durum","baslat","durdur","yeniden-baslat","devre-disi"):
                for invalid in ("*.service","--all","some service","/tmp/fixture"):
                    self.assertNotEqual(CommandRouter.calistir(["servis",action,invalid]),0)
            run.assert_not_called()

    def test_valid_explicit_instance_is_normalized(self):
        with patch.object(services,"kullanici_onayi_al",return_value=True), patch.object(services,"guvenli_komut_calistir",return_value=(0,"","")) as run:
            self.assertEqual(CommandRouter.calistir(["servis","baslat","fixture@instance"]),0)
            run.assert_called_once_with(["systemctl","start","fixture@instance.service"],sudo_kullan=True)

    def test_package_update_decline_and_permission_denial(self):
        with patch.object(packages, "kullanici_onayi_al", return_value=False), \
             patch.object(packages, "guvenli_komut_calistir") as run:
            CommandRouter.calistir(["paket", "guncelle"])
            run.assert_not_called()
        with patch.object(packages, "kullanici_onayi_al", return_value=True), \
             patch.object(packages, "guvenli_komut_calistir", return_value=(1, "", "permission denied")) as run:
            self.assertNotEqual(CommandRouter.calistir(["paket", "guncelle"]), 0)
            run.assert_called_once_with(["apt-get", "update"], sudo_kullan=True, zaman_asimi=300)

    def test_package_remove_failed_preview_blocks_mutation(self):
        with patch.object(packages, "kullanici_onayi_al", return_value=True), \
             patch.object(packages, "guvenli_komut_calistir", return_value=(1, "", "permission denied")) as run:
            self.assertNotEqual(CommandRouter.calistir(["paket", "kaldir", "fixture"]), 0)
            run.assert_called_once_with(["apt-get", "--dry-run", "remove", "fixture"])

    def test_cleanup_decline_or_partial_failure(self):
        fixture = self.home / ".cache/thumbnails/fixture"
        fixture.parent.mkdir(parents=True)
        fixture.write_text("keep")
        areas = [{"id": "thumbnails", "sayi": 1, "boyut": 4}]
        with patch.object(cleanup, "temizlik_alanlarini_analiz_et", return_value=areas), \
             patch.object(cleanup, "kullanici_onayi_al", return_value=False), \
             patch.object(cleanup, "guvenli_komut_calistir") as run:
            CommandRouter.calistir(["temizlik", "calistir"])
            run.assert_not_called()
            self.assertEqual(fixture.read_text(), "keep")
        # Real filesystem operations also denied, but only on synthetic HOME.
        with patch.object(cleanup, "temizlik_alanlarini_analiz_et", return_value=areas), \
             patch.object(cleanup, "kullanici_onayi_al", return_value=True), \
             patch.object(cleanup, "guvenli_komut_calistir", return_value=(1, "", "permission denied")), \
             patch.object(Path, "unlink", side_effect=PermissionError("fixture denied")):
            self.assertNotEqual(CommandRouter.calistir(["temizlik", "calistir"]), 0)
            self.assertEqual(fixture.read_text(), "keep")

    def test_cleanup_refuses_linked_trash_root_without_touching_target(self):
        outside=self.home/"documents"
        (outside/"files").mkdir(parents=True)
        kept=outside/"files"/"keep.txt"
        kept.write_text("valuable")
        link=self.home/".local/share/Trash"
        link.parent.mkdir(parents=True)
        link.symlink_to(outside,target_is_directory=True)
        areas=[{"id":"cop_kutusu","sayi":1,"boyut":8}]
        with patch.object(cleanup,"temizlik_alanlarini_analiz_et",return_value=areas), patch.object(cleanup,"kullanici_onayi_al",return_value=True), patch.object(cleanup,"guvenli_komut_calistir") as run:
            self.assertNotEqual(CommandRouter.calistir(["temizlik","calistir"]),0)
            self.assertEqual(kept.read_text(),"valuable")
            run.assert_not_called()

    def test_cleanup_refuses_linked_parent_cache(self):
        outside=self.home/"documents"
        outside.mkdir()
        kept=outside/"keep.log"
        kept.write_text("valuable")
        (self.home/".cache").symlink_to(outside,target_is_directory=True)
        areas=[{"id":"cache_logs","sayi":1,"boyut":8}]
        with patch.object(cleanup,"temizlik_alanlarini_analiz_et",return_value=areas), patch.object(cleanup,"kullanici_onayi_al",return_value=True), patch.object(cleanup,"guvenli_komut_calistir") as run:
            self.assertNotEqual(CommandRouter.calistir(["temizlik","calistir"]),0)
            self.assertEqual(kept.read_text(),"valuable")
            run.assert_not_called()

    def test_cleanup_apt_permission_denial_not_success(self):
        fixture = self.home / ".cache/thumbnails/fixture"
        fixture.parent.mkdir(parents=True)
        fixture.write_text("keep")
        areas = [{"id": "apt_cache", "sayi": 1, "boyut": 4},
                 {"id": "thumbnails", "sayi": 1, "boyut": 4}]
        with patch.object(cleanup, "temizlik_alanlarini_analiz_et", return_value=areas), \
             patch.object(cleanup, "kullanici_onayi_al", return_value=True), \
             patch.object(cleanup, "guvenli_komut_calistir", return_value=(1, "", "permission denied")) as run:
            self.assertNotEqual(CommandRouter.calistir(["temizlik", "calistir"]), 0)
            run.assert_called_once_with(["apt-get", "clean"], sudo_kullan=True)
        self.assertIn("permission denied", self.output.getvalue())
        self.assertEqual(fixture.read_text(), "keep")
