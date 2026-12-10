"""Fail-closed admission of a separately signed native Docker qualification.

The two signatures have different jobs. The builder signs the BuildKit statement
that was exported with the original image. The evidence producer signs the
reviewed archive, source, test and scan inventory. A later signature over an
imported image alone cannot supply the missing builder statement.
"""
import hashlib
import gzip
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path("build/release/docker-local-evidence")
SIGNERS = Path("build/release/docker-local-allowed-signers")
HEX = re.compile(r"sha256:[0-9a-f]{64}\Z")
SHA = re.compile(r"[0-9a-f]{40}\Z")
CASES = {
    "python-tests": "candidate-unittest.log",
    "javascript-tests": "javascript-tests.log",
    "runtime-smoke": "docker-smoke-candidate.log",
    "onvif": "docker-onvif-recheck.log",
    "security-scan": "trivy-scan.json",
    "go-vulnerability-scan": "govulncheck-results.json",
    "truenas-upgrade": "truenas-upgrade-matrix.log",
    "truenas-udp": "truenas-udp.log",
    "truenas-preservation": "truenas-preservation.log",
}
REQUIRED = set(CASES.values()) | {
    "source.tar", "docker-build.log", "docker-image-inspect.json",
    "shipped-components.log", "candidate-identity.json", "build-provenance.json",
    "build-provenance.json.sig", "go2rtc.buildinfo", "plainnvr-tapoctl.buildinfo",
    "final-python-runtime.log", "ffmpeg-buildconf.log",
    "truenas-qualified.json",
    "go2rtc.govulncheck.log", "go2rtc.govulncheck.exit",
    "plainnvr-tapoctl.govulncheck.log", "plainnvr-tapoctl.govulncheck.exit",
}
SHIPPED = {
    "usr/local/bin/go2rtc", "usr/local/bin/plainnvr-tapoctl",
    "usr/local/bin/ffmpeg", "usr/local/bin/ffprobe",
    "usr/local/bin/python3.14", "usr/local/lib/libpython3.14.so.1.0",
    "usr/local/lib/python3.14/lib-dynload/pyexpat.cpython-314-x86_64-linux-musl.so",
    "usr/local/lib/plainnvr-expat/libexpat.so.1.14.0",
}
BUILDER_ID = "plainnvr-native-linux-amd64"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def hash_bytes(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def hash_file(path):
    with path.open("rb") as stream:
        return "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()


def verify_signature(data, signature, principal, namespace, signers=SIGNERS):
    require(signers.is_file() and not signers.is_symlink() and signers.stat().st_size > 0,
            "A protected Docker evidence key has not been registered")
    require(len(data) < 65536 and len(signature) < 4096, "Oversized signed evidence")
    with TemporaryDirectory() as folder:
        path = Path(folder) / "signature"
        path.write_bytes(signature)
        subprocess.run(["ssh-keygen", "-Y", "verify", "-f", str(signers),
                        "-I", principal, "-n", namespace, "-s", str(path)],
                       input=data, check=True, stdout=subprocess.DEVNULL)


def identity(env, root=ROOT, signers=SIGNERS, now=None):
    manifest = env["MANIFEST_DIGEST"]
    source = env["SOURCE"]
    require(HEX.fullmatch(manifest) and SHA.fullmatch(source), "Invalid local source or manifest")
    stem = manifest[7:]
    record_path = root / f"{stem}.json"
    signature_path = root / f"{stem}.json.sig"
    review_path = root / f"{stem}.review.json"
    for path in (record_path, signature_path, review_path):
        require(path.is_file() and not path.is_symlink(), f"Missing protected local evidence: {path.name}")
    raw, signature = record_path.read_bytes(), signature_path.read_bytes()
    require(hash_bytes(raw) == env["LOCAL_ATTESTATION_DIGEST"], "Approved attestation digest differs")
    verify_signature(raw, signature, "plainnvr-docker-evidence", "plainnvr-docker-qualification", signers)
    record = json.loads(raw)
    require(record.get("schema") == 1 and record.get("repository") == env["GITHUB_REPOSITORY"]
            and record.get("builder_id") == BUILDER_ID and record.get("source_commit") == source
            and record.get("version") == env["VERSION"]
            and record.get("manifest_digest") == manifest
            and record.get("archive_sha256") == env["ARCHIVE_DIGEST"],
            "Signed local evidence identifies different release bytes or source")
    for field in ("config_digest", "source_tar_sha256", "dockerfile_sha256",
                  "build_provenance_sha256", "evidence_zip_sha256"):
        require(HEX.fullmatch(record.get(field, "")), f"Missing signed {field}")
    require(isinstance(record.get("layer_digests"), list) and record["layer_digests"]
            and all(HEX.fullmatch(d) for d in record["layer_digests"]), "Missing signed OCI layer inventory")
    shipped = record.get("shipped_sha256", {})
    require(isinstance(shipped, dict) and SHIPPED <= shipped.keys()
            and all(re.fullmatch(r"[A-Za-z0-9_./+-]+", name) and ".." not in name.split("/")
                    and HEX.fullmatch(value) for name, value in shipped.items()),
            "Missing signed shipped dependency hashes")
    require(set(record.get("base_image_digests", {})) == {
                "docker.io/library/python:3.14.11-alpine3.24",
                "docker.io/library/golang:1.27.5-alpine3.24",
                "docker.io/library/alpine:3.24"},
            "Missing exact signed base-image materials")
    files = record.get("evidence", {})
    require(isinstance(files, dict) and REQUIRED <= files.keys()
            and all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", n) and HEX.fullmatch(d)
                    for n, d in files.items()), "Incomplete signed raw evidence inventory")
    cases = record.get("cases", {})
    require(cases.keys() == CASES.keys() and all(cases.get(k) == {"result": "pass", "evidence": v}
                                                      for k, v in CASES.items()),
            "Incomplete signed qualification matrix")
    review = json.loads(review_path.read_bytes())
    now = now or datetime.now(timezone.utc)
    reviewed = datetime.fromisoformat(review["reviewed_at"])
    finished = datetime.fromisoformat(record["finished_at"])
    require(review.get("reviewer") == env["GITHUB_REPOSITORY_OWNER"]
            and review.get("decision") == "accept-local-qualification"
            and review.get("attestation_sha256") == hash_bytes(raw)
            and review.get("signature_sha256") == hash_bytes(signature)
            and review.get("repository") == env["GITHUB_REPOSITORY"]
            and review.get("source_commit") == source
            and review.get("manifest_digest") == manifest
            and reviewed.utcoffset() is not None and finished.utcoffset() is not None
            and finished <= reviewed <= now and now - reviewed <= timedelta(days=7),
            "Local evidence review is stale, unapproved or refers to other bytes")
    return record


def read_evidence(path, record):
    require(hash_file(path) == record["evidence_zip_sha256"], "Private evidence ZIP digest mismatch")
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        require(len(infos) == len(record["evidence"]) and not any(i.is_dir() for i in infos)
                and {i.filename for i in infos} == set(record["evidence"]),
                "Private evidence ZIP has missing, duplicate or unexpected members")
        evidence = {}
        for info in infos:
            require(info.file_size <= 128 * 1024 * 1024, "Oversized local evidence member")
            data = archive.read(info)
            require(hash_bytes(data) == record["evidence"][info.filename],
                    f"Changed local evidence member: {info.filename}")
            evidence[info.filename] = data
    return evidence


def blob(archive, descriptor):
    sha = descriptor["digest"]
    require(HEX.fullmatch(sha), "Invalid OCI descriptor")
    name = f"blobs/sha256/{sha[7:]}"
    member = archive.getmember(name)
    require(member.isfile() and member.size == descriptor["size"], "OCI member size differs")
    raw = archive.extractfile(member).read()
    require(hash_bytes(raw) == sha, f"OCI blob digest mismatch: {sha}")
    return raw


def verify_original_oci(path, record, evidence, signers=SIGNERS):
    require(hash_file(path) == record["archive_sha256"], "Original OCI archive digest mismatch")
    with tarfile.open(path, "r:") as archive:
        index = json.load(archive.extractfile("index.json"))
        outer = index["manifests"]
        require(len(outer) == 1, "Unexpected OCI top-level index")
        index2 = json.loads(blob(archive, outer[0]))
        manifests = index2["manifests"]
        image = [d for d in manifests if d.get("platform") == {"architecture": "amd64", "os": "linux"}]
        attest = [d for d in manifests if d.get("annotations", {}).get("vnd.docker.reference.type") == "attestation-manifest"]
        require(len(image) == len(attest) == 1 and image[0]["digest"] == record["manifest_digest"]
                and attest[0]["annotations"].get("vnd.docker.reference.digest") == image[0]["digest"],
                "Original image and build attestation are not bound to the approved manifest")
        manifest = json.loads(blob(archive, image[0]))
        require(manifest["config"]["digest"] == record["config_digest"]
                and [d["digest"] for d in manifest["layers"]] == record["layer_digests"],
                "OCI config or layers differ from the signed inventory")
        config = json.loads(blob(archive, manifest["config"]))
        require((config.get("os"), config.get("architecture")) == ("linux", "amd64")
                and config["config"]["Labels"].get("org.opencontainers.image.revision") == record["source_commit"],
                "OCI config has a different platform or source label")
        found = {}
        diff_ids = []
        for layer in manifest["layers"]:
            raw = blob(archive, layer)
            diff_ids.append(hash_bytes(gzip.decompress(raw)))
            with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as files:
                for member in files:
                    name = member.name.removeprefix("./").lstrip("/")
                    if Path(name).name.startswith(".wh."):
                        parent, marker = Path(name).parent.as_posix(), Path(name).name
                        prefix = "" if parent == "." else parent + "/"
                        if marker == ".wh..wh..opq":
                            found = {key: value for key, value in found.items()
                                     if not key.startswith(prefix)}
                        else:
                            found.pop(prefix + marker[4:], None)
                    if name in record["shipped_sha256"]:
                        require(member.isfile(), f"Expected a regular shipped file: {name}")
                        found[name] = hash_bytes(files.extractfile(member).read())
        require(config["rootfs"]["diff_ids"] == diff_ids, "OCI layer contents do not match config diff IDs")
        require(found.keys() == record["shipped_sha256"].keys()
                and all(found[name] == expected for name, expected in record["shipped_sha256"].items()),
                "Shipped dependency bytes differ from the signed inventory")
        attestation_manifest = json.loads(blob(archive, attest[0]))
        require(len(attestation_manifest["layers"]) == 1, "Ambiguous OCI build provenance")
        statement = blob(archive, attestation_manifest["layers"][0])
        require(hash_bytes(statement) == record["build_provenance_sha256"]
                and statement == evidence["build-provenance.json"],
                "Original BuildKit provenance differs from signed evidence")
    verify_signature(statement, evidence["build-provenance.json.sig"],
                     "plainnvr-docker-builder", "plainnvr-docker-build", signers)
    provenance = json.loads(statement)
    predicate = provenance["predicate"]
    build = predicate["buildDefinition"]
    details = predicate["runDetails"]
    materials = build["resolvedDependencies"]
    complete = details["metadata"]["buildkit_completeness"]
    require(provenance.get("predicateType") == "https://slsa.dev/provenance/v1"
            and any(s.get("digest", {}).get("sha256") == record["manifest_digest"][7:]
                    for s in provenance["subject"])
            and details["builder"].get("id") == record["builder_id"]
            and record["builder_id"]
            and complete.get("request") is True and complete.get("resolvedDependencies") is True,
            "BuildKit provenance lacks a trusted builder, complete request or complete dependencies")
    require(any(m.get("digest", {}).get("gitCommit") == record["source_commit"]
                for m in materials), "BuildKit provenance does not bind the exact Git source")
    require({m.get("digest", {}).get("sha256") for m in materials} >=
            {d[7:] for d in record["base_image_digests"].values()},
            "BuildKit materials do not include every signed base image")
    require(build["externalParameters"]["configSource"]["path"] == "Dockerfile",
            "BuildKit used another build definition")
    require(datetime.fromisoformat(details["metadata"]["finishedOn"]) ==
            datetime.fromisoformat(record["finished_at"]),
            "BuildKit completion time differs from signed build record")


def verify_private(env, image_path, evidence_path, root=ROOT, signers=SIGNERS):
    record = identity(env, root, signers)
    evidence = read_evidence(evidence_path, record)
    require(hash_bytes(evidence["source.tar"]) == record["source_tar_sha256"], "Source archive mismatch")
    source = subprocess.check_output(["git", "archive", "--format=tar", record["source_commit"]])
    require(source == evidence["source.tar"], "Original build source differs from protected Git commit")
    with tarfile.open(fileobj=io.BytesIO(source)) as source_archive:
        dockerfile = source_archive.extractfile("Dockerfile").read()
    require(hash_bytes(dockerfile) == record["dockerfile_sha256"], "Dockerfile differs from signed input")
    require(all(HEX.fullmatch(v) for v in record["base_image_digests"].values()), "Invalid base image pins")
    for image, pin in record["base_image_digests"].items():
        short = image.removeprefix("docker.io/library/")
        require(short.encode() in dockerfile, f"Dockerfile lacks signed base reference: {image}")
        if image != "docker.io/library/alpine:3.24":
            require(f"{short}@{pin}".encode() in dockerfile, f"Dockerfile lacks signed base pin: {image}")
    require(record["manifest_digest"].encode() in evidence["docker-build.log"],
            "Build transcript does not record the approved manifest")
    candidate = json.loads(evidence["candidate-identity.json"])
    require(candidate == {"platform": "linux/amd64", "source_commit": record["source_commit"],
                          "manifest": record["manifest_digest"], "config": record["config_digest"]},
            "Original candidate identity report differs")
    runtime = [json.loads(line) for line in evidence["final-python-runtime.log"].decode().splitlines()
               if line.startswith("{") and "loaded_libexpat_sha256" in line]
    require(len(runtime) == 1 and runtime[0]["loaded_libexpat_sha256"] ==
            record["shipped_sha256"]["usr/local/lib/plainnvr-expat/libexpat.so.1.14.0"][7:]
            and runtime[0]["loaded_libpython_sha256"] ==
            record["shipped_sha256"]["usr/local/lib/libpython3.14.so.1.0"][7:]
            and runtime[0]["pyexpat_sha256"] == record["shipped_sha256"][
                "usr/local/lib/python3.14/lib-dynload/pyexpat.cpython-314-x86_64-linux-musl.so"][7:],
            "Runtime Python or Expat library differs from shipped bytes")
    require(all(b"go1.27.5" in evidence[name] for name in
                ("go2rtc.buildinfo", "plainnvr-tapoctl.buildinfo")),
            "Shipped Go build inventories lack the approved toolchain")
    scan = json.loads(evidence["trivy-scan.json"])
    require(scan.get("Metadata") and scan.get("Results")
            and all(not r.get("Vulnerabilities") for r in scan["Results"]),
            "Signed vulnerability scan is incomplete or has findings")
    govuln = json.loads(evidence["govulncheck-results.json"])
    require(govuln == {"go2rtc": {"sha256": record["shipped_sha256"]["usr/local/bin/go2rtc"],
                                    "exit": 0, "findings": []},
                          "tapoctl": {"sha256": record["shipped_sha256"]["usr/local/bin/plainnvr-tapoctl"],
                                      "exit": 0, "findings": []}},
            "Go binary vulnerability results differ from shipped binaries")
    for name in ("go2rtc", "plainnvr-tapoctl"):
        require(evidence[f"{name}.govulncheck.exit"].strip() == b"0"
                and b"No vulnerabilities found." in evidence[f"{name}.govulncheck.log"]
                and b"go1.27.5" in evidence[f"{name}.govulncheck.log"],
                f"Raw Go binary scan is incomplete: {name}")
    truenas = json.loads(evidence["truenas-qualified.json"])
    require(truenas.get("result") == "pass"
            and truenas.get("manifest_digest") == record["manifest_digest"]
            and truenas.get("source_commit") == record["source_commit"]
            and truenas.get("upgrade_log_sha256") == record["evidence"]["truenas-upgrade-matrix.log"]
            and truenas.get("udp_log_sha256") == record["evidence"]["truenas-udp.log"]
            and truenas.get("preservation_log_sha256") == record["evidence"]["truenas-preservation.log"],
            "TrueNAS qualification record lacks exact image or raw-log binding")
    verify_original_oci(image_path, record, evidence, signers)
    return record


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["verify"]:
            identity(os.environ)
        elif sys.argv[1:2] == ["verify-private"] and len(sys.argv) == 4:
            verify_private(os.environ, Path(sys.argv[2]), Path(sys.argv[3]))
        else:
            raise ValueError("Expected verify or verify-private IMAGE EVIDENCE")
    except (ValueError, KeyError, OSError, TypeError, tarfile.TarError, zipfile.BadZipFile,
            subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Local Docker qualification rejected: {exc}") from exc
