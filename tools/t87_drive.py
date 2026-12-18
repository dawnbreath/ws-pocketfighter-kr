"""Read only exact, checksum-matched input names via an authenticated Drive client."""
from pathlib import Path
import hashlib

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
            with dest.open("xb") as stream:
                reader = downloader(stream, request, chunksize=8 * 1024**2)
                done = False
                while not done:
                    _, done = reader.next_chunk(num_retries=2)
            with dest.open("rb") as stream:
                actual = hashlib.file_digest(stream, "sha256").hexdigest()
            if actual != digest:
                raise ValueError("Drive download did not match its checksum")
            return dest
        page = response.get("nextPageToken")
        if not page:
            return None
