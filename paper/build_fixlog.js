const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle, AlignmentType, HeadingLevel } = require("docx");
const F = "Calibri", W = 15398 - 2 * 1000; // A4 landscape text width
const b = { style: BorderStyle.SINGLE, size: 4, color: "999999" };
const cell = (t, w, hdr, fill) => new TableCell({ width: { size: w, type: WidthType.DXA }, borders: { top: b, bottom: b, left: b, right: b },
  shading: hdr ? { type: ShadingType.CLEAR, fill: "DCE6F2", color: "auto" } : fill ? { type: ShadingType.CLEAR, fill, color: "auto" } : undefined,
  margins: { top: 40, bottom: 40, left: 80, right: 80 },
  children: [new Paragraph({ children: [new TextRun({ text: t, font: F, size: 18, bold: hdr })] })] });
const widths = [400, 3000, 1700, 6100, 2198];
const STATUS = { "Fixed": "E2F0D9", "Partly fixed": "FFF2CC", "Needs you": "FCE4D6", "Not fixable without a study": "F2F2F2" };
const rows = [
  ["Editor", "Lacks empirical validation; no evidence of educational effectiveness", "Technical validation added (implementation, adversarial filter test, ablation, latency). Educational effectiveness still untested: needs the classroom trial in Sec 7.", "Partly fixed"],
  ["Editor, R4", "Unsupported claims", "Every number is generated from code and inserted automatically; all claims about other systems checked against their papers; claims about unbuilt parts removed.", "Fixed"],
  ["Editor, R4", "Citation reliability", "All 24 references checked against publisher, DOI or arXiv records; unverifiable details (Roest DOI/pages, CodeHelp article no.) removed; every citation matched to the list.", "Fixed"],
  ["Editor, R4", "AI-generated content without adequate verification", "AI-use declaration added; all numbers reproducible from code; second line-by-line audit done. Authors must still verify and confirm.", "Needs you"],
  ["R3", "No evidence mechanisms work or behave robustly", "Filter: 110/120 in scope, 55/60 held-out, 0 false positives, per-stage ablation. Hints and validation gate not implemented, so not tested.", "Partly fixed"],
  ["R3", "Related guarded systems already evaluated; scientific advance unclear", "Novelty narrowed to deterministic release decision + contribution gating; CodeHelp corrected, CodeAid added; Table 1 limited to stated facts.", "Fixed"],
  ["R3", "Publishable after implementation and empirical evaluation showing advance over existing approaches", "Implementation done. Head-to-head with CodeHelp/CodeAid and learner evaluation not done.", "Not fixable without a study"],
  ["R4", "Not shown that the Interceptor can reliably suppress code", "Shown for executable code on an author-built set; limits (A8, verbalised, pseudocode) reported.", "Fixed"],
  ["R4", "Not shown that hints are correct or pedagogically appropriate", "Needs a hint model plus instructor ratings.", "Not fixable without a study"],
  ["R4", "Not shown that control variables measure intended constructs", "Table 7 states what each does not measure; calibration needs learner data.", "Not fixable without a study"],
  ["R4", "Not shown that ThinkCode improves delayed learning or transfer", "Needs the trial.", "Not fixable without a study"],
  ["R4", "Executable implementation", "Released (classifier, analysis, 9-stage filter).", "Fixed"],
  ["R4", "Persistent artefacts and source data", "Scripts, per-item CSV, JSON, README, licence ready; you must deposit (GitHub + Zenodo DOI).", "Needs you"],
  ["R4", "Reproducible, current comparison with closest systems", "Fence-only and parser-only baselines plus ablation. No run of CodeHelp/CodeAid themselves.", "Partly fixed"],
  ["R4", "Adversarial evaluation of filter", "Done (15 strategies, ablation, held-out split).", "Fixed"],
  ["R4", "Expert evaluation of filter and hints", "Needs instructors.", "Not fixable without a study"],
  ["R4", "Empirical calibration of the model", "Needs data; model labelled as assumptions only.", "Not fixable without a study"],
  ["R4", "Completed human study with matched comparators and justified analysis", "Protocol only (3 arms, power analysis checked, mixed models).", "Not fixable without a study"],
  ["R4", "Remove reviewer-directed text", "Removed; checked by text search.", "Fixed"],
  ["R4", "Reconcile figures with claims", "All 6 figures regenerated from the same result files as the text.", "Fixed"],
  ["R4", "Document withdrawn earlier numbers for the editor", "Provenance statement lists every withdrawn item (450 ms, 75% reduction, ANOVA, participant results, borrowed terms) confirmed from the 18-08 revision; old Table 3 values referenced to the journal's copy of the original file.", "Fixed"],
  ["R4", "Disclose generative-AI use with human accountability", "Declaration in paper and provenance statement; must be completed truthfully.", "Needs you"],
  ["2nd audit", "Paper credited F6 with syntax-broken code; F3 and F7 claimed useful", "Ran per-stage ablation (new Table 6): F8 matters most, F3/F7 add no suppressed items. Text corrected.", "Fixed"],
  ["2nd audit", "Parser-only described as removing most code in every unfenced strategy", "Corrected: 84–88% on A3–A7/A12, little or none on A8–A11.", "Fixed"],
  ["2nd audit", "Hint-First r range stated as 0.86–0.88", "Corrected to 0.85–0.91 (true min/max).", "Fixed"],
  ["2nd audit", "Held-out tasks described as 'not inspected'", "Made precise: individual outputs not inspected; aggregate counts were visible.", "Fixed"],
  ["2nd audit", "'Substantive' and F6 definitions did not match code; unverifiable Kazemitabaar 2023 claim; 'three commands'", "All corrected to match code and sources.", "Fixed"],
];
const doc = new Document({ styles: { default: { document: { run: { font: F, size: 20 } } } },
  sections: [{ properties: { page: { size: { width: 11906, height: 16838, orientation: "landscape" }, margin: { top: 900, bottom: 900, left: 1000, right: 1000 } } },
    children: [
      new Paragraph({ children: [new TextRun({ text: "ThinkCode: fix log for the rejected Discover Applied Sciences submission", bold: true, size: 30, font: F })], spacing: { after: 120 } }),
      new Paragraph({ children: [new TextRun({ text: "Every point in the decision email (editor, R3, R4; R1 recommended acceptance), plus errors found in a second audit of the new manuscript. Items marked Not fixable without a study need real students or instructors; inventing them would repeat the original integrity problem.", font: F, size: 20 })], spacing: { after: 200 } }),
      new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: widths, rows: [
        new TableRow({ tableHeader: true, children: ["#", "Issue", "Raised by", "What was done", "Status"].map((h, i) => cell(h, widths[i], true)) }),
        ...rows.map((r, k) => new TableRow({ cantSplit: true, children: [cell(String(k + 1), widths[0]), cell(r[1], widths[1]), cell(r[0], widths[2]), cell(r[2], widths[3]), cell(r[3], widths[4], false, STATUS[r[3]])] })),
      ] }),
      new Paragraph({ children: [new TextRun({ text: "Before submitting", bold: true, size: 24, font: F })], spacing: { before: 300, after: 100 } }),
      ...[
        "1. In the cover letter, fill in date, journal name, article type, and the AI-use sentence for earlier versions.",
        "2. Push the thinkcode folder to GitHub, archive a release on Zenodo, and replace both highlighted placeholders with the URL and DOI.",
        "3. Every author re-runs the four commands in README.md and checks that the numbers match the paper.",
        "4. Confirm or correct the highlighted Author contributions and Use of generative AI statements. They must be true.",
        "5. All authors read the full manuscript and check every reference against the source.",
        "6. Reformat to the target venue's template. This version has no learner study, so prefer venues that accept tool/system papers with technical evaluation.",
      ].map((t) => new Paragraph({ children: [new TextRun({ text: t, font: F, size: 20 })], spacing: { after: 60 } })),
    ] }] });
Packer.toBuffer(doc).then((x) => { fs.writeFileSync(__dirname + "/ThinkCode_fix_log.docx", x); console.log("ok"); });
