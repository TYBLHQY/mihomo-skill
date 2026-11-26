"""Validate the shipped examples with mihomo. Requires Python 3 and PyYAML."""

import argparse
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path

import yaml


ASSETS = Path(__file__).resolve().parents[1] / "skills" / "mihomo" / "assets"


def check_config(binary, config, data):
    result = subprocess.run(
        [binary, "-t", "-d", str(data), "-f", str(config)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    # The core can log an error for a removed option and still exit successfully.
    if result.returncode or "level=error" in result.stdout:
        raise ValueError(result.stdout.rstrip())


def check_mrs(binary, provider, data):
    source = data / "download.mrs"
    decoded = data / "decoded.txt"
    with urllib.request.urlopen(provider["url"], timeout=40) as response:
        with source.open("wb") as target:
            shutil.copyfileobj(response, target)
    subprocess.run(
        [binary, "convert-ruleset", provider["behavior"], "mrs", source, decoded],
        check=True,
    )
    if not decoded.stat().st_size:
        raise ValueError(f"empty rule set: {provider['url']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mihomo", default="mihomo", help="path to the target core")
    parser.add_argument("--geo-dir", type=Path, help="reuse Geo data for the regional example")
    parser.add_argument("--check-mrs", action="store_true", help="download and decode MRS sources")
    args = parser.parse_args()
    configs = sorted(ASSETS.glob("*.yaml"))
    if not configs:
        raise SystemExit(f"No YAML templates found in {ASSETS}")
    subprocess.run([args.mihomo, "-v"], check=True)
    checked = set()
    with tempfile.TemporaryDirectory() as directory:
        data = Path(directory)
        if args.geo_dir:
            for name in ("GeoSite.dat", "geoip.metadb"):
                shutil.copyfile(args.geo_dir / name, data / name)
        for config in configs:
            try:
                check_config(args.mihomo, config, data)
                providers = yaml.safe_load(config.read_text(encoding="utf-8")).get("rule-providers", {})
                for name, provider in providers.items():
                    if provider.get("format") != "mrs":
                        continue
                    if provider["behavior"] not in ("domain", "ipcidr"):
                        raise ValueError(f"{name}: MRS requires domain or ipcidr behavior")
                    source = (provider.get("url"), provider["behavior"])
                    if args.check_mrs and provider["type"] == "http" and source not in checked:
                        check_mrs(args.mihomo, provider, data)
                        checked.add(source)
            except (OSError, ValueError, subprocess.CalledProcessError, yaml.YAMLError) as exc:
                raise SystemExit(f"{config.name}: {exc}") from exc
            print(f"OK {config.name}", flush=True)
    if args.check_mrs:
        print(f"Decoded {len(checked)} distinct MRS sources")


if __name__ == "__main__":
    main()
