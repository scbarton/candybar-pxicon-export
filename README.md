# export_candybar.py

A Python script to export icons from [CandyBar](https://panic.com/candybar/) (also known as Pixadex) into standard `.icns` files, preserving the folder structure from the CandyBar library.

## Background

CandyBar stores icons in `.pxicon` files — XML plists containing metadata, with the actual icon data hidden in the file's **resource fork**. The library structure (folders, icon names, file references) is stored separately in an NSKeyedArchiver binary plist (`Pixadex Icon Library.pixadex`).

This script reads both, walks the folder tree, and extracts valid `.icns` files.

## Requirements

- macOS (resource forks are a macOS filesystem feature)
- Python 3.6+

## Usage

```
python export_candybar.py
```

By default, icons are exported to `~/documents/icons/CandyBar`. Edit the `OUTPUT_BASE` variable at the top of the script to change the destination.

Icons with duplicate names within the same folder are disambiguated with a `_1`, `_2` suffix.

## How it works

1. Parses `~/Library/Application Support/CandyBar/Pixadex Icon Library.pixadex` (NSKeyedArchiver) to recover the folder tree and icon-to-file mappings
2. For each icon, reads the `.pxicon` metadata to get the icon's name
3. Parses the resource fork of the `.pxicon` file to extract the raw icns payload
4. Writes the payload as a `.icns` file into the appropriate output subfolder

## Contributors

- Scott Barton
- [Claude](https://claude.ai) (Anthropic)
