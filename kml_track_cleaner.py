from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def collect_used_style_ids(root: ET.Element, tag) -> set[str]:
    used_ids: set[str] = set()
    for placemark in root.findall(f".//{tag('Placemark')}"):
        for style_url in placemark.findall(f".//{tag('styleUrl')}"):
            if style_url.text and style_url.text.strip().startswith("#"):
                used_ids.add(style_url.text.strip()[1:])

    # Include indirect style references inside used StyleMap elements
    for style_map in root.findall(f".//{tag('StyleMap')}"):
        if style_map.get("id") in used_ids:
            for style_url in style_map.findall(f".//{tag('styleUrl')}"):
                if style_url.text and style_url.text.strip().startswith("#"):
                    used_ids.add(style_url.text.strip()[1:])

    return used_ids


def clean_kml_document(kml_element: ET.Element) -> tuple[ET.Element, str]:
    ns_uri = (
        kml_element.tag.split("}")[0].strip("{") if "}" in kml_element.tag else ""
    )

    def tag(name: str) -> str:
        return f"{{{ns_uri}}}{name}" if ns_uri else name

    # 1. Remove "My Places" folders before collecting used styles
    for parent in kml_element.iter():
        for folder in list(parent.findall(tag("Folder"))):
            name_tag = folder.find(tag("name"))
            if name_tag is not None and name_tag.text and name_tag.text.strip() == "My Places":
                parent.remove(folder)

    # 2. Collect referenced Style and StyleMap IDs
    used_styles = collect_used_style_ids(kml_element, tag)

    # 3. Remove unused Styles/StyleMaps, IconStyle blocks, and <open> tags in a single pass
    for parent in kml_element.iter():
        for child in list(parent):
            if child.tag == tag("open"):
                parent.remove(child)
            elif child.tag == tag("StyleMap"):
                map_id = child.get("id")
                if not map_id or map_id not in used_styles:
                    parent.remove(child)
            elif child.tag == tag("Style"):
                style_id = child.get("id")
                icon_style = child.find(tag("IconStyle"))
                if style_id is not None and style_id not in used_styles:
                    parent.remove(child)
                elif icon_style is not None:
                    child.remove(icon_style)

    # 4. If only one Placemark remains, unwrap Folder/Document while keeping used styles
    placemarks = kml_element.findall(f".//{tag('Placemark')}")
    if len(placemarks) == 1:
        kept_styles = [
            el
            for el in kml_element.iter()
            if el.tag in (tag("Style"), tag("StyleMap")) and el.get("id") in used_styles
        ]
        attrs = dict(kml_element.attrib)
        kml_element.clear()
        kml_element.attrib.update(attrs)
        for style in kept_styles:
            kml_element.append(style)
        kml_element.append(placemarks[0])

    ET.indent(kml_element, space="  ")
    return kml_element, ns_uri


def process_kml_file(file_path: Path) -> None:
    try:
        tree = ET.parse(file_path)
    except (OSError, ET.ParseError) as exc:
        print(f"Error: No valid KML file ({exc})")
        return

    root = tree.getroot()
    if not root.tag.endswith("kml"):
        print("Error: Root element is not <kml>!")
        return

    cleaned_root, ns_uri = clean_kml_document(root)
    if ns_uri:
        ET.register_namespace("", ns_uri)

    output_path = file_path.with_name(f"{file_path.stem}-Track.kml")
    try:
        ET.ElementTree(cleaned_root).write(
            output_path, encoding="utf-8", xml_declaration=True
        )
    except OSError as exc:
        print(f"Error saving the cleaned file: {exc}")
        return

    original_size = file_path.stat().st_size
    cleaned_size = output_path.stat().st_size
    saved = original_size - cleaned_size
    ratio = (saved / original_size * 100) if original_size else 0.0

    print(f"Cleaned file saved: {output_path}")
    print(f"Original size: {original_size} bytes")
    print(f"Cleaned size: {cleaned_size} bytes")
    print(f"Space saved: {saved} bytes ({ratio:.1f}%)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python clean_kml.py <path/to/file.kml>")
        sys.exit(1)
    process_kml_file(Path(sys.argv[1]))
