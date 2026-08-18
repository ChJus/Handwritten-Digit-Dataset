#!/usr/bin/env python3
"""Check the Handwritten-Digit-Dataset for duplicate images.

The dataset is a collection of 28x28 PNG images organised into per-digit
folders. Because the images are generated with data augmentation, it is
possible for two (or more) files to contain exactly the same image. This
script scans every ``.png`` file under a directory and reports any that are
identical by file content (SHA-256), so duplicates can be inspected or
removed.

Usage:
    python3 check_duplicates.py [DATASET_DIR]

If ``DATASET_DIR`` is omitted the current directory is used. The script
exits with status 0 when no duplicates are found and 2 when duplicates are
present, so it can be used in automated checks.
"""

import argparse
import hashlib
import os
import sys
from collections import defaultdict

_CHUNK = 1024 * 1024  # read files in 1 MiB chunks


def sha256_of(path):
    """Return the SHA-256 hex digest of the file at *path*."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(_CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def find_duplicates(root):
    """Group the PNG files under *root* by content hash.

    Returns a tuple ``(groups, total)`` where *groups* is a mapping from
    hash to the list of paths sharing it (only hashes with more than one
    path are included) and *total* is the number of images scanned.
    """
    by_hash = defaultdict(list)
    total = 0
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in sorted(filenames):
            if not name.lower().endswith(".png"):
                continue
            path = os.path.join(dirpath, name)
            by_hash[sha256_of(path)].append(path)
            total += 1
    groups = {h: paths for h, paths in by_hash.items() if len(paths) > 1}
    return groups, total


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Find duplicate images in a Handwritten-Digit-Dataset."
    )
    parser.add_argument(
        "dataset_dir",
        nargs="?",
        default=".",
        help="Root directory of the dataset (default: current directory).",
    )
    args = parser.parse_args(argv)

    if not os.path.isdir(args.dataset_dir):
        print("Error: '%s' is not a directory." % args.dataset_dir, file=sys.stderr)
        return 1

    groups, total = find_duplicates(args.dataset_dir)

    print("Scanned %d image(s)." % total)
    if not groups:
        print("No duplicate images found.")
        return 0

    duplicate_images = sum(len(paths) for paths in groups.values())
    print(
        "Found %d group(s) of duplicates covering %d image(s):"
        % (len(groups), duplicate_images)
    )
    for digest, paths in sorted(groups.items(), key=lambda item: item[1][0]):
        print("\n%s (%d copies):" % (digest[:12], len(paths)))
        for path in paths:
            print("  %s" % path)
    return 2


if __name__ == "__main__":
    sys.exit(main())
