"""Render the saved Phase 4 comparison as a sortable offline report."""

from html import escape

from phase4_artifacts import atomic_output
from phase4_inputs import LABELS, TRAINING_SETS


SETTING_COLUMNS = ("Grid index", "Kernel", "C", "Gamma", "Class weight")
SET_NAMES = dict(zip(TRAINING_SETS, ("Originals", "Originals + crops")))


def _row_settings(row):
    return row["grid_index"], row["kernel"], row["C"], row["gamma"], str(row["class_weight"])


def _table(title, headers, rows, sortable=False, row_headings=False):
    headings = []
    for header in headers:
        text = escape(header)
        if sortable:
            text = f'<button type="button">{text}</button>'
        headings.append(f'<th scope="col">{text}</th>')
    body = []
    for row in rows:
        cells = []
        for index, value in enumerate(row):
            if value is None:
                cells.append("<td>—</td>")
            elif row_headings and index == 0:
                cells.append(f'<th scope="row">{escape(str(value))}</th>')
            elif isinstance(value, float):
                cells.append(f'<td data-number="{value}">{value:.4f}</td>')
            elif isinstance(value, int):
                cells.append(f'<td data-number="{value}">{value}</td>')
            else:
                cells.append(f"<td>{escape(str(value))}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return (f"<h3>{escape(title)}</h3><div class='table-wrap'><table>"
            f"<thead><tr>{''.join(headings)}</tr></thead>"
            f"<tbody>{''.join(body)}</tbody></table></div>")


def _best_details(best):
    rows = [
        (label, *(best["per_species"][label][metric] for metric in ("precision", "recall", "f1-score")),
         int(best["per_species"][label]["support"]))
        for label in LABELS
    ]
    matrix = [(label, *values) for label, values in zip(LABELS, best["confusion_matrix"])]
    return (
        _table("Per-species validation", ("Species", "Precision", "Recall", "F1", "Support"),
               rows, row_headings=True)
        + _table("Validation confusion matrix", ("Actual / Predicted", *LABELS), matrix, row_headings=True)
    )


def render_comparison(comparison, winner):
    fits = [
        (SET_NAMES[row["training_set"]], *_row_settings({**row, **row["settings"]}),
         row["training"]["accuracy"], row["validation"]["accuracy"],
         row["training"]["macro_f1"], row["validation"]["macro_f1"], row["elapsed_seconds"])
        for row in comparison["candidate_results"]
    ]
    fits.sort(key=lambda row: (-row[9], -row[7], row[0], row[1]))
    metrics = ("originals_accuracy", "with_crops_accuracy", "delta_accuracy",
               "originals_macro_f1", "with_crops_macro_f1", "delta_macro_f1")
    matches = [(*_row_settings(row), *(row[key] for key in metrics))
               for row in comparison["matched_comparisons"]]
    results = _table("All candidate fits",
                     ("Training set", *SETTING_COLUMNS, "Training accuracy", "Validation accuracy",
                      "Training macro F1", "Validation macro F1", "Fit + scoring seconds"),
                     fits, sortable=True)
    results += _table("Matched settings",
                      (*SETTING_COLUMNS, "Originals accuracy", "With crops accuracy", "Accuracy delta",
                       "Originals macro F1", "With crops macro F1", "Macro F1 delta"),
                      matches, sortable=True)
    for name, best in comparison["best_by_training_set"].items():
        settings = best["settings"]
        description = (f"Grid {best['grid_index']}, {settings['kernel'].upper()}, C={settings['C']}, "
                       f"gamma={settings['gamma']}, class weight={settings['class_weight']}")
        results += (f"<h2>{SET_NAMES[name]}</h2><p>{escape(description)}</p>" + _best_details(best))
    summary = (f"Winner: {SET_NAMES[winner['training_set']]} (grid {winner['grid_index']}) · "
               f"Validation accuracy {winner['validation']['accuracy']:.2%} · "
               f"Validation macro F1 {winner['validation']['macro_f1']:.4f}")
    return PAGE.replace("{{SUMMARY}}", summary).replace("{{RESULTS}}", results)


def save_comparison_html(path, comparison, winner):
    with atomic_output(path) as temporary:
        temporary.write_text(render_comparison(comparison, winner), encoding="utf-8")


PAGE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MarineSee Phase 4 SVM results</title>
<style>
  body { margin: 0 auto; padding: 1.5rem; max-width: 96rem; font: 16px/1.45 system-ui, sans-serif;
         color: #142b36; background: #f4f8f9; }
  h1, h2, h3 { line-height: 1.2; }
  h2 { margin-top: 2rem; } h3 { margin-bottom: .6rem; }
  .table-wrap { overflow: auto; max-height: 30rem; border: 1px solid #a8bdc5; background: white; }
  table { border-collapse: separate; border-spacing: 0; width: 100%; font-size: .88rem; }
  th, td { padding: .45rem .65rem; text-align: left; border-bottom: 1px solid #d4dfe3; }
  thead th { position: sticky; top: 0; background: #e2eff1; }
  tbody tr:nth-child(even) { background: #f4f8f9; }
  td[data-number] { text-align: right; font-variant-numeric: tabular-nums; }
  button { all: unset; cursor: pointer; font-weight: 700; }
  button:focus-visible { outline: 2px solid #155d71; outline-offset: .15rem; }
  th[aria-sort=ascending] button::after { content: " ▲"; }
  th[aria-sort=descending] button::after { content: " ▼"; }
</style>
<main>
<h1>MarineSee Phase 4 SVM results</h1>
<p><strong>{{SUMMARY}}</strong></p>
<p>64 completed fits · 32 matched settings · 382 full validation photos</p>
<p>Select a column heading to sort. Deltas are with-crops scores minus originals-only scores.</p>
{{RESULTS}}
</main>
<script>
for (const button of document.querySelectorAll("thead button")) {
  button.addEventListener("click", () => {
    const header = button.closest("th");
    const table = header.closest("table");
    const ascending = header.getAttribute("aria-sort") !== "ascending";
    for (const other of table.querySelectorAll("th[aria-sort]")) other.removeAttribute("aria-sort");
    header.setAttribute("aria-sort", ascending ? "ascending" : "descending");
    const body = table.tBodies[0];
    const column = header.cellIndex;
    const rows = Array.from(body.rows);
    rows.sort((a, b) => {
      const left = a.cells[column];
      const right = b.cells[column];
      const difference = left.dataset.number !== undefined && right.dataset.number !== undefined
        ? Number(left.dataset.number) - Number(right.dataset.number)
        : left.textContent.localeCompare(right.textContent);
      return ascending ? difference : -difference;
    });
    body.append(...rows);
  });
}
</script>
</html>
"""
