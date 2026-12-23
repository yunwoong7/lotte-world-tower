"""Get the films and Blender files from the release, and check the Astra 6.2 files.

python3 scripts/versions.py download   # needs the GitHub CLI, signed in
python3 scripts/versions.py verify
"""
import argparse
import hashlib
import subprocess
from pathlib import Path


VERSIONS = Path(__file__).resolve().parents[1] / "versions"
BASE = VERSIONS / "astra-6.2"
REPOSITORY, RELEASE = "yunwoong7/lotte-world-tower", "v1.0"
# Too large for git. GitHub changes spaces and Korean letters in the names of release files,
# so each one has another name there.
RELEASED = {
    "lotte-world-tower-astra-6.2-4k.mp4": "astra-6.2/film/Seoul 555 - 4K.mp4",
    "lotte-world-tower-astra-6.2-1080p.mp4": "astra-6.2/film/Seoul 555 - 1080p.mp4",
    "lotte-world-tower-astra-6.2.blend": "astra-6.2/Seoul 555.blend",
    "lotte-world-tower-astra-6.3-4k.mp4": "astra-6.3/film/Jamsil - 4K.mp4",
    "lotte-world-tower-astra-6.3-1080p.mp4": "astra-6.3/film/Jamsil - 1080p.mp4",
    "lotte-world-tower-astra-6.3.blend": "astra-6.3/Jamsil.blend",
    "lotte-world-tower-opus-5.6-4k.mp4": "opus-5.6/film/한 층씩 - 4K.mp4",
    "lotte-world-tower-opus-5.6-1080p.mp4": "opus-5.6/film/한 층씩 - 1080p.mp4",
    "lotte-world-tower-opus-5.6-4k-no-captions.mp4": "opus-5.6/film/한 층씩 - 4K (자막 없음).mp4",
}


def download():
    for asset, name in RELEASED.items():
        path = VERSIONS / name
        if path.is_file():
            continue
        print(f"versions/{name}", flush=True)
        part = path.with_name(path.name + ".part")
        subprocess.run(["gh", "release", "download", RELEASE, "--repo", REPOSITORY,
                        "--pattern", asset, "--output", str(part), "--clobber"], check=True)
        part.replace(path)
    print(f"All {len(RELEASED)} release files are in place.")


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify():
    entries = (BASE / "baseline.sha256").read_text(encoding="utf-8").splitlines()
    if not entries:
        raise ValueError(f"Empty list of files: {BASE / 'baseline.sha256'}")
    wrong, absent = [], []
    for line in entries:
        expected, name = line.split("  ", 1)
        path = BASE / name
        if not path.is_file():
            (absent if f"{BASE.name}/{name}" in RELEASED.values() else wrong).append(name)
        elif sha256(path) != expected:
            wrong.append(name)
    if wrong:
        raise ValueError("Missing or changed 6.2 files:\n" + "\n".join(wrong))
    print(f"Verified {len(entries) - len(absent)} Astra 6.2 files.")
    if absent:
        print("Not in this folder yet, get them with the download command:\n" + "\n".join(absent))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("command", choices=("download", "verify"))
    command = cli.parse_args().command
    try:
        download() if command == "download" else verify()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        cli.exit(1, f"{error}\n")
