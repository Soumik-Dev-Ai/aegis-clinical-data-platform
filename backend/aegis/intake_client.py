"""Interactive, loopback-only C1 client. The server owns every intake decision."""
import argparse
from getpass import getpass
from hashlib import sha256
from http.client import HTTPConnection, HTTPException
from http.cookies import SimpleCookie
import json
from pathlib import Path
from uuid import UUID, uuid4
import time

from .contracts import FILES, IntakeError, Limits
from .inspection import digest


def select_input(source: Path):
    if source.is_symlink():
        raise IntakeError("invalid_input")
    if source.is_file() and source.suffix.lower() == ".zip":
        files = {"archive.zip": source}
    elif source.is_dir():
        files = {}
        for path in source.iterdir():
            name = path.name.lower()
            if name not in FILES:
                continue
            if name in files or not path.is_file() or path.is_symlink():
                raise IntakeError("ambiguous_file")
            files[name] = path
        if files.keys() != FILES.keys():
            raise IntakeError("required_file_roles")
    else:
        raise IntakeError("invalid_input")
    sizes = {name: path.stat().st_size for name, path in files.items()}
    limits = Limits()
    if (sum(sizes.values()) > limits.total or min(sizes.values()) < 1 or
            any(size > limits.member for name, size in sizes.items() if name in FILES)):
        raise IntakeError("transfer_size")
    return files, {name: {"size": sizes[name], "sha256": digest(path)} for name, path in files.items()}


class LocalAPI:
    """Send only to the explicit loopback port. Never follow redirects or use proxy settings."""

    def __init__(self, port):
        self.port = port
        self.cookies = {}

    def call(self, method, path, data=None, **headers):
        request_headers = {"Host": f"127.0.0.1:{self.port}", **headers}
        request_headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
        if method != "GET":
            request_headers["X-CSRFToken"] = self.cookies.get("csrftoken", "")
        if isinstance(data, bytes):
            request_headers["Content-Type"] = "application/octet-stream"
        elif data is not None:
            request_headers["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
        connection = HTTPConnection("127.0.0.1", self.port, timeout=90)
        try:
            connection.request(method, "/api/v1" + path, body=data, headers=request_headers)
            response = connection.getresponse()
            for cookie in response.headers.get_all("Set-Cookie", []):
                for name, morsel in SimpleCookie(cookie).items():
                    if name in {"csrftoken", "sessionid"}:
                        self.cookies[name] = morsel.value
            if response.getheader("Content-Type", "").split(";")[0] != "application/json":
                raise IntakeError(f"http_{response.status}")
            result = json.loads(response.read(1_048_576))
            if response.status >= 300:
                raise IntakeError(result.get("error", f"http_{response.status}"))
            return result
        finally:
            connection.close()


def authenticate(api, email, register):
    api.call("GET", "/session")
    if register:
        api.call("POST", "/auth/signup", {"email": email})
        token = getpass("Email verification code: ")
        password = getpass("New password: ")
        api.call("POST", "/auth/verify", {"token": token, "password": password})
    else:
        password = getpass("Password: ")
    api.call("POST", "/auth/login", {"email": email, "password": password})
    session = api.call("GET", "/session")
    if not session["user"]["factor_enrolled"]:
        setup = api.call("POST", "/auth/mfa/setup", {"password": password})
        from urllib.parse import parse_qs, urlsplit
        secret = parse_qs(urlsplit(setup["provisioning_uri"]).query)["secret"][0]
        print("Add this key to your authenticator privately. Keep it out of recordings.")
        print(secret)
    code = getpass("Authenticator code or single-use recovery code: ")
    action = "confirm" if len(code) == 6 else "recovery"
    proof = api.call("POST", "/auth/mfa/" + action, {"code": code})
    if "recovery_codes" in proof:
        print("Store these single-use recovery codes privately. They are displayed once.")
        print("\n".join(proof["recovery_codes"]))


def transfer(api, base, data, files, key):
    reservation = api.call("POST", base + "/uploads", data, **{"Idempotency-Key": key})
    job_id = str(UUID(reservation["id"]))
    path = f"{base}/uploads/{job_id}"
    print(f"Import {job_id}")
    state = api.call("GET", path)
    if state["status"] != "uploading":
        return job_id, state
    receipts = {(part["role"], part["number"]): part["digest"] for part in state["receipts"]}
    for role, source in files.items():
        with source.open("rb") as stream:
            number = 0
            while block := stream.read(reservation["part_bytes"]):
                number += 1
                checksum = sha256(block).hexdigest()
                if receipts.get((role, number)) == checksum:
                    continue
                auth = api.call("POST", path + "/parts/authorize",
                                {"role": role, "number": number, "sha256": checksum})
                api.call("PUT", path + "/parts", block,
                         **{"Upload-Authorization": auth["authorization"]})
    return job_id, api.call("POST", path + "/complete", {})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Synthetic CSV folder or one ZIP")
    parser.add_argument("--synthetic", action="store_true", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--purpose", required=True)
    parser.add_argument("--profile", choices=["coherent_csv", "explicit_systems"], default="explicit_systems")
    parser.add_argument("--workspace", type=UUID, help="Defaults to the personal workspace")
    parser.add_argument("--dataset", type=UUID, help="Add a version to an authorized existing dataset")
    parser.add_argument("--request-id", type=UUID, default=uuid4(), help="Repeat with identical inputs to resume")
    parser.add_argument("--register", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--wait", type=int, default=0, help="Maximum polling time in seconds")
    args = parser.parse_args()
    api = LocalAPI(args.port)
    try:
        files, manifest = select_input(args.input)
        authenticate(api, input("Email: ").strip(), args.register)
        workspaces = api.call("GET", "/workspaces")["items"]
        selected = next((w for w in workspaces if (
            str(args.workspace) == w["workspace_id"] if args.workspace else w["workspace__personal"]
        )), None)
        if not selected:
            raise IntakeError("workspace_unavailable")
        base = f"/workspaces/{UUID(selected['workspace_id'])}"
        data = {"name": args.name, "files": manifest, "source": args.source, "purpose": args.purpose,
                "synthetic": True, "profile": args.profile}
        if args.dataset:
            data["dataset_id"] = str(args.dataset)
        print(f"Resume with --request-id {args.request_id}")
        job_id, state = transfer(api, base, data, files, str(args.request_id))
        deadline = time.monotonic() + args.wait
        while state["status"] in ("queued", "inspecting", "processing") and time.monotonic() < deadline:
            time.sleep(2)
            state = api.call("GET", f"{base}/uploads/{job_id}")
        print(state["status"], state.get("reason", ""))
        if state["status"] in ("candidate", "review_required", "baseline"):
            quality = api.call("GET", f"{base}/runs/{job_id}/quality")["quality"]
            print(json.dumps({"files": quality["files"], "review": quality["review"]}, indent=2))
        return 0 if state["status"] in ("candidate", "baseline") else 2
    except IntakeError as exc:
        parser.exit(1, f"Intake stopped ({exc.reason}).\n")
    except (OSError, HTTPException, ValueError, KeyError, EOFError):
        parser.exit(1, "Check the selected input and the local intake service.\n")
    finally:
        if api.cookies.get("sessionid"):
            try:
                api.call("POST", "/auth/logout", {})
            except (OSError, HTTPException, ValueError, IntakeError):
                pass


if __name__ == "__main__":
    raise SystemExit(main())
