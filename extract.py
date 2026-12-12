import json
import re
import sys
from html.parser import HTMLParser
from urllib.parse import unquote

TABLE_CLASS = "wikitable mw-collapsible"
NAME_FIXES = {
    "Zine Ore": "Zinc Ore",
    "Zine Bar": "Zinc Bar",
    "Royal Best Scale": "Royal Beast Scale",
    "Big Papper Fan": "Big Paper Fan",
    "Clear WIng": "Clear Wing",
    "Clear wing": "Clear Wing",
    "Earht Plate": "Earth Plate",
    "Havoc Hemet": "Havoc Helmet",
    "Pveja Robe V": "Oveja Robe V",
    "Adventurer Hat": "Adventure Hat",
    "Reefbug core": "Reefbug Core",
    "Mokbug carapace": "Mokbug Carapace",
    "Skybug shell": "Skybug Shell",
}
NAME_FROM_PICTURE = {
    ("Partisan Lance V", "Copper_Ore.png"),
    ("Alchemist Hat V", "Linen_Fablic.png"),
    ("AstralSage Robe V", "Orange_Armor_Piece.png"),
    ("AstralSage Robe V", "Blue_Armor_Piece.png"),
    ("Assassin Knife V", "Metal_Blade.png"),
    ("Geomancer Gear V", "White_Armor_Piece.png"),
    ("Mantis Hat V", "Commander_Helmet_V.png"),
    ("Nature Headgear", "Green_Husk.png"),
    ("Nature Headgear", "Red_Husk.png"),
    ("Black Armor", "Darkness_Cannon.png"),
    ("Murad", "CZIS_Ore.png"),
}


class Cell:
    def __init__(self, tag, attrs):
        self.tag = tag
        self.rowspan = int(attrs.get("rowspan", 1))
        self.colspan = int(attrs.get("colspan", 1))
        self.text = ""
        self.titles = []
        self.images = []


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self.depth = 0
        self.rows = None
        self.cell = None
        self.in_button = False
        self.link_title = None
        self.images = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "table":
            if self.depth:
                self.depth += 1
            elif TABLE_CLASS in (attrs.get("class") or ""):
                self.depth = 1
                self.rows = []
            return
        if not self.depth:
            return
        if tag == "tr":
            self.rows.append([])
        elif tag in ("td", "th"):
            self.cell = Cell(tag, attrs)
            self.rows[-1].append(self.cell)
        elif tag == "button":
            self.in_button = True
        elif tag == "a":
            self.link_title = attrs.get("title")
            if self.cell is not None and self.link_title:
                self.cell.titles.append(self.link_title)
        elif tag == "img" and self.link_title and attrs.get("data-image-key"):
            url = attrs.get("data-src") or attrs.get("src")
            if url and url.startswith("http"):
                key = unquote(attrs["data-image-key"])
                self.images.append((self.link_title, key, url))
                if self.cell is not None:
                    self.cell.images.append(key)

    def handle_endtag(self, tag):
        if not self.depth:
            return
        if tag == "table":
            self.depth -= 1
            if not self.depth:
                self.tables.append(self.rows)
                self.rows = None
        elif tag in ("td", "th"):
            self.cell = None
        elif tag == "button":
            self.in_button = False
        elif tag == "a":
            self.link_title = None

    def handle_data(self, data):
        if self.depth and self.cell is not None and not self.in_button:
            self.cell.text += data


def fix_name(name):
    return NAME_FIXES.get(name, name)


def image_name(key):
    return re.sub(r"\.\w+$", "", key).replace("_", " ")


def clean(text):
    return re.sub(r"\s+", " ", text).strip()


def build_grid(rows):
    grid = []
    for r, row in enumerate(rows):
        while len(grid) <= r:
            grid.append({})
        col = 0
        for cell in row:
            while col in grid[r]:
                col += 1
            for dr in range(cell.rowspan):
                while len(grid) <= r + dr:
                    grid.append({})
                for dc in range(cell.colspan):
                    grid[r + dr][col + dc] = cell
            col += cell.colspan
    return grid


def parse_qty(text):
    match = re.fullmatch(r"['\"]?[×xX]['\"]?\s*(\d+)", text)
    return int(match.group(1)) if match else None


def parse_table(rows, warnings):
    title = clean(rows[0][0].text)
    grid = build_grid(rows)
    data_rows = [i for i, row in enumerate(rows) if all(c.tag == "td" for c in row)]
    if len(data_rows) % 2:
        warnings.append(f"[{title}] odd number of data rows ({len(data_rows)})")

    items, previous_row = [], []
    for a, b in zip(data_rows[0::2], data_rows[1::2]):
        top, bottom = grid[a], grid[b]
        row_items, level, recipe, current = [], None, None, None
        for col in sorted(set(top) | set(bottom)):
            upper, lower = top.get(col), bottom.get(col)
            if upper is None or lower is None:
                continue
            if upper is lower:
                if upper.titles:
                    recipe = upper.titles[0]
                elif clean(upper.text).isdigit():
                    level = int(clean(upper.text))
                continue
            label = clean(lower.text)
            if not label:
                if upper.titles:
                    warnings.append(f"[{title}] icon {upper.titles[0]!r} has no label/qty below it")
                continue
            qty = parse_qty(label)
            if qty is None and label.startswith(("×", "x", "'")):
                warnings.append(f"[{title}] unparsed quantity {label!r}")
            if qty is not None or label.startswith(("×", "x", "'")):
                if current is None:
                    above = [item for start, item in previous_row if start <= col]
                    if not above:
                        warnings.append(f"[{title}] quantity {label!r} before any item")
                        continue
                    current = above[-1]
                    warnings.append(f"[{title}] continuation row, added material to {current['item']!r}")
                if not upper.titles:
                    warnings.append(f"[{title}] {current['item']}: quantity {label!r} has no material icon")
                material = fix_name(upper.titles[0]) if upper.titles else None
                if upper.images and (current["item"], upper.images[0]) in NAME_FROM_PICTURE:
                    material = image_name(upper.images[0])
                current["materials"].append(
                    {
                        "name": material,
                        "qty": qty if qty is not None else label,
                        "cell_image": upper.images[0] if upper.images else None,
                    }
                )
                continue
            name = fix_name(lower.titles[0] if lower.titles else label)
            if not upper.titles:
                warnings.append(f"[{title}] {name!r} has no item icon")
            elif upper.titles[0] != name:
                warnings.append(f"[{title}] icon {upper.titles[0]!r} vs label {name!r}, used label")
            current = {"item": name, "materials": [], "cell_image": upper.images[0] if upper.images else None}
            row_items.append((col, current))
        previous_row = row_items or previous_row
        for _, item in row_items:
            items.append(
                {
                    "table": title,
                    "item": item["item"],
                    "level": level,
                    "recipe": recipe,
                    "materials": item["materials"],
                    "cell_image": item["cell_image"],
                }
            )
    return items


def original_url(url):
    url = re.sub(r"/scale-to-width-down/\d+", "", url)
    return url + ("&" if "?" in url else "?") + "format=original"


def build_icons(images, warnings):
    urls, by_title, by_file = {}, {}, {}
    for title, key, url in images:
        urls[key] = original_url(url)
        name = fix_name(title)
        if by_title.setdefault(name, key) != key:
            warnings.append(f"{name!r} links to two images: {by_title[name]!r}, {key!r}")
        by_file.setdefault(image_name(key), key)

    def icon(name, cell_image=None):
        key = by_file.get(name) or by_title.get(name)
        if not key and cell_image:
            key = cell_image
            warnings.append(f"no image named after {name!r}, used its cell image {cell_image!r}")
        return f"images/{key}" if key else None

    return icon, urls


def add_icons(items, icon, warnings):
    missing = set()
    for item in items:
        item["icon"] = icon(item["item"], item.pop("cell_image"))
        item["recipe_icon"] = icon(item["recipe"]) if item["recipe"] else None
        for material in item["materials"]:
            material["icon"] = icon(material["name"], material.pop("cell_image"))
        for name, path in [(item["item"], item["icon"]), (item["recipe"], item["recipe_icon"])] + [
            (m["name"], m["icon"]) for m in item["materials"]
        ]:
            if name and not path:
                missing.add(name)
    for name in sorted(missing):
        warnings.append(f"no icon found for {name!r}")


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else "page.html"
    target = sys.argv[2] if len(sys.argv) > 2 else "crafting.json"
    parser = TableParser()
    with open(source, encoding="utf-8") as f:
        parser.feed(f.read())

    warnings, items = [], []
    for rows in parser.tables:
        items.extend(parse_table(rows, warnings))
    icon, urls = build_icons(parser.images, warnings)
    add_icons(items, icon, warnings)
    items = [
        {k: item[k] for k in ("table", "item", "icon", "level", "recipe", "recipe_icon", "materials")}
        for item in items
    ]

    with open(target, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    with open(re.sub(r"\.json$", "", target) + ".js", "w", encoding="utf-8") as f:
        f.write("const CRAFTING = ")
        json.dump(items, f, ensure_ascii=False)
        f.write(";\n")

    with open("images.json", "w", encoding="utf-8") as f:
        json.dump(urls, f, ensure_ascii=False, indent=2)

    print(f"{len(parser.tables)} tables, {len(items)} items -> {target}, {len(urls)} images -> images.json")
    for warning in warnings:
        print("WARN", warning)


if __name__ == "__main__":
    main()
