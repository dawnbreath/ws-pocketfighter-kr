"""Read only exact, checksum-matched input names via an authenticated Drive client."""
from pathlib import Path
import hashlib
import zipfile

ORIGINAL = "b47c8692ed9ab0c1ee598ae32126d30daef7f8bc8948c33d6919dd4c7505905e"
T57_BACKUP = "5391bb35d74ccac7c54bc5d9ddf8d742f96c104d9130dcfd5591acda9e790e51"

SATURN = "0d371c7fff54cdf7b704531cca0091e826ace335c2fe8e1d76a3d0e1033fd03f"


def fetch_exact(service, downloader, root: Path, name, digest):
    # Keep filenames, credentials and downloaded data out of the checkout.
    page = None
    while True:
        response = service.files().list(
            q="trashed = false and name = '" + name.replace("'", "\\'") + "'",
            fields="nextPageToken,files(id,sha256Checksum)", pageToken=page,
            supportsAllDrives=True, includeItemsFromAllDrives=True,
        ).execute()
        for item in response.get("files", ()):
            if item.get("sha256Checksum") != digest:
                continue
            request = service.files().get_media(fileId=item["id"], supportsAllDrives=True)
            dest = root / name
            stream = dest.open("xb")
            try:
                with stream:
                    reader = downloader(stream, request, chunksize=8 * 1024**2)
                    done = False
                    while not done:
                        _, done = reader.next_chunk(num_retries=2)
                with dest.open("rb") as stream:
                    actual = hashlib.file_digest(stream, "sha256").hexdigest()
                if actual != digest:
                    raise ValueError("Drive download did not match its checksum")
                return dest
            except BaseException:
                dest.unlink(missing_ok=True)
                raise
        page = response.get("nextPageToken")
        if not page:
            return None



def original_from_backup(path: Path, root: Path):
    """Read only ROM-sized WS entries. Never extract archive paths or saves."""
    with zipfile.ZipFile(path) as archive:
        for entry in archive.infolist():
            if entry.file_size != 2**21 or not entry.filename.lower().endswith(".ws"):
                continue
            with archive.open(entry) as stream:
                data = stream.read(2**21 + 1)
            if hashlib.sha256(data).hexdigest() == ORIGINAL:
                dest = root / "verified-original.ws"
                with dest.open("xb") as stream:
                    stream.write(data)
                return dest
    return None
