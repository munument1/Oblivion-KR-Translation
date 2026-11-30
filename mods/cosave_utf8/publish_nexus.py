"""Publish the verified standalone co-save fix to Nexus mod 56688."""

import hashlib
import json
import os
from pathlib import Path
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from xml.sax.saxutils import escape
import zipfile


MOD_ID = "433791753584"
NAME = "xOBSE Korean Filename Co-save Fix"
VERSION = "0.1"
ARCHIVE = Path("xOBSE_CosaveUtf8_0.1.zip")


def api(path, body=None):
    request = Request(
        "https://api.nexusmods.com/v3/" + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"apikey": os.environ["NEXUSMODS_API_KEY"],
                 "Content-Type": "application/json",
                 "User-Agent": "Oblivion-KR-Translation"},
    )
    try:
        with urlopen(request, timeout=60) as response:
            return json.load(response)["data"]
    except HTTPError as error:
        raise RuntimeError(f"Nexus {path} returned {error.code}: {error.read().decode()}") from None


def main():
    digest = hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()
    assert digest == Path(str(ARCHIVE) + ".sha256").read_text().split()[0]
    with zipfile.ZipFile(ARCHIVE) as archive:
        assert archive.testzip() is None
        validation = json.loads(archive.read("VALIDATION.json"))
        assert validation["full_restart_reload_tested"] is True
        assert hashlib.sha256(archive.read("OBSE/plugins/xOBSE_CosaveUtf8.dll")).hexdigest() == validation["sha256"]

    files = api(f"mods/{MOD_ID}/files")["mod_files"]
    matches = [file for file in files if file["name"] == NAME and file["is_active"]]
    # A rerun must inspect the existing upload instead of creating a duplicate.
    if matches:
        verified = api("games/oblivion/mod-file-versions/1000047452")
        assert len(matches) == 1 and verified["version"] == VERSION
        assert str(verified["file"]["id"]) == str(matches[0]["id"])
        assert verified["category"] == "optional"
        print(json.dumps({"verified_existing": verified}, ensure_ascii=False))
        return

    upload = api("uploads/multipart", {"filename": ARCHIVE.name,
                                      "size_bytes": str(ARCHIVE.stat().st_size)})
    parts = []
    with ARCHIVE.open("rb") as stream:
        for number, url in enumerate(upload["part_presigned_urls"], 1):
            request = Request(url, data=stream.read(int(upload["part_size_bytes"])), method="PUT")
            with urlopen(request, timeout=60) as response:
                parts.append((number, response.headers["ETag"].strip('"')))
        assert not stream.read(1)
    xml = "<CompleteMultipartUpload>" + "".join(
        f"<Part><PartNumber>{number}</PartNumber><ETag>{escape(etag)}</ETag></Part>"
        for number, etag in parts
    ) + "</CompleteMultipartUpload>"
    request = Request(upload["complete_presigned_url"], data=xml.encode(),
                      headers={"Content-Type": "application/xml"}, method="POST")
    with urlopen(request, timeout=60) as response:
        response.read()
    api(f"uploads/{upload['id']}/finalise", {})
    for _ in range(60):
        if api(f"uploads/{upload['id']}")["state"] == "available":
            break
        time.sleep(2)
    else:
        raise RuntimeError("Nexus upload processing timed out")

    result = api("mod-files", {
        "upload_id": upload["id"], "mod_id": MOD_ID, "name": NAME,
        "version": VERSION, "file_category": "optional",
        "primary_mod_manager_download": False, "allow_mod_manager_download": True,
        "show_requirements_pop_up": False, "update_mod_version": False,
        "description": "한글 파일명 .obse 교정. xOBSE 22.15·obCJK UTF8용. MO2 별도 설치. 재시작 후 검증 완료. AI 사용. 소스·설명은 ZIP 참조.",
    })
    assert result["name"] == NAME and result["file_category"] == "optional"
    verified = api(f"games/oblivion/mod-file-versions/{result['game_scoped_id']}")
    assert verified["name"] == NAME and verified["version"] == VERSION
    print(json.dumps({"file_id": result["id"], "game_scoped_id": result["game_scoped_id"],
                      "version": VERSION, "sha256": digest}))


if __name__ == "__main__":
    main()
