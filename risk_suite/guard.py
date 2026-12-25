"""Compare the existing project files against a create-only local manifest."""

import hashlib, json, os
from . import config as cfg


def scan():
    result = {}
    for folder, dirs, files in os.walk(cfg.ROOT):
        dirs[:] = [
            name
            for name in dirs
            if (not name.startswith(".") or name == ".github")
            and name
            not in {
                "__pycache__",
                "node_modules",
                "risk_suite",
                "outputs",
                "models",
                "recovery",
                "raw",
                "processed",
            }
        ]
        for name in files:
            file = cfg.ROOT.joinpath(folder, name)
            if file.is_symlink() or not file.is_file():
                continue
            relative = file.relative_to(cfg.ROOT)
            if file.suffix.lower() in {
                ".py",
                ".ipynb",
                ".txt",
                ".jsonl",
                ".md",
                ".toml",
                ".yaml",
                ".yml",
                ".js",
                ".css",
                ".html",
                ".sql",
                ".ps1",
                ".cmd",
                ".bat",
                ".ini",
                ".cfg",
                ".sh",
            } or file.name in {"Dockerfile", ".gitignore", ".dockerignore"}:
                result[relative.as_posix()] = hashlib.sha256(
                    file.read_bytes()
                ).hexdigest()
    return result


def check(create=False):
    path = cfg.STATE / "before.json"
    if create:
        if path.exists():
            print("Keeping the existing baseline.")
        else:
            found = scan()
            if not found:
                raise SystemExit(
                    "No project source found. Check where you placed risk_suite."
                )
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf8") as f:
                json.dump(found, f, indent=2)
            print("Recorded existing source files:", len(found))
            return
    if not path.exists():
        raise SystemExit("Create the baseline first with python -m risk_suite before")
    old = json.loads(path.read_text(encoding="utf8"))
    now = scan()
    differences = [key for key, val in old.items() if now.get(key) != val]
    print(
        "Original files:",
        len(old),
        "| Changed or missing:",
        len(differences),
        "| Added:",
        len(set(now) - set(old)),
    )
    if differences:
        print(*differences, sep="\n")
        raise SystemExit(1)


def backup():
    """Save project sources and the four rolling reports. Do not read .env or model weights."""
    from uuid import uuid4
    from zipfile import ZipFile, ZIP_DEFLATED

    cfg.STATE.mkdir(parents=True, exist_ok=True)
    path = cfg.STATE / ("private-backup-" + uuid4().hex[:12] + ".zip")
    originals = scan()
    if not originals:
        raise SystemExit("Check your project root.")
    with ZipFile(path, "x", compression=ZIP_DEFLATED) as out:
        for name in originals:
            out.write(cfg.ROOT / name, name)
        for name in (
            "infosys_analysis.json",
            "apple_analysis.json",
            "india_rag.json",
            "us_rag.json",
        ):
            src = cfg.OUT / name
            if src.is_file() and not src.is_symlink():
                out.write(src, "outputs/" + name)
    with ZipFile(path) as out:
        if out.testzip() is not None:
            raise SystemExit("Backup check failed.")
    print("Keep private. Backup:", path)
