import re
from itertools import product
from pathlib import Path

import vidimost
from vidimost.display import COLOR_LABELS
from vidimost.shades import SHADE_COUNT

STYLE = Path(vidimost.__file__).parent / "static" / "style.css"
PAGE, INK = "#f7f7f6", "#2e2e2d"
# Contraste minimal d'un texte avec son fond.
MIN_CONTRAST = 4.5
# Teintes des valeurs hautes et basses, fixées par leur spec.
EXTREME_COLORS = {
    "red": "#e2938c",
    "orange": "#ecb273",
    "yellow": "#e9d36a",
    "green": "#8fc48c",
    "blue": "#8db4db",
    "gray": "#b5b5b3",
}
MIDDLE_COLORS = {
    "red": "#eecac6",
    "orange": "#f2d8bb",
    "yellow": "#f1e7b7",
    "green": "#c8e0c6",
    "blue": "#c7d9ea",
    "gray": "#d9d9d8",
}
# Avec elles, palette et teintes pâles fixées par la spec du style.
ALLOWED_COLORS = {
    *EXTREME_COLORS.values(),
    *MIDDLE_COLORS.values(),
    PAGE,
    "#edeceb",
    "#e5e4e2",
    "#898988",
    INK,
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


def read_class_values(prefix: str, variable: str) -> dict[str, str]:
    """Rend la valeur que chaque classe de ce nom donne à la variable."""
    rule = rf"\.{prefix}-(\w+) {{\s*--{variable}: (.+?);\s*}}"
    rules: list[tuple[str, str]] = re.findall(rule, STYLE.read_text("utf-8"))
    return dict(rules)


def test_each_color_has_its_two_tints() -> None:
    assert read_class_values("extreme", "extreme-color") == EXTREME_COLORS
    assert read_class_values("middle", "middle-color") == MIDDLE_COLORS
    assert set(COLOR_LABELS) == set(EXTREME_COLORS)


def test_shades_are_evenly_spread() -> None:
    shares = read_class_values("shade", "extreme-share")
    assert shares == {
        str(number): f"{100 * number // SHADE_COUNT}%"
        for number in range(1, SHADE_COUNT + 1)
    }


def read_channels(color: str) -> list[float]:
    return [int(color[start : start + 2], 16) / 255 for start in (1, 3, 5)]


def find_luminance(channels: list[float]) -> float:
    """Suit https://www.w3.org/TR/WCAG22/#dfn-relative-luminance."""
    red, green, blue = (
        channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        for channel in channels
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def test_numbers_stay_readable_on_every_shade() -> None:
    ink = find_luminance(read_channels(INK))
    for middle, extreme, number in product(
        [PAGE, *MIDDLE_COLORS.values()],
        [PAGE, *EXTREME_COLORS.values()],
        range(SHADE_COUNT + 1),
    ):
        share = number / SHADE_COUNT
        background = [
            start + (end - start) * share
            for start, end in zip(
                read_channels(middle), read_channels(extreme), strict=True
            )
        ]
        contrast = (find_luminance(background) + 0.05) / (ink + 0.05)
        assert contrast >= MIN_CONTRAST, (middle, extreme, number)
