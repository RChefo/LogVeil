"""Submit verified .crate bytes via Cargo's registry API, without repackaging."""

import argparse
import json
import os
import struct
import tarfile
import time
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

from registry import CRATES, REPO, digest, inventory, require, validate

API = "https://crates.io/api/v1/"
HEADERS = {"User-Agent": f"LogVeil publisher (https://github.com/{REPO})"}


def encode(data):
    return struct.pack("<I", len(data)) + data


def request_body(file):
    with tarfile.open(file) as archive:
        manifest = tomllib.load(archive.extractfile(f"{file.stem}/Cargo.toml"))
    package = manifest["package"]
    require(not ({"target", "build-dependencies", "patch"} & manifest.keys())
            and not package.get("readme"), "supported crate manifest")
    deps = []
    for key, kind in (("dependencies", "normal"), ("dev-dependencies", "dev")):
        for name, dep in manifest.get(key, {}).items():
            require(dep.keys() <= {"features", "version", "default-features", "optional"},
                    "supported dependency metadata")
            deps.append(dict(name=name, kind=kind, version_req=dep["version"],
                             features=dep.get("features", []), optional=dep.get("optional", False),
                             default_features=dep.get("default-features", True),
                             target=None, registry=None, explicit_name_in_toml=None))
    meta = dict(name=package["name"], vers=package["version"], deps=deps,
                features=manifest.get("features", {}), authors=package.get("authors", []),
                description=package["description"], documentation=package.get("documentation"),
                homepage=package.get("homepage"), readme=None, readme_file=None,
                keywords=package.get("keywords", []), categories=package.get("categories", []),
                license=package["license"], license_file=None, repository=package["repository"],
                badges={}, links=None, rust_version=package["rust-version"])
    return encode(json.dumps(meta).encode()) + encode(file.read_bytes())


def api(path, token=None, body=None):
    headers = HEADERS.copy()
    if token:
        headers["Authorization"] = token
    if body:
        headers["Content-Type"] = "application/octet-stream"
    req = urllib.request.Request(API + path, data=body, headers=headers,
                                 method="PUT" if body else "GET")
    client = urllib.request.build_opener(NoRedirect)
    try:
        with client.open(req, timeout=60) as response:
            data = json.load(response)
            require(not data.get("errors"), "registry response")
            return data
    except urllib.error.HTTPError as error:
        if not token and error.code == 404:
            return None
        raise RuntimeError(f"crates.io returned HTTP {error.code}") from None


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def upload(files, token, first):
    require(token, "Cargo authentication")
    if first:
        require(api("me", token)["user"]["login"] == "RChefo", "initial owner")
    for name, file in zip(CRATES, files, strict=True):
        owners = api(f"crates/{name}/owners")
        if owners is None:
            require(first, "initial publication requires owner credentials")
        else:
            require(any(u["login"] == "RChefo" for u in owners["users"]), "crate owner")
        version = file.stem.removeprefix(name + "-")
        route = f"crates/{name}/{version}"
        existing = api(route) if owners else None
        if not existing:
            api("crates/new", token, request_body(file))
            for _ in range(24):
                time.sleep(5)
                existing = api(route)
                if existing:
                    break
        require(existing and existing["version"]["checksum"] == digest(file.read_bytes())
                and not existing["version"]["yanked"], "published version checksum")
        print("Verified", file.name, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("tag")
    parser.add_argument("revision")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--publish", action="store_true")
    action.add_argument("--first", action="store_true")
    args = parser.parse_args()
    groups = inventory(args.tag, args.revision)
    root = Path("verified")
    validate(root, args.tag, args.revision, groups)
    files = [root / name for name in groups["crates"]]
    for file in files:
        request_body(file)
    if args.publish or args.first:
        upload(files, os.environ.get("CARGO_REGISTRY_TOKEN"), args.first)
