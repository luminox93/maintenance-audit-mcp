"""가로 막대 그림(SVG)을 표준 라이브러리만으로 그린다. 정비·상품 정보 검수 그림이 함께 쓴다."""

from dataclasses import dataclass

TEXT_COLOR, GRID_COLOR, BACKGROUND = "#222222", "#dddddd", "#ffffff"
DEFAULT_BAR_COLOR = "#2f6f9f"


@dataclass(frozen=True)
class BarLayout:
    width: int = 560
    row_height: int = 34
    left: int = 110
    right: int = 40
    top: int = 56
    bar_unit: int = 120
    bar_color: str = DEFAULT_BAR_COLOR
    count_suffix: str = "건"


def render_bar_svg(title, items, layout=BarLayout()):
    """items: [(이름, 정수)]. 막대 길이 = 값 × bar_unit."""
    lay = layout
    height = lay.top + lay.row_height * len(items) + 24
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{lay.width}" height="{height}" '
        f'viewBox="0 0 {lay.width} {height}" font-family="sans-serif" font-size="13">',
        f'<title>{title}</title>',
        f'<rect width="{lay.width}" height="{height}" fill="{BACKGROUND}"/>',
        f'<text x="12" y="24" fill="{TEXT_COLOR}" font-size="14" font-weight="bold">{title}</text>',
    ]
    for index, (label, count) in enumerate(items):
        y = lay.top + index * lay.row_height
        bar = count * lay.bar_unit
        parts.append(f'<line x1="{lay.left}" y1="{y + lay.row_height}" x2="{lay.width - lay.right}" '
                     f'y2="{y + lay.row_height}" stroke="{GRID_COLOR}"/>')
        parts.append(f'<text x="{lay.left - 8}" y="{y + 21}" text-anchor="end" '
                     f'fill="{TEXT_COLOR}">{label}</text>')
        parts.append(f'<rect x="{lay.left}" y="{y + 6}" width="{bar}" height="22" '
                     f'fill="{lay.bar_color}"/>')
        parts.append(f'<text x="{lay.left + bar + 8}" y="{y + 22}" '
                     f'fill="{TEXT_COLOR}">{count}{lay.count_suffix}</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"
