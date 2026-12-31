# Attention Queue local preview

Open `attention-preview.html` in a browser. It is self-contained and uses only
synthetic data from the repository's `demo.json`. No server or dependency install
is required. No Git actions or live collector are connected.

Regenerate after changing the preview assets or current dashboard template:

```powershell
python previews/build_attention_preview.py
```

Try the sample-state selector, repository filters, worktree disclosures, separate
change layers, sample file diffs, observation coverage, and collapsed Analytics.
Existing inline inspection is retained; the offered desktop side panel has not
been selected. Diff text is illustrative and explicitly labeled.

Validation on the current template at main b4f3a63: rendered in native Chromium
at 1440x1000 and 390x844; no document overflow; mixed, clean, and unavailable
headings checked; Analytics and sample diff disclosures exercised. No console
errors were reported in the initial desktop render. This is prototype evidence,
not live collector validation, exhaustive accessibility testing, or acceptance.

Impeccable's static detector returned four records covering three inherited
rules: glow, gradient text, and decorative stripes. The preview overrides the
heading gradient and hides the original eyebrow/mark; the detector still sees
their original CSS in the reused template. The existing background identity is
preserved and visually subdued. These findings are not a claimed clean audit.
