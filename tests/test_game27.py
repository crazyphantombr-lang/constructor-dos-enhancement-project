#!/usr/bin/env python3
"""
test_game27.py — Suite de testes automatizados para auditoria do game27.py (pontos A-E).

Execucao:
  python -m unittest test_game27.py -v
"""

import hashlib
import sys
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import game27


def build_synthetic_exe(build_key: str) -> tuple[bytes, bytes]:
    """Cria um binario sintetico com o tamanho exato da build e os bytes originais/alvo dos patches."""
    cfg = game27.BUILDS[build_key]
    patches = game27.load_patches(build_key)
    orig = bytearray(b"\x90" * cfg["size"])
    target = bytearray(b"\x90" * cfg["size"])
    for p in patches:
        off = p["phys"]
        orig[off : off + len(p["old"])] = p["old"]
        target[off : off + len(p["new"])] = p["new"]
    return bytes(orig), bytes(target)


class TestGame27Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.retail_orig, cls.retail_target = build_synthetic_exe("retail_19970807")
        cls.steam_orig, cls.steam_target = build_synthetic_exe("steam_19970905")
        cls.mock_builds = {
            "retail_19970807": {
                **game27.BUILDS["retail_19970807"],
                "orig_sha256": hashlib.sha256(cls.retail_orig).hexdigest(),
                "target_sha256": hashlib.sha256(cls.retail_target).hexdigest(),
            },
            "steam_19970905": {
                **game27.BUILDS["steam_19970905"],
                "orig_sha256": hashlib.sha256(cls.steam_orig).hexdigest(),
                "target_sha256": hashlib.sha256(cls.steam_target).hexdigest(),
            },
        }

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _run(self, argv):
        with mock.patch.dict(game27.BUILDS, self.mock_builds, clear=True):
            game27.main(argv)

    # --- Ponto A: Validacao rigorosa do backup original ---
    def test_A_corrupted_orig_bak_aborts(self):
        exe = self.root / "GAME.EXE"
        exe.write_bytes(self.retail_orig)
        (self.root / "GAME.ORIG.BAK").write_bytes(b"corrompido")

        with self.assertRaises(SystemExit) as cm:
            self._run(["--input", str(exe), "--output", str(exe)])
        self.assertEqual(cm.exception.code, 1)
        self.assertEqual(exe.read_bytes(), self.retail_orig)

    def test_A_other_edition_orig_bak_aborts(self):
        exe = self.root / "GAME.EXE"
        exe.write_bytes(self.retail_orig)
        (self.root / "GAME.ORIG.BAK").write_bytes(self.steam_orig)

        with self.assertRaises(SystemExit) as cm:
            self._run(["--input", str(exe), "--output", str(exe)])
        self.assertEqual(cm.exception.code, 1)
        self.assertEqual(exe.read_bytes(), self.retail_orig)

    # --- Ponto B: Rastreabilidade e seguranca de --restore-prev e --restore-orig ---
    def test_B_restore_prev_requires_manifest_unless_force(self):
        exe = self.root / "GAME.EXE"
        prev = self.root / "GAME.PREV.BAK"
        exe.write_bytes(self.retail_target)
        prev.write_bytes(b"versao_anterior")

        with self.assertRaises(SystemExit) as cm:
            self._run(["--restore-prev", "--output", str(exe)])
        self.assertEqual(cm.exception.code, 1)
        self.assertEqual(exe.read_bytes(), self.retail_target)

        self._run(["--restore-prev", "--output", str(exe), "--force"])
        self.assertEqual(exe.read_bytes(), b"versao_anterior")

    def test_B_restore_prev_hash_mismatch_aborts_unless_force(self):
        exe = self.root / "GAME.EXE"
        orig_bak = self.root / "GAME.ORIG.BAK"
        # Cria uma versao intermediaria (com 1o patch ja aplicado) e ORIG.BAK valido
        inter = bytearray(self.retail_orig)
        p0 = game27.load_patches("retail_19970807")[0]
        inter[p0["phys"] : p0["phys"] + len(p0["new"])] = p0["new"]
        exe.write_bytes(bytes(inter))
        orig_bak.write_bytes(self.retail_orig)

        self._run(["--input", str(exe), "--output", str(exe)])
        prev_bak = self.root / "GAME.PREV.BAK"
        self.assertTrue(prev_bak.exists())

        # Adultera GAME.PREV.BAK
        prev_bak.write_bytes(b"adulterado")
        with self.assertRaises(SystemExit) as cm:
            self._run(["--restore-prev", "--output", str(exe)])
        self.assertEqual(cm.exception.code, 1)

        # Com --force deve restaurar
        self._run(["--restore-prev", "--output", str(exe), "--force"])
        self.assertEqual(exe.read_bytes(), b"adulterado")

    def test_B_restore_orig_validates_edition_from_manifest(self):
        exe = self.root / "GAME.EXE"
        exe.write_bytes(self.retail_orig)
        self._run(["--input", str(exe), "--output", str(exe)])

        # Troca GAME.ORIG.BAK pelo original da OUTRA edicao (Steam)
        (self.root / "GAME.ORIG.BAK").write_bytes(self.steam_orig)
        with self.assertRaises(SystemExit) as cm:
            self._run(["--restore-orig", "--output", str(exe)])
        self.assertEqual(cm.exception.code, 1)

    # --- Ponto C: Heuristica de tamanho nao comprova compatibilidade ---
    def test_C_size_heuristic_blocked_without_ignore_sha256(self):
        exe = self.root / "GAME.EXE"
        variant = bytearray(self.retail_orig)
        variant[0] ^= 0xFF  # altera byte fora dos patches -> SHA-256 desconhecido, mesmo tamanho
        exe.write_bytes(bytes(variant))

        with self.assertRaises(SystemExit) as cm:
            self._run(["--input", str(exe), "--output", str(exe), "--dry-run"])
        self.assertEqual(cm.exception.code, 1)

    # --- Ponto D: --ignore-sha256 mantem validacao local inviolavel ---
    def test_D_ignore_sha256_enforces_local_bytes(self):
        exe = self.root / "GAME.EXE"
        broken = bytearray(self.retail_orig)
        p0 = game27.load_patches("retail_19970807")[0]
        broken[p0["phys"]] ^= 0xFF  # corrompe byte exatamente em um offset de patch
        exe.write_bytes(bytes(broken))

        with self.assertRaises(SystemExit) as cm:
            self._run(["--input", str(exe), "--output", str(exe), "--ignore-sha256"])
        self.assertEqual(cm.exception.code, 2)
        self.assertEqual(exe.read_bytes(), bytes(broken))

    # --- Ponto E: Saida em diretorio diferente + caminhos relativos no manifesto ---
    def test_E_custom_output_dir_and_relative_manifest_paths(self):
        in_dir = self.root / "origem"
        out_dir = self.root / "destino"
        in_dir.mkdir()
        src_exe = in_dir / "CONSTRUCTOR_ORIG.EXE"
        dst_exe = out_dir / "MYGAME.EXE"
        src_exe.write_bytes(self.retail_orig)

        self._run(["--input", str(src_exe), "--output", str(dst_exe)])

        orig_bak = out_dir / "MYGAME.ORIG.BAK"
        manifest_path = out_dir / "GAME27_manifest.json"
        self.assertTrue(dst_exe.exists())
        self.assertTrue(orig_bak.exists())
        self.assertTrue(manifest_path.exists())

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["target"]["path"], "MYGAME.EXE")
        self.assertEqual(manifest["backups"]["orig"]["path"], "MYGAME.ORIG.BAK")
        self.assertEqual(manifest["detection_method"], "sha256")
        self.assertEqual(manifest["summary"]["applied_count"], len(game27.load_patches("retail_19970807")))


if __name__ == "__main__":
    unittest.main()