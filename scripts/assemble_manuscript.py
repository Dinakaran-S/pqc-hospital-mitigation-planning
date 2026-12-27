"""Assemble docs/manuscript.md from the section drafts in docs/paper_*.md.

The drafts stay the source of truth; this script only stitches them together
in paper order and renumbers headings. Run from the repo root:
    python scripts/assemble_manuscript.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"


def sections(path):
    """Split a markdown file into {heading line: body} at '## ' headings."""
    text = (DOCS / path).read_text(encoding="utf-8")
    parts = re.split(r"^(## .+)$", text, flags=re.M)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def body_of(secs, prefix):
    for k, v in secs.items():
        if k.startswith(prefix):
            return v
    raise KeyError(prefix)


def renumber(text, old, new):
    return re.sub(rf"^(#+) {re.escape(old)}\.", lambda m: f"{m.group(1)} {new}.", text, flags=re.M)


def main():
    intro = sections("paper_intro_related.md")
    meth = sections("paper_draft.md")
    disc = sections("paper_abstract_discussion.md")
    lit = (DOCS / "literature.md").read_text(encoding="utf-8")
    refs = [l.split("|")[1].strip() for l in lit.splitlines()
            if l.startswith("| ") and not l.startswith("| Ref") and not l.startswith("|---")][:40]

    out = ["# Action-Aware Post-Quantum Mitigation Planning for Hospital Cryptographic Inventories", "",
           "> **SUPERSEDED: the current draft is `docs/paper.md`. This file is assembled from older sections and quotes pre-correction numbers. Do not cite it.** "
           "All results are on synthetic inventories with assumed parameters. Items marked [verify] are unchecked. "
           "Author names, affiliations, venue template and a formatted reference list are still to be added.", "",
           "## Abstract", "", body_of(disc, "## Abstract"), "",
           "## 1. Introduction", "", renumber(body_of(intro, "## 1."), "1", "1"), "",
           "## 2. Related work", "", body_of(intro, "## 2."), "",
           "## 3. Problem and model", "", body_of(meth, "## 3."), "",
           "## 4. Planners", "", body_of(meth, "## 4."), "",
           "## 5. Experiments", "", body_of(meth, "## 5."), ""]
    for name, cap in (("budget_fraction", "Residual exposure against budget."),
                      ("blocked_share", "Residual exposure against the share of vendor-controlled assets."),
                      ("effectiveness_scale", "Sensitivity to the effectiveness of non-migration actions."),
                      ("arrival_shift", "Sensitivity to the quantum arrival date.")):
        out += [f"![Figure: {cap}](../results/fig_{name}.png)", f"*Figure. {cap} Synthetic data.*", ""]
    out += ["## 6. Survey grounding", "", body_of(meth, "## 6."), "",
            "## 7. Discussion", "", body_of(disc, "## Discussion"), "",
            "## 8. Conclusion", "", body_of(disc, "## Conclusion"), "",
            "## References (status in `docs/literature.md`)", "",
            "Formatted entries still to be written. Works read so far:", ""]
    out += [f"- {r}" for r in refs]
    (DOCS / "manuscript.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("Wrote docs/manuscript.md")


if __name__ == "__main__":
    main()
