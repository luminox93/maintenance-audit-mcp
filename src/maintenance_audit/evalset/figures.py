"""요약에서 막대 그림(SVG)을 만든다. 기존 svg_bars.render_bar_svg를 쓴다. 값은 백분율 정수."""

from fractions import Fraction
from pathlib import Path

from ..svg_bars import BarLayout, render_bar_svg

PERCENT_LAYOUT = BarLayout(width=660, left=230, right=60, bar_unit=3, count_suffix="%")


def _percent(part, whole):
    """건수에서 한 번만 반올림한 백분율 정수(반은 올림)."""
    return int(Fraction(part * 100, whole) + Fraction(1, 2)) if whole else 0


def _safe(name):
    return name.replace(":", "_")


def figure_specs(summary):
    """(파일 이름, 제목, [(이름, 백분율)])."""
    judges = summary["judges"]
    specs = [
        ("eval_recall_by_judge.svg", "틀린 문구를 잡은 비율(평가용)",
         [(n, _percent(b["overall"]["caught"], b["overall"]["wrong_total"])) for n, b in judges.items()]),
        ("eval_false_alarm_by_judge.svg", "맞는 문구를 틀렸다고 한 비율(평가용)",
         [(n, _percent(b["overall"]["false_alarm"], b["overall"]["correct_total"]))
          for n, b in judges.items()]),
        ("eval_unknown_by_judge.svg", "판단 못 함(unknown) 비율(평가용, 맞음·틀림 건)",
         [(n, _percent(*_unknown_counts(b["overall"]))) for n, b in judges.items()]),
    ]
    for name, block in judges.items():
        items = [(kind, _percent(r["caught"], r["wrong_total"])) for kind, r in block["by_kind"].items()
                 if r["wrong_total"]]
        specs.append((f"eval_kind_recall_{_safe(name)}.svg",
                      f"틀림 종류별 잡은 비율: {name}", items))
    return specs


def _unknown_counts(overall):
    total = overall["wrong_total"] + overall["correct_total"]
    return overall["unknown_on_wrong"] + overall["unknown_on_correct"], total


def write_figures(summary, media_dir):
    media_dir = Path(media_dir)
    written = []
    for filename, title, items in figure_specs(summary):
        path = media_dir / filename
        path.write_text(render_bar_svg(title, items, PERCENT_LAYOUT), encoding="utf-8")
        written.append(path)
    return written
