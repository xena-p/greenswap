"""One-off: copy images from backend/uploads/ into MongoDB (GridFS).

Images used to be saved on the server's disk. Run this once locally so items created
before the switch still have their pictures when the API runs on a host without that
folder:

    python migrate_uploads.py

Safe to run more than once: files already in GridFS are skipped. Image URLs stored on
items (/uploads/<filename>) don't change.
"""
import os

from db import images_fs
from item.routes import CONTENT_TYPES, UPLOAD_FOLDER, _extension


def main():
    if not os.path.isdir(UPLOAD_FOLDER):
        print(f"No {UPLOAD_FOLDER} folder, nothing to migrate.")
        return

    copied = skipped = 0
    for filename in sorted(os.listdir(UPLOAD_FOLDER)):
        path = os.path.join(UPLOAD_FOLDER, filename)
        content_type = CONTENT_TYPES.get(_extension(filename))
        if not os.path.isfile(path) or not content_type:
            continue
        if images_fs.exists({"filename": filename}):
            skipped += 1
            continue
        with open(path, "rb") as f:
            images_fs.put(f, filename=filename, content_type=content_type)
        copied += 1
        print(f"copied {filename}")

    print(f"Done: {copied} copied, {skipped} already there.")


if __name__ == "__main__":
    main()
