"""Installer contract in a disposable HOME; all system commands are blocked."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class InstallSafety(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.checkout = self.root / "checkout"
        self.checkout.mkdir()
        for file in ("install.sh", "uninstall.sh"):
            shutil.copy2(ROOT / file, self.checkout / file)
        (self.checkout / "kethuda").mkdir()
        (self.checkout / "kethuda/main.py").write_text("# synthetic\n")
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.log = self.root / "calls"
        self.launcher = self.home / ".local/bin/kethuda"
        self.launcher.parent.mkdir(parents=True)
        self.install_root = self.home / ".local/lib/kethuda"
        self.venv = self.install_root / "venv"
        self.env = {"HOME": str(self.home), "PATH": f"{self.bin}:/usr/bin:/bin",
                    "CALLS": str(self.log), "LANG": "C.UTF-8", "TERM": "dumb"}
        scripts = {
            "sudo": '#!/bin/bash\nprintf "sudo %s\\n" "$*" >> "$CALLS"\nexit 1\n',
            "ln": '#!/bin/bash\nfor arg in "$@"; do case "$arg" in /usr/*) echo "system ln" >> "$CALLS"; exit 1;; esac; done\nexec /usr/bin/ln "$@"\n',
            "rm": '#!/bin/bash\nfor arg in "$@"; do case "$arg" in /usr/*) echo "system rm" >> "$CALLS"; exit 1;; esac; done\nexec /usr/bin/rm "$@"\n',
            "pip3": '#!/bin/bash\nprintf "system pip %s\\n" "$*" >> "$CALLS"\nexit 1\n',
            "python3": '''#!/bin/bash
printf 'python3 %s\n' "$*" >> "$CALLS"
if [[ "$1" == -c ]]; then
  case "$2" in *version_info*) printf '3.12\n';; esac
  exit 0
fi
if [[ "$1" == -m && "$2" == venv ]]; then
  mkdir -p "$3/bin"
  cat > "$3/bin/python" <<'EOF'
#!/bin/bash
printf 'venv python %s\n' "$*" >> "$CALLS"
if [[ "$1" == -m && "$2" == pip && "$3" == install ]]; then
  cat > "$(dirname "$0")/kethuda" <<'ENTRY'
#!/bin/bash
echo "KETHUDA v1.0.0"
ENTRY
  chmod +x "$(dirname "$0")/kethuda"
fi
exit 0
EOF
  chmod +x "$3/bin/python"
  exit 0
fi
if [[ "$1" == -m && "$2" == pip ]]; then exit 1; fi
exit 0
''',
        }
        for name, content in scripts.items():
            p = self.bin / name
            p.write_text(content)
            p.chmod(0o755)

    def run_script(self, script, answers=""):
        return subprocess.run(["bash", str(self.checkout / script)],
                              cwd=self.checkout, env=self.env, input=answers,
                              capture_output=True, text=True, timeout=15)

    def test_install_refuses_foreign_regular_launcher(self):
        self.launcher.write_text("unrelated sentinel")
        result = self.run_script("install.sh")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.launcher.read_text(), "unrelated sentinel")
        self.assertFalse(self.install_root.exists())

    def test_uninstall_preserves_foreign_launcher(self):
        other = self.root / "other"
        other.write_text("sentinel")
        self.launcher.symlink_to(other)
        result = self.run_script("uninstall.sh", "h\n")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(self.launcher.is_symlink())
        self.assertEqual(other.read_text(), "sentinel")

    def test_install_uninstall_idempotent_and_preserve_data(self):
        for _ in range(2):
            result = self.run_script("install.sh")
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertTrue(self.launcher.is_symlink())
            self.assertEqual(self.launcher.resolve(), self.venv / "bin/kethuda")
        log = self.log.read_text()
        self.assertIn("venv python -m pip install", log)
        self.assertNotIn("system pip", log)
        self.assertNotIn("sudo ", log)
        self.assertNotIn("system ln", log)
        sentinel = self.home / ".config/kethuda/fixture"
        sentinel.parent.mkdir(parents=True, exist_ok=True)
        sentinel.write_text("keep")
        # Simulate a broken owned launcher, e.g. interrupted upgrade.
        (self.venv / "bin/kethuda").unlink()
        for _ in range(2):
            result = self.run_script("uninstall.sh", "h\n")
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertFalse(self.launcher.is_symlink())
            self.assertEqual(sentinel.read_text(), "keep")

    def test_install_preserves_foreign_symlink(self):
        target = self.root / "other"
        target.write_text("sentinel")
        self.launcher.symlink_to(target)
        self.assertNotEqual(self.run_script("install.sh").returncode, 0)
        self.assertEqual(self.launcher.resolve(), target)

    def test_foreign_install_directory_is_never_adopted(self):
        self.install_root.mkdir(parents=True)
        sentinel = self.install_root / "other"
        sentinel.write_text("sentinel")
        self.assertNotEqual(self.run_script("install.sh").returncode, 0)
        self.assertNotEqual(self.run_script("uninstall.sh", "h\n").returncode, 0)
        self.assertEqual(sentinel.read_text(), "sentinel")

    def test_denied_uninstall_does_not_claim_success(self):
        self.assertEqual(self.run_script("install.sh").returncode, 0)
        denied = self.bin / "rm"
        denied.write_text("#!/bin/bash\nexit 1\n")
        denied.chmod(0o755)
        result = self.run_script("uninstall.sh", "h\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(self.launcher.is_symlink())
        self.assertIn("kaldırılamadı", result.stderr)

    def test_uninstall_preserves_foreign_regular_launcher(self):
        self.launcher.write_text("sentinel")
        self.assertNotEqual(self.run_script("uninstall.sh", "h\n").returncode, 0)
        self.assertEqual(self.launcher.read_text(), "sentinel")
