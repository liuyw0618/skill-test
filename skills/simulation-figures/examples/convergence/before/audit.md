# Audit of the "before" sample (default output, same source data)

Measured with `scripts/audit_pdf.py`; nothing in this sample was edited by hand.

- Figure width: 162.56 mm, height 121.92 mm (Matplotlib default 6.4 x 4.8 in).
- Text size in the file: 10.0 to 10.0 pt.
- Placed in a 88.9 mm column, the figure is scaled by 0.547, so the smallest text prints at 5.47 pt.
- Axes are linear: errors from 1e-8 to 1e1 collapse onto the x-axis except Euler's largest step, so the convergence orders cannot be read.
- Axis labels have no description ("h", "error"); legend shows internal codes.
- 2 runs with no error value (diverged) were dropped by the plotting library without any message, note or caption text.
- Lines differ by colour only (default colour cycle), with no markers.
- The table dumps all 24 raw rows with up to 17 significant digits, vertical rules and \hline instead of booktabs rules; it reports no derived quantity (such as the observed order) and gives no rounding rule.
- Fonts: UGJMVL+DejaVuSans (Type3).
