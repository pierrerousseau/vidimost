import re
from pathlib import Path

import vidimost

STYLE = Path(vidimost.__file__).parent / "static" / "style.css"
# Palette et teintes pâles fixées par la spec du style.
ALLOWED_COLORS = {
    "#f7f7f6",
    "#edeceb",
    "#e5e4e2",
    "#898988",
    "#2e2e2d",
    "#f3d9d6",
    "#d9e8d8",
    "#f6e3cc",
    "#d8e4ee",
}


def test_style_uses_only_allowed_colors() -> None:
    colors: list[str] = re.findall(r"#[0-9a-f]{3,8}\b", STYLE.read_text("utf-8"), re.I)
    assert colors
    assert {color.lower() for color in colors} <= ALLOWED_COLORS


def test_style_loads_nothing_else() -> None:
    assert not re.search(r"url\(|@import", STYLE.read_text("utf-8"))
