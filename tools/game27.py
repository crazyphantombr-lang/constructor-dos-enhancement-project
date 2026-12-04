#!/usr/bin/env python3
"""
game27.py — Patch unificado 800x600 para Constructor DOS (Marco publico: GAME27).

Suporta nativamente as duas builds oficiais (deteccao automatica por SHA-256):
  - Retail / CD (Aug 07 1997, 1.156.937 bytes):
      ORIG: f9f806904b1ca5f52c781975ae90d9e96929fc005d6a17a69e090e81ba836a90
      G27 : 8dd0fe0feacf1d483faa93dc6e5f87d4a077b0d7d9bed3c74fd15d8b89e8a068
  - Steam Classic (Sep 05 1997, 1.162.853 bytes):
      ORIG: cecb6689b2c54433d886583c9b349db075cbf5554f855f7fb521262df7450360
      G27 : a79c626e0c35c7a03c1504048493e0d46685341fad0060be9762fb75f641a5de

Regras de seguranca auditadas:
  A. Backup original (<stem>.ORIG.BAK): nunca confia em um backup preexistente sem
     validar seu SHA-256 contra a build exata em uso.
  B. Restauracao rastreavel:
     - --restore-prev exige manifesto valido e SHA-256 correspondente (use --force
       apenas se desejar contornar conscientemente essa verificacao).
     - --restore-orig valida o backup contra a edicao exata registrada no manifesto.
  C. Deteccao por tamanho: quando o SHA-256 nao e reconhecido, o tamanho e usado
     apenas como heuristica inicial (registrada no manifesto) — tamanho igual NAO
     comprova compatibilidade.
  D. Modo experimental (--ignore-sha256): contorna apenas a trava global de hash.
     NAO torna compativel uma edicao desconhecida; a validacao local byte a byte
     de CADA patch individual continua obrigatoria, sem excecoes.
  E. Caminhos ancorados: backups (<stem>.ORIG.BAK, <stem>.PREV.BAK) e manifesto
     (GAME27_manifest.json) sao sempre gravados no diretorio de --output, com
     caminhos relativos registrados no manifesto e validacao de caminhos resolvidos.

Exemplos de uso:
  python game27.py --dry-run
  python game27.py
  python game27.py --list-groups
  python game27.py --restore-prev
  python game27.py --restore-orig
"""

import argparse
import base64
import hashlib
import json
import shutil
import sys
import zlib
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

RELEASE_TAG = "GAME27"
DEFAULT_TARGET = Path("GAME.EXE")

GROUP_DOCS = {
    "VIDEO_800x600_CORE": "Modo VESA 800x600, dimensoes globais de tela e alocacao de buffers",
    "ISOMETRIC_STRIDE_800": "Tabelas de stride/deslocamento isometrico (640 -> 800 px/linha)",
    "VIEWPORT_CAMERA_ENGINE": "Viewport jogavel 576x480, limites de camera e loops de renderizacao",
    "VIEWPORT_BLIT_576x480": "Rotinas de blit do viewport 576x480 (X=32..608, Y=32..512)",
    "FULLSCREEN_CLIP_800x600": "Janelas de clipping tela cheia (640x480 -> 800x600)",
    "HUD_RIGHT_PANEL_640": "Deslocamento do painel direito (radar, retratos, barra %) de X=480 -> X=640",
    "MESSAGE_BAR_800x600": "Reposicionamento da barra de mensagens inferior (X=40, Y=530, W=440)",
    "POPUPS_MODAL_576x480": "Centralizacao de popups/dialogos modais, altura Y=176 e tela cinza 576x480",
    "TEXT_CENTER_576x480": "Centralizacao de 14 titulos e avisos NAO CONSTRUIDO (X=240 -> X=320)",
    "WORLDRADAR_576x480": "Expansao da tela do Globo / Compra de Terrenos (WorldRadar) para 576x480",
    "BUILDER_ESTATE_CLIP": "SetClipWindow 576x480 no modo Construcao (Builder), Terrenos e destaque",
    "OBJ3_SCREEN_BOUNDS": "Limites globais de tela e mouse no Objeto 3 (640x480 -> 800x600)",
    "OBJ3_VIEWPORT_MOUSE_576x480": "Regioes de mouse do viewport no Objeto 3 (448x448 -> 608x512)",
    "OBJ3_HUD_RIGHT_BUTTONS_640": "Areas clicaveis dos botoes do painel direito no Objeto 3 (+160 px em X)",
    "OBJ3_MENU_BUTTONS_800x600": "Areas clicaveis dos menus (BGMAINMN, BGSYSTMN, BGGAMEMN, BGLOAD) em 800x600",
}
GROUP_NAMES = list(GROUP_DOCS.keys())

_RETAIL_B64 = (
    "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"
)

_STEAM_B64 = (
    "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"
)

BUILDS = {
    "retail_19970807": {
        "label": "Retail/CD (Aug 07 1997)",
        "size": 1156937,
        "orig_sha256": "f9f806904b1ca5f52c781975ae90d9e96929fc005d6a17a69e090e81ba836a90",
        "target_sha256": "8dd0fe0feacf1d483faa93dc6e5f87d4a077b0d7d9bed3c74fd15d8b89e8a068",
        "payload_b64": _RETAIL_B64,
    },
    "steam_19970905": {
        "label": "Steam Classic (Sep 05 1997)",
        "size": 1162853,
        "orig_sha256": "cecb6689b2c54433d886583c9b349db075cbf5554f855f7fb521262df7450360",
        "target_sha256": "a79c626e0c35c7a03c1504048493e0d46685341fad0060be9762fb75f641a5de",
        "payload_b64": _STEAM_B64,
    },
}


def load_patches(build_key: str):
    raw = zlib.decompress(base64.b64decode(BUILDS[build_key]["payload_b64"]))
    items = json.loads(raw.decode("ascii"))
    return [
        {
            "id": f"P{idx + 1:04d}",
            "group": GROUP_NAMES[g_idx],
            "phys": phys,
            "old": bytes.fromhex(old_hex),
            "new": bytes.fromhex(new_hex),
        }
        for idx, (g_idx, phys, old_hex, new_hex) in enumerate(items)
    ]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def resolve_artifact_paths(output_path: Path):
    """Ancora backups e manifesto no diretorio de saida, nomeados pelo stem."""
    out_dir = output_path.parent
    stem = output_path.stem
    return (
        out_dir / f"{stem}.ORIG.BAK",
        out_dir / f"{stem}.PREV.BAK",
        out_dir / f"{RELEASE_TAG}_manifest.json",
    )


def format_rel_path(path: Path, base_dir: Path) -> str:
    """Retorna caminho relativo ao diretorio do manifesto sempre que possivel."""
    resolved_p = path.resolve()
    resolved_base = base_dir.resolve()
    try:
        return resolved_p.relative_to(resolved_base).as_posix()
    except ValueError:
        return str(resolved_p)


def safe_copy(src: Path, dst: Path):
    """Valida caminhos resolvidos antes de copiar, evitando sobrescrita acidental sobre si mesmo."""
    src_res = src.resolve()
    dst_res = dst.resolve()
    if not src_res.is_file():
        print(f"[ERRO] Arquivo de origem invalido ou inexistente: {src_res}")
        sys.exit(1)
    if src_res == dst_res:
        print(f"[ERRO] Origem e destino resolvem para o mesmo arquivo: {src_res}")
        sys.exit(1)
    dst_res.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_res, dst_res)


def load_manifest(manifest_path: Path):
    if not manifest_path.exists():
        return None
    try:
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"[ERRO] Manifesto corrompido ou ilegivel ({manifest_path}): {exc}")
        sys.exit(1)


def detect_build(in_bytes: bytes, in_sha: str):
    """Retorna (build_key, detection_method): 'sha256', 'size_heuristic' ou (None, None)."""
    for key, cfg in BUILDS.items():
        if in_sha in (cfg["orig_sha256"], cfg["target_sha256"]):
            return key, "sha256"
    for key, cfg in BUILDS.items():
        if len(in_bytes) == cfg["size"]:
            return key, "size_heuristic"
    return None, None


def cmd_list_groups():
    for key, cfg in BUILDS.items():
        patches = load_patches(key)
        counts = Counter(p["group"] for p in patches)
        print(f"=== {cfg['label']} — {len(patches)} patches ===")
        for name, desc in GROUP_DOCS.items():
            print(f"  {name:28s} ({counts[name]:3d} blocos) — {desc}")
        print()


def cmd_restore_orig(output_path: Path):
    orig_bak, _, manifest_path = resolve_artifact_paths(output_path)
    if not orig_bak.exists():
        print(f"[ERRO] Backup original nao encontrado: {orig_bak}")
        sys.exit(1)

    bak_sha = sha256_bytes(orig_bak.read_bytes())
    manifest = load_manifest(manifest_path)

    if manifest and manifest.get("build") in BUILDS:
        build_key = manifest["build"]
        expected_sha = BUILDS[build_key]["orig_sha256"]
        if bak_sha != expected_sha:
            print(f"[ERRO] {orig_bak} nao corresponde a edicao registrada no manifesto ({BUILDS[build_key]['label']})!")
            print(f"       Esperado  : {expected_sha}")
            print(f"       Encontrado: {bak_sha}")
            sys.exit(1)
        label = BUILDS[build_key]["label"]
    else:
        matched = [cfg["label"] for cfg in BUILDS.values() if cfg["orig_sha256"] == bak_sha]
        if not matched:
            print(f"[ERRO] {orig_bak} nao bate com nenhum SHA-256 oficial conhecido! ({bak_sha})")
            sys.exit(1)
        label = matched[0]
        print(f"[AVISO] Manifesto ausente ({manifest_path}); validado contra hash oficial conhecido ({label}).")

    safe_copy(orig_bak, output_path)
    print(f"[RESTORE] {output_path} restaurado a partir de {orig_bak} ({label}, SHA-256={bak_sha[:16]}...).")


def cmd_restore_prev(output_path: Path, force: bool):
    _, prev_bak, manifest_path = resolve_artifact_paths(output_path)
    if not prev_bak.exists():
        print(f"[ERRO] Backup anterior nao encontrado: {prev_bak}")
        sys.exit(1)

    bak_sha = sha256_bytes(prev_bak.read_bytes())
    manifest = load_manifest(manifest_path)
    recorded_sha = (manifest or {}).get("backups", {}).get("prev", {}).get("sha256")

    if not manifest or not recorded_sha:
        if not force:
            print(f"[ERRO] Manifesto ausente ou sem registro de SHA-256 para {prev_bak} ({manifest_path}).")
            print("       Por seguranca, --restore-prev exige rastreabilidade no manifesto.")
            print("       Se tiver certeza absoluta do arquivo, rode novamente com --force.")
            sys.exit(1)
        print(f"[AVISO --force] Restaurando {prev_bak} SEM validacao de manifesto (SHA-256={bak_sha[:16]}...).")
    elif bak_sha != recorded_sha:
        if not force:
            print(f"[ERRO] SHA-256 de {prev_bak} diverge do valor registrado no manifesto!")
            print(f"       Registrado: {recorded_sha}")
            print(f"       Encontrado: {bak_sha}")
            print("       Abortado por seguranca. Use --force apenas se tiver certeza.")
            sys.exit(1)
        print(f"[AVISO --force] SHA-256 divergente ignorado conscientemente! ({bak_sha[:16]}... != {recorded_sha[:16]}...)")

    safe_copy(prev_bak, output_path)
    print(f"[RESTORE] {output_path} restaurado a partir de {prev_bak} (SHA-256={bak_sha[:16]}...).")


def main(argv=None):
    p = argparse.ArgumentParser(description=f"Patch unificado 800x600 para Constructor DOS (Marco {RELEASE_TAG}).")
    p.add_argument("--input", type=Path, default=DEFAULT_TARGET, help="Executavel de entrada (padrao: GAME.EXE)")
    p.add_argument("--output", type=Path, default=DEFAULT_TARGET, help="Executavel de saida (padrao: GAME.EXE)")
    p.add_argument("--dry-run", action="store_true", help="Valida hashes e todos os patches em memoria sem gravar")
    p.add_argument(
        "--ignore-sha256",
        action="store_true",
        help=(
            "Modo EXPERIMENTAL: contorna apenas a trava global de SHA-256. "
            "NAO torna compativel uma edicao desconhecida; a validacao local byte a byte "
            "de cada patch continua obrigatoria."
        ),
    )
    p.add_argument("--list-groups", action="store_true", help="Lista os grupos documentados de patches e sai")
    p.add_argument("--restore-prev", action="store_true", help="Restaura saida a partir de <stem>.PREV.BAK (exige manifesto)")
    p.add_argument("--restore-orig", action="store_true", help="Restaura saida a partir de <stem>.ORIG.BAK")
    p.add_argument("--force", action="store_true", help="Usado com --restore-prev para ignorar ausencia/divergencia de manifesto")
    args = p.parse_args(argv)

    if args.list_groups:
        cmd_list_groups()
        return
    if args.restore_prev:
        cmd_restore_prev(args.output, force=args.force)
        return
    if args.restore_orig:
        cmd_restore_orig(args.output)
        return

    if not args.input.exists():
        print(f"[ERRO] Arquivo de entrada nao encontrado: {args.input}")
        sys.exit(1)

    orig_bak, prev_bak, manifest_path = resolve_artifact_paths(args.output)
    out_dir = args.output.parent

    in_bytes = args.input.read_bytes()
    in_sha = sha256_bytes(in_bytes)
    build_key, detection_method = detect_build(in_bytes, in_sha)

    print(f"=== Patch Unificado Constructor 800x600 (Marco {RELEASE_TAG}) ===")
    print(f"Entrada : {args.input} ({len(in_bytes):,} bytes)")
    print(f"Saida   : {args.output}")
    print(f"SHA-256 : {in_sha}")

    if build_key is None:
        sizes = ", ".join(f"{c['size']:,} ({c['label']})" for c in BUILDS.values())
        print(f"[ERRO] Tamanho incompativel: {len(in_bytes):,} bytes (esperados: {sizes}).")
        sys.exit(1)

    cfg = BUILDS[build_key]
    print(f"Build   : {cfg['label']} (deteccao: {detection_method})")
    if detection_method == "size_heuristic":
        print("[AVISO] Build identificada apenas por heuristica de tamanho — tamanho igual NAO comprova compatibilidade.")

    if in_sha == cfg["target_sha256"]:
        print(f"[OK] O arquivo ja corresponde exatamente ao marco {RELEASE_TAG} ({cfg['label']}). Nenhuma alteracao necessaria.")
        return

    is_orig = (in_sha == cfg["orig_sha256"])

    # Ponto A: Nunca confiar em um <stem>.ORIG.BAK preexistente sem conferir seu SHA-256
    orig_bak_valid = False
    if orig_bak.exists():
        orig_bak_sha = sha256_bytes(orig_bak.read_bytes())
        if orig_bak_sha != cfg["orig_sha256"]:
            print(f"[ERRO] Backup original preexistente ({orig_bak}) NAO bate com o SHA-256 oficial da build {cfg['label']}!")
            print(f"       Esperado  : {cfg['orig_sha256']}")
            print(f"       Encontrado: {orig_bak_sha}")
            print("       Remova ou mova o backup invalido antes de continuar.")
            sys.exit(1)
        orig_bak_valid = True

    if not is_orig:
        if orig_bak_valid:
            print(f"[INFO] {args.input} ja possui alteracoes anteriores; {orig_bak} oficial verificado.")
        elif not args.ignore_sha256:
            print(f"[ERRO] SHA-256 nao corresponde ao original esperado e {orig_bak} oficial nao existe.")
            print(f"       Esperado  : {cfg['orig_sha256']}")
            print(f"       Encontrado: {in_sha}")
            print("       Modo experimental: --ignore-sha256 contorna apenas a trava global (nao garante compatibilidade).")
            sys.exit(1)
        else:
            print("[AVISO] --ignore-sha256 ativo (MODO EXPERIMENTAL): trava global ignorada; validacao local byte a byte continua obrigatoria.")

    patches = load_patches(build_key)
    data = bytearray(in_bytes)
    applied_cnt = 0
    already_cnt = 0
    group_applied = Counter()
    group_already = Counter()
    group_total = Counter()

    for patch in patches:
        phys = patch["phys"]
        old_b = patch["old"]
        new_b = patch["new"]
        cur_b = bytes(data[phys : phys + len(old_b)])
        group_total[patch["group"]] += 1

        if cur_b == old_b:
            data[phys : phys + len(new_b)] = new_b
            applied_cnt += 1
            group_applied[patch["group"]] += 1
        elif cur_b == new_b:
            already_cnt += 1
            group_already[patch["group"]] += 1
        else:
            print("\n[ABORTADO] Falha na validacao local de bytes! Nenhum arquivo foi modificado.")
            print(f"  Build      : {cfg['label']}")
            print(f"  Patch ID   : {patch['id']}")
            print(f"  Grupo      : {patch['group']} ({GROUP_DOCS[patch['group']]})")
            print(f"  Offset Phys: 0x{phys:X} ({len(old_b)} byte(s))")
            print(f"  Esperado   : {old_b.hex().upper()} (original) ou {new_b.hex().upper()} (ja aplicado)")
            print(f"  Encontrado : {cur_b.hex().upper()}")
            sys.exit(2)

    out_bytes = bytes(data)
    out_sha = sha256_bytes(out_bytes)
    print(f"[OK] Validacao local concluida: {applied_cnt} patch(es) a aplicar, {already_cnt} ja aplicado(s).")
    print(f"     SHA-256 destino: {out_sha}")
    if is_orig and out_sha != cfg["target_sha256"]:
        print(f"[ERRO] SHA-256 final inesperado: {out_sha} != {cfg['target_sha256']}")
        sys.exit(3)

    if args.dry_run:
        print("\n=== DRY-RUN CONCLUIDO COM SUCESSO (nenhum arquivo alterado) ===")
        return

    out_dir.mkdir(parents=True, exist_ok=True)

    # Backups em duas camadas com validacao de caminhos resolvidos
    backups_meta = {}
    if is_orig and not orig_bak.exists():
        safe_copy(args.input, orig_bak)
        orig_bak_valid = True
        print(f"[BACKUP] Original salvo em {orig_bak} (SHA-256 verificado)")

    if orig_bak_valid:
        backups_meta["orig"] = {
            "path": format_rel_path(orig_bak, out_dir),
            "sha256": cfg["orig_sha256"],
        }

    if args.output.exists():
        cur_out_sha = sha256_bytes(args.output.read_bytes())
        if cur_out_sha not in (cfg["orig_sha256"], cfg["target_sha256"]):
            safe_copy(args.output, prev_bak)
            backups_meta["prev"] = {
                "path": format_rel_path(prev_bak, out_dir),
                "sha256": cur_out_sha,
            }
            print(f"[BACKUP] Versao anterior salva em {prev_bak} (SHA-256={cur_out_sha[:16]}...)")

    args.output.write_bytes(out_bytes)
    manifest = {
        "release": RELEASE_TAG,
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "build": build_key,
        "build_label": cfg["label"],
        "detection_method": detection_method,
        "ignore_sha256_used": bool(args.ignore_sha256),
        "source": {
            "path": format_rel_path(args.input, out_dir),
            "sha256": in_sha,
            "size": len(in_bytes),
        },
        "target": {
            "path": format_rel_path(args.output, out_dir),
            "sha256": out_sha,
            "size": len(out_bytes),
        },
        "backups": backups_meta,
        "summary": {
            "total_patches": len(patches),
            "applied_count": applied_cnt,
            "already_patched_count": already_cnt,
        },
        "groups": {
            g: {
                "total": group_total[g],
                "applied": group_applied[g],
                "already_patched": group_already[g],
                "reason": GROUP_DOCS[g],
            }
            for g in GROUP_NAMES
        },
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[APPLY]  Gravado {args.output} ({len(out_bytes):,} bytes)")
    print(f"[APPLY]  Gravado {manifest_path}")
    print(f"\nConcluido! {args.output} atualizado para o marco {RELEASE_TAG} ({cfg['label']}).")


if __name__ == "__main__":
    main()