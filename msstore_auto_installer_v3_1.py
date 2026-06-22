import os
import re
import sys
import json
import tempfile
import subprocess
from urllib.parse import urlencode

import platform
import requests
from bs4 import BeautifulSoup
from packaging import version
from tqdm import tqdm

API_URL = "https://store.rg-adguard.net/api/GetFiles"

ARCH_TOKENS = {
    "x64": ["x64", "amd64"],
    "x86": ["x86"],
    "arm64": ["arm64"],
}


# -------------------- UI helpers --------------------

def print_header():
    print("=" * 70)
    print(" Microsoft Store Auto Installer - Phase 1")
    print("=" * 70)


def collect_system_info():
    machine = platform.machine().lower()
    arch_env = os.environ.get("PROCESSOR_ARCHITECTURE", "").lower()
    arch_wow = os.environ.get("PROCESSOR_ARCHITEW6432", "").lower()
    combo = " ".join([machine, arch_env, arch_wow])

    if "arm64" in combo:
        arch = "arm64"
    elif "64" in combo:
        arch = "x64"
    elif "86" in combo:
        arch = "x86"
    else:
        arch = "neutral"

    # Windows build (optional, informative)
    build = None
    try:
        ps = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion').CurrentBuild"
            ],
            capture_output=True,
            text=True,
            timeout=5
        )
        if ps.returncode == 0:
            build = ps.stdout.strip() or None
    except Exception:
        pass

    info = {
        "arch": arch,
        "machine_raw": machine,
        "env_arch": arch_env,
        "env_wow": arch_wow,
        "win_build": build,
    }

    print("[i] Detected system info:")
    print(json.dumps(info, indent=2))
    return info


# -------------------- rg-adguard interaction --------------------

def fetch_listing_by_product_id(product_id):
    print("\n[1/6] Fetching package listing from store.rg-adguard.net ...")

    data = {
        "type": "ProductId",
        "url": product_id.strip(),
        "ring": "Retail",
        "lang": "en-US",
    }

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Content-Type": "application/x-www-form-urlencoded",
    }

    resp = requests.post(API_URL, data=urlencode(data), headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.text


def is_exotic_target(filename_lower):
    bad_tokens = [
        "xbox",
        "hololens",
        "holographic",
        "server",
        "iot",
    ]
    return any(t in filename_lower for t in bad_tokens)


def matches_arch(filename_lower, target_arch):
    # Neutral packages are acceptable for all
    if "_neutral_" in filename_lower or ".neutral_" in filename_lower:
        return True

    tokens = ARCH_TOKENS.get(target_arch, [])
    for t in tokens:
        if f"_{t}_" in filename_lower or f".{t}_" in filename_lower:
            return True

    # If target is neutral, accept anything that is not obviously exotic
    if target_arch == "neutral" and not is_exotic_target(filename_lower):
        return True

    return False


def parse_packages(html, target_arch):
    print("[2/6] Parsing listing and selecting packages ...")

    soup = BeautifulSoup(html, "html.parser")
    candidates = []

    for a in soup.find_all("a", href=True):
        href = a["href"]
        lower = href.lower()

        if not any(ext in lower for ext in [".appx", ".appxbundle", ".msix", ".msixbundle"]):
            continue

        if is_exotic_target(lower):
            continue

        # Extract version if present
        m = re.search(r"_(\d+\.\d+\.\d+\.\d+)_", lower)
        ver = version.parse(m.group(1)) if m else version.parse("0.0.0.0")

        candidates.append(
            {
                "url": href,
                "lower": lower,
                "version": ver,
            }
        )

    if not candidates:
        raise RuntimeError("No appx or msix packages found in listing.")

    # Prefer bundle types first
    bundles = [c for c in candidates if ".msixbundle" in c["lower"] or ".appxbundle" in c["lower"]]
    if not bundles:
        bundles = [c for c in candidates if ".msix" in c["lower"] or ".appx" in c["lower"]]

    if not bundles:
        raise RuntimeError("No suitable installable bundles found.")

    # Filter by architecture, allow neutral
    arch_matched = [b for b in bundles if matches_arch(b["lower"], target_arch)]
    if not arch_matched:
        print("[!] No bundle matched architecture strictly, falling back to all bundles.")
        arch_matched = bundles

    # Pick latest by version
    main_bundle = max(arch_matched, key=lambda b: b["version"])

    # Dependencies: known frameworks, same arch or neutral
    dep_candidates = []
    for c in candidates:
        if c is main_bundle:
            continue
        if any(tag in c["lower"] for tag in [
            "vclibs",
            "ui.xaml",
            "uixaml",
            "windowsappsdk",
            "net.native",
            "runtime"
        ]):
            if matches_arch(c["lower"], target_arch):
                dep_candidates.append(c)

    # Deduplicate deps by url
    seen = set()
    deps = []
    for d in dep_candidates:
        if d["url"] not in seen:
            seen.add(d["url"])
            deps.append(d)

    print("[i] Selected main bundle:")
    print(f"    URL: {main_bundle['url']}")
    print(f"    Ver: {main_bundle['version']}")
    print("[i] Selected dependencies:")
    if deps:
        for d in deps:
            print(f"    - {d['url']}")
    else:
        print("    (none detected)")

    return main_bundle, deps


# -------------------- Download and install --------------------

def download_file(url, out_dir):
    local_name = url.split("/")[-1].split("?")[0]
    local_path = os.path.join(out_dir, local_name)

    print(f"\n[DL] {local_name}")
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        total = int(r.headers.get("Content-Length", 0))
        chunk_size = 1024 * 256

        with open(local_path, "wb") as f, tqdm(
            total=total if total > 0 else None,
            unit="B",
            unit_scale=True,
            desc="    Downloading",
            leave=True,
        ) as pbar:
            for chunk in r.iter_content(chunk_size=chunk_size):
                if not chunk:
                    continue
                f.write(chunk)
                if total > 0:
                    pbar.update(len(chunk))

    return local_path


def install_appx(path):
    print(f"[INST] Installing {os.path.basename(path)}")
    cmd = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy", "Bypass",
        f"Add-AppxPackage -Path '{path}'"
    ]
    completed = subprocess.run(cmd, capture_output=True, text=True)

    if completed.returncode != 0:
        print(f"[ERR] Install failed for {os.path.basename(path)}")
        if completed.stdout:
            print("Stdout:")
            print(completed.stdout)
        if completed.stderr:
            print("Stderr:")
            print(completed.stderr)
        raise RuntimeError(f"Add-AppxPackage failed for {path}")

    print(f"[OK ] Installed {os.path.basename(path)}")


# -------------------- Main flow --------------------

def main():
    print_header()

    # Product ID from arg or from input
    if len(sys.argv) >= 2:
        product_id = sys.argv[1].strip()
    else:
        product_id = input("Enter Microsoft Store Product ID: ").strip()

    if not product_id:
        print("[!] No Product ID provided. Abort.")
        sys.exit(1)

    sysinfo = collect_system_info()
    target_arch = sysinfo["arch"]

    try:
        html = fetch_listing_by_product_id(product_id)
    except Exception as e:
        print(f"[X] Failed to fetch listing: {e}")
        sys.exit(2)

    try:
        main_bundle, deps = parse_packages(html, target_arch)
    except Exception as e:
        print(f"[X] Failed to parse or select packages: {e}")
        sys.exit(3)

    with tempfile.TemporaryDirectory() as tmp:
        print(f"\n[3/6] Using temp directory: {tmp}")

        downloaded = []
        dep_paths = []

        # Download dependencies
        if deps:
            print("\n[4/6] Downloading dependencies ...")
            for d in deps:
                try:
                    p = download_file(d["url"], tmp)
                    dep_paths.append(p)
                    downloaded.append(p)
                except Exception as e:
                    print(f"[WARN] Failed to download dependency {d['url']}: {e}")

        # Download main bundle
        print("\n[5/6] Downloading main bundle ...")
        try:
            main_path = download_file(main_bundle["url"], tmp)
            downloaded.append(main_path)
        except Exception as e:
            print(f"[X] Failed to download main bundle: {e}")
            sys.exit(4)

        # Install sequence
        print("\n[6/6] Installing packages ...")
        overall_ok = True

        # Install dependencies first
        for dep in dep_paths:
            try:
                install_appx(dep)
            except Exception as e:
                overall_ok = False
                print(f"[WARN] Dependency install failed: {e}")

        # Then main bundle
        try:
            install_appx(main_path)
        except Exception as e:
            overall_ok = False
            print(f"[X] Main bundle install failed: {e}")

    print("\n" + "=" * 70)
    if overall_ok:
        print(" Result: COMPLETED (check output above for details)")
        exit_code = 0
    else:
        print(" Result: COMPLETED WITH ERRORS (see warnings above)")
        exit_code = 5
    print("=" * 70)

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
