#!/usr/bin/env python3
"""Export CandyBar .pxicon files to .icns, preserving folder structure."""

import plistlib
from pathlib import Path

CANDYBAR_BASE = Path.home() / "Library/Application Support/CandyBar"
PIXADEX_LIB = CANDYBAR_BASE / "Pixadex Icon Library.pixadex"
OUTPUT_BASE = Path("/Users/scott/documents/icons/CandyBar")


def load_library():
    with open(PIXADEX_LIB, "rb") as f:
        return plistlib.load(f)


def resolve(objects, uid_or_val):
    """Resolve a CF$UID reference or return primitive values directly."""
    if isinstance(uid_or_val, plistlib.UID):
        return objects[int(uid_or_val)]
    return uid_or_val


def resolve_array(objects, obj):
    """Resolve an NS(Mutable)Array's NS.objects list."""
    if not isinstance(obj, dict):
        return []
    items = obj.get("NS.objects", [])
    return [resolve(objects, item) for item in items]


def get_class(objects, obj):
    if not isinstance(obj, dict):
        return None
    cls_ref = obj.get("$class")
    if cls_ref is None:
        return None
    cls_obj = resolve(objects, cls_ref)
    if isinstance(cls_obj, dict):
        return cls_obj.get("$classname")
    return None


def get_str(objects, obj, key):
    ref = obj.get(key)
    if ref is None:
        return None
    val = resolve(objects, ref)
    if isinstance(val, str):
        return val
    return None


def walk_folder(objects, folder_obj, folder_name, output_dir):
    """Recursively walk a folder, exporting icons."""
    output_dir.mkdir(parents=True, exist_ok=True)

    # Export icons in this folder
    icon_array_ref = folder_obj.get("iconArray")
    if icon_array_ref is not None:
        icon_array = resolve(objects, icon_array_ref)
        icons = resolve_array(objects, icon_array)
        for icon_obj in icons:
            cls = get_class(objects, icon_obj)
            if cls != "PXIcon":
                continue
            rel_path = get_str(objects, icon_obj, "RelativePath")
            if not rel_path:
                continue
            pxicon_path = CANDYBAR_BASE / rel_path.lstrip("/")
            if not pxicon_path.exists():
                print(f"  MISSING: {pxicon_path}")
                continue
            export_icon(pxicon_path, output_dir)

    # Recurse into sub-folders
    folder_contents_ref = folder_obj.get("FolderContents")
    if folder_contents_ref is not None:
        folder_contents = resolve(objects, folder_contents_ref)
        sub_folders = resolve_array(objects, folder_contents)
        for sub in sub_folders:
            cls = get_class(objects, sub)
            if cls in ("IconLibrary", "PXLibrary"):
                sub_name = get_str(objects, sub, "name") or "Unknown"
                walk_folder(objects, sub, sub_name, output_dir / sub_name)


def export_icon(pxicon_path, output_dir):
    """Read icon Name from pxicon metadata and copy resource fork as .icns."""
    try:
        with open(pxicon_path, "rb") as f:
            meta = plistlib.load(f)
        name = meta.get("Name", pxicon_path.stem)
        # Sanitize filename
        safe_name = name.replace("/", "-").replace(":", "-").strip()
        out_path = output_dir / f"{safe_name}.icns"
        # Handle duplicate names
        counter = 1
        base = out_path
        while out_path.exists():
            out_path = output_dir / f"{safe_name}_{counter}.icns"
            counter += 1
        # Extract icns data from resource fork
        # Resource fork layout: 4-byte data offset at start, then padding to that offset,
        # then a 4-byte length prefix, then the raw icns data.
        rsrc_path = str(pxicon_path) + "/..namedfork/rsrc"
        with open(rsrc_path, "rb") as rf:
            data_offset = int.from_bytes(rf.read(4), "big")
            rf.seek(data_offset + 4)  # skip the 4-byte length prefix
            icns_data = rf.read()
        if icns_data[:4] != b"icns":
            print(f"  FAILED: {name} — unexpected data in resource fork")
        else:
            out_path.write_bytes(icns_data)
            print(f"  {out_path.relative_to(OUTPUT_BASE)}")
    except Exception as e:
        print(f"  ERROR: {pxicon_path.name} — {e}")


def main():
    print(f"Loading library...")
    data = load_library()
    objects = data["$objects"]

    # Object at index 1 is the root library
    root = objects[1]
    print(f"Root: {get_str(objects, root, 'name')}")

    # Top-level folders are in FolderContents
    folder_contents_ref = root.get("FolderContents")
    folder_contents = resolve(objects, folder_contents_ref)
    top_folders = resolve_array(objects, folder_contents)

    print(f"Found {len(top_folders)} top-level folders\n")

    for folder_obj in top_folders:
        cls = get_class(objects, folder_obj)
        if cls not in ("IconLibrary", "PXLibrary"):
            continue
        folder_name = get_str(objects, folder_obj, "name") or "Unknown"
        print(f"Folder: {folder_name}")
        walk_folder(objects, folder_obj, folder_name, OUTPUT_BASE / folder_name)

    print("\nDone.")


if __name__ == "__main__":
    main()
