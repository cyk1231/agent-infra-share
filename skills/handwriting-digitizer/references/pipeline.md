# Pipeline Reference

## Workspace layout

```
<ws>/
├── pipeline/              # copied package (do not edit; re-init to upgrade)
├── inbox/                 # drop source PDFs (scans, tablet exports)
├── work/pages/            # rendered PNGs + <source>.json manifests
├── work/qwen/             # local engine transcripts (*.md, *.raw.md)
├── work/glm_chat/         # GLM transcripts (*.md, *.raw.md)
├── work/assets/           # figure crops + *.figures.json
├── work/drafts/           # review drafts (edit these)
├── work/books/            # assembled book drafts (read-only view)
├── work/review/           # consensus reports, calibration checklist
├── work/review_snapshots/ # versioned pre-review snapshots
├── profile/               # handwriting profile + corrections DB
└── calibration/           # calibration sheet, labels, crops, results
```

Run every command from the workspace root so relative paths resolve.

## Stages

1. **Ingest** — PDF → PNG + manifest (vector vs raster detection, ink colors):
   ```bash
   python -m pipeline.ingest inbox/a.pdf inbox/b.pdf [--dpi 300] [--pages 1-3]
   ```
2. **Recognize** — local VLM transcript (profile injected, postfix applied):
   ```bash
   python -m pipeline.recognize work/pages/<stem>.png --out work/qwen [--no-profile]
   ```
3. **Second opinion** — GLM:
   ```bash
   python -m pipeline.glm_chat work/pages/<stem>.png --out work/glm_chat [--no-profile]
   ```
4. **Figures** — detect/crop hand-drawn figures + label OCR (local VLM):
   ```bash
   python -m pipeline.figures work/pages/<stem>.png
   ```
5. **Draft** — merge two transcripts, flag numeric/ID disagreements, embed figures:
   ```bash
   python -m pipeline.draft work/qwen/<stem>.md work/glm_chat/<stem>.md \
       --figures work/assets/<stem>.figures.json
   ```
6. **Batch** — full loop with resume (skips existing outputs; GLM auto-degrades):
   ```bash
   python -m pipeline.batch [--start N] [--limit N] [--no-glm]
   ```
7. **Assemble** — book-level draft with page anchors:
   ```bash
   python -m pipeline.assemble "<source stem>"
   ```
8. **Tidy** — structured note (second track); local model by default:
   ```bash
   python -m pipeline.tidy work/drafts/<stem>.md --local
   ```
9. **Consensus / CER tools**:
   ```bash
   python -m pipeline.consensus a.md b.md
   python -m pipeline.score ref.md hyp.md
   ```

## Draft format

- `【待确认：本地 X / GLM Y】` — the two engines disagree on numbers/IDs in this line. Verify against the page image, fix the text, delete the marker.
- `> [参考] GLM 独有数字/编号行…` — possible omissions from the local engine.
- `> [旁注] …` — margin/edge annotations.
- `[[FIGURE: …]]` becomes `![desc](../assets/...png)` + a caption when figure JSON is supplied.
- `work/qwen/<stem>.raw.md` keeps the pre-postfix model output for audit.

## Non-negotiable transcription rules (enforced by prompt)

- Numbers, units, formulas, sample IDs: literal; never convert or "correct".
- Unreadable single char → `[?]`; unreadable line → `<!-- unrecognized line -->`.
- Crossed-out content omitted; caret insertions folded into position.
- Printed templates (memo header, ruled lines, page numbers) ignored.
- Margin notes preserved as `> [旁注] …`.

## Known failure classes

- `~/` slash written like a vertical stroke → read as `~1`/`~10` (context rules fix this).
- Dense numeric lines (20 vs 200, 60 vs 100): capture is fine on isolated glyphs; errors come from dense layout — rely on the consensus flags.
- `≈` vs `x`, `‖` vs `11`, `x` vs `χ`, Σ/∑, stacked `max_{a≤x≤b}` subscripts — prompt hints only; not safe to auto-replace.
- Scanned pages with sketches: run `pipeline.figures` when a transcript contains `[[FIGURE]]`.

## Cost / time baselines

- Local: ~15–25 s/page (8B VLM, 16 GB GPU); free.
- GLM chat: ~30–60 s/page; a few CNY per thousand pages.
- Figures: one detect call per page + one label call per crop (local GPU).