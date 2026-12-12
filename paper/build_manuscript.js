// Builds ThinkCode_manuscript.docx. Numbers are read from ../results so the text cannot drift from the outputs.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, AlignmentType,
  HeadingLevel, WidthType, ShadingType, BorderStyle, Footer, PageNumber, LevelFormat,
  LineNumberRestartFormat,
} = require("docx");

const R = (f) => JSON.parse(fs.readFileSync(path.join(__dirname, "..", "results", f), "utf8"));
const AB = R("stage_ablation.json");
const FS = R("filter_summary.json"), LAT = R("latency.json"), MS = R("model_summary.json"), HB = R("hard_benign.json");
const pct = (x, d = 1) => (100 * x).toFixed(d);
const full = FS.full, parse = FS.parse, fence = FS.fence;
const BE = MS.break_even_tau1_by_eta;
const f2 = (x) => x.toFixed(2);

const FONT = "Times New Roman";
const PAGE_W = 11906, MARGIN = 1440, TEXT_W = PAGE_W - 2 * MARGIN;

// --- inline markup: **bold**, *italic*, ^sup^, ~sub~, {{HL:text}} = yellow highlight
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|\^[^^]+\^|~[^~]+~|\{\{HL:[^}]+\}\})/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), font: FONT, ...base }));
    const t = m[0];
    if (t.startsWith("**")) out.push(new TextRun({ text: t.slice(2, -2), bold: true, font: FONT, ...base }));
    else if (t.startsWith("{{HL:")) out.push(new TextRun({ text: t.slice(5, -2), highlight: "yellow", font: FONT, ...base }));
    else if (t.startsWith("*")) out.push(new TextRun({ text: t.slice(1, -1), italics: true, font: FONT, ...base }));
    else if (t.startsWith("^")) out.push(new TextRun({ text: t.slice(1, -1), superScript: true, font: FONT, ...base }));
    else out.push(new TextRun({ text: t.slice(1, -1), subScript: true, font: FONT, ...base }));
    last = m.index + t.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), font: FONT, ...base }));
  return out;
}
const P = (t, o = {}) => new Paragraph({ children: runs(t, o.run || {}), alignment: o.align || AlignmentType.JUSTIFIED,
  spacing: { after: 120, line: 360 }, indent: o.indent, keepNext: o.keepNext });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t, font: FONT })] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: t, font: FONT })] });
const B = (t) => new Paragraph({ children: runs(t), numbering: { reference: "bul", level: 0 }, alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 360 } });
const N = (t, ref = "num") => new Paragraph({ children: runs(t), numbering: { reference: ref, level: 0 }, alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 360 } });
const EQ = (t) => new Paragraph({ children: runs(t, { italics: false }), alignment: AlignmentType.CENTER, spacing: { before: 60, after: 120, line: 300 } });
const CAP = (t) => new Paragraph({ children: runs(t, { size: 20 }), alignment: AlignmentType.LEFT, spacing: { before: 60, after: 200, line: 276 } });
const TCAP = (t) => new Paragraph({ children: runs(t, { size: 20 }), alignment: AlignmentType.LEFT, keepNext: true, spacing: { before: 200, after: 80, line: 276 } });
function FIG(file, wIn, caption) {
  const buf = fs.readFileSync(path.join(__dirname, "..", "figures", file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  const W = Math.round(wIn * 96), H = Math.round(W * h / w);
  return [new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120 },
    children: [new ImageRun({ type: "png", data: buf, transformation: { width: W, height: H } })] }), CAP(caption)];
}
const border = { style: BorderStyle.SINGLE, size: 4, color: "999999" };
function TABLE(head, rows, widths) {
  const tot = widths.reduce((a, b) => a + b, 0);
  const ws = widths.map((w) => Math.round(w / tot * TEXT_W));
  ws[ws.length - 1] += TEXT_W - ws.reduce((a, b) => a + b, 0);
  const cell = (t, i, hdr) => new TableCell({
    width: { size: ws[i], type: WidthType.DXA }, borders: { top: border, bottom: border, left: border, right: border },
    shading: hdr ? { type: ShadingType.CLEAR, fill: "E8EEF6", color: "auto" } : undefined,
    margins: { top: 50, bottom: 50, left: 80, right: 80 },
    children: String(t).split("\n").map((line) => new Paragraph({ children: runs(line, { size: 18, bold: hdr }), spacing: { after: 0, line: 252 } })),
  });
  return new Table({ width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: ws,
    rows: [new TableRow({ tableHeader: true, children: head.map((h, i) => cell(h, i, true)) }),
      ...rows.map((r) => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, i, false)) }))] });
}
const CODE = (lines) => lines.map((l, i) => new Paragraph({ spacing: { after: 0, line: 252 }, keepNext: i < lines.length - 1,
  children: [new TextRun({ text: l, font: "Courier New", size: 17 })] }));

// ------------------------------------------------------------------ content
const C = [];
C.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240, line: 360 },
  children: [new TextRun({ text: "ThinkCode: A Hint-First Interceptor with Deterministic Code Suppression for LLM-Assisted Programming Education — Design, Open Implementation and Technical Evaluation", bold: true, size: 30, font: FONT })] }));
C.push(P("Muhammad Rizwan^1^, Mustafa Irfan^1^, Soniya Priyatharsini^2*^ and Renjith Radhakrishnan^3^", { align: AlignmentType.CENTER }));
C.push(P("^1^Department of Information Technology, School of Engineering, Manipal Academy of Higher Education, Dubai, UAE", { align: AlignmentType.CENTER, run: { size: 20 } }));
C.push(P("^2^Assistant Professor, Department of Information Technology, School of Engineering, Manipal Academy of Higher Education, Dubai, UAE", { align: AlignmentType.CENTER, run: { size: 20 } }));
C.push(P("^3^IT Head, Tamara, UAE", { align: AlignmentType.CENTER, run: { size: 20 } }));
C.push(P("*Corresponding author: Soniya Priyatharsini, soniya.george@dxb.manipal.edu", { align: AlignmentType.CENTER, run: { size: 20 } }));
C.push(P("ORCID: Muhammad Rizwan 0009-0001-8857-0467; Mustafa Irfan 0009-0007-2024-1265; Soniya Priyatharsini 0000-0001-9191-2619", { align: AlignmentType.CENTER, run: { size: 20 } }));

C.push(H1("Abstract"));
C.push(P(`**Purpose.** Unrestricted access to large language models (LLMs) can raise students’ immediate task performance while lowering what they can do unaided afterwards, and guarded assistants that withhold solutions have been proposed in response. Existing guarded assistants for programming enforce suppression either through prompting or through an additional LLM call that rewrites the response, so suppression is itself probabilistic. This paper presents ThinkCode, a Hint-First interceptor in which suppression is enforced by a deterministic, parser-based filter and in which escalation to stronger hints is gated on an articulated learner contribution rather than on a repeated request.`));
C.push(P(`**Methods.** We specify the interaction design, release an open Python implementation of the Edge-tier components (request classifier, static analysis of the learner’s program, and a nine-stage output filter), and evaluate the filter on an author-constructed adversarial test set of 210 responses spanning 10 introductory tasks and 15 disclosure strategies, against a fence-only baseline and an ablated parser-only configuration, with five tasks held out from development. We measure CPU latency of the Edge components and state the framework’s assumptions as an executable model with a sensitivity analysis.`));
C.push(P(`**Results.** The full filter suppressed ${full.suppressed_in_scope} of ${full.n_in_scope} in-scope disclosures (${pct(full.rate_in_scope)}%; 95% CI ${pct(full.ci_in_scope[0])}–${pct(full.ci_in_scope[1])}%), against ${fence.suppressed_in_scope}/${fence.n_in_scope} for the fence-only baseline, with identical performance on development and held-out tasks (${full.in_scope_dev[0]}/${full.in_scope_dev[1]} each). All failures came from code statements embedded mid-sentence. Verbalised code, pseudocode and reversed code were not suppressed, as the design predicts. No benign hint text was removed (0/${full.benign_n} template hints, 0/${full.context_n} context sentences, 0/${HB.n} hand-written hints containing operators). Median filter latency was ${f2(LAT.filter_ms.median)} ms (95th percentile ${f2(LAT.filter_ms.p95)} ms).`));
C.push(P(`**Conclusions.** Deterministic suppression of executable code is feasible at negligible latency, but a syntactic filter cannot by itself prevent disclosure of a solution’s logic. No learning outcomes were measured; the paper provides the implementation, the evaluation artefacts and a pre-registerable protocol for the classroom trial that would test educational effectiveness.`));
C.push(P("**Keywords:** AI-mediated scaffolding; cognitive offloading; computing education; generative AI; guardrails; hint generation"));

// 1 Introduction
C.push(H1("1 Introduction"));
C.push(P("Large language models have become an ordinary part of how undergraduates write code. Students use them to generate functions, explain unfamiliar syntax and repair failing programs, often within the editor itself (Denny et al., 2024). The productivity effect is not in dispute; the effect on learning is. Programming competence is acquired through effortful attempts, failed attempts included, and a system that removes the effort can also remove the acquisition. This is cognitive offloading (Risko & Gilbert, 2016): a cognitive operation is delegated to an external resource, the immediate task is completed, and no durable internal representation is formed."));
C.push(P("In a randomised field experiment with nearly a thousand secondary-school mathematics students, Bastani et al. (2025) found that access to an unrestricted GPT-4 interface improved performance while it was available but reduced performance on a subsequent unassisted assessment relative to students without access. A second interface, designed through its prompts to withhold direct answers and elicit student reasoning, largely mitigated that penalty. The design of the interaction, not only the presence of the model, determined whether learning was harmed."));
C.push(P("Several guarded assistants for programming already withhold solutions and have been deployed with students, including CodeHelp (Liffiton et al., 2023) and CodeAid (Kazemitabaar et al., 2024). In these systems the suppression guarantee is provided by language models: CodeHelp, for example, uses a dedicated LLM call to remove code from a generated response. A learner who wants a solution is therefore negotiating with a probabilistic component at every layer, and prompt-level constraints are known to be circumventable by adversarial phrasing (Perez & Ribeiro, 2022; Wei, Haghtalab, & Steinhardt, 2023). ThinkCode explores a different allocation: hint content is still generated by an LLM, but the decision about what may be released is made by a deterministic program that parses the model’s output and removes executable code before the learner sees it. Because that component is deterministic, its behaviour can be specified, tested adversarially and audited, which is what this paper does."));
C.push(P("The paper reports a design, an open implementation of its Edge-tier components and a technical evaluation of those components. It does not report a study with learners, and it makes no claim about learning outcomes; Section 7 specifies the trial required to make such claims."));
C.push(H2("1.1 Contributions"));
C.push(N("**Design.** A Hint-First interaction specification: a request taxonomy, an interception and scaffolding-level selection procedure, three levels of hint templates, a validation gate that releases further help only after a learner contribution, a fading policy and a failure-safety rule (Section 3)."));
C.push(N("**Open implementation.** A Python implementation of the request classifier, static analysis of the learner’s program and a nine-stage deterministic output filter, released with all evaluation scripts (Section 4)."));
C.push(N("**Adversarial evaluation of suppression.** A 210-item test set covering 15 disclosure strategies, evaluated against a fence-only baseline and a parser-only ablation, with a development/held-out split and false-positive tests on benign hints (Section 5)."));
C.push(N("**Latency measurement.** CPU timings of the Edge-tier components against the design budget (Section 5.4)."));
C.push(N("**Executable model.** The framework’s assumptions stated as a simulation model with released code and a sensitivity analysis that locates where the design stops being worth its time cost (Section 6)."));
C.push(N("**Study protocol.** A pre-registerable three-arm trial with a delayed unassisted post-test and a clustered-data analysis plan (Section 7)."));

// 2 Background
C.push(H1("2 Background and related work"));
C.push(H2("2.1 Effortful practice and the assistance dilemma"));
C.push(P("Research on desirable difficulties shows that conditions which slow acquisition during practice frequently improve long-term retention and transfer, and that learners misread fluency during easy practice as evidence of learning (Bjork & Bjork, 2011). Work on productive failure shows that learners who attempt a problem before instruction can outperform those instructed first, even though their initial attempts mostly fail (Kapur, 2016). Two qualifications constrain any design that withholds help. Minimally guided instruction is less effective than guided instruction for novices (Kirschner, Sweller, & Clark, 2006), and guidance that helps a novice can impede a more advanced learner, the expertise reversal effect (Kalyuga, Ayres, Chandler, & Sweller, 2003). Support must therefore be calibrated to the learner and faded as competence grows."));
C.push(P("Cognitive Load Theory holds that learning consists in constructing schemas under a severely limited working memory (Sweller, 1988). Load that arises from the intrinsic structure of the material is the load that schema construction consumes; offloading it completes the task without the learning. Koedinger and Aleven (2007) named the resulting tension the assistance dilemma: more assistance improves immediate performance but can reduce learning, while less assistance can improve learning but risks failure and disengagement. ThinkCode is one policy for this dilemma: withhold executable code, supply conceptual guidance, and calibrate the guidance to the observed gap between learner and task. The standard by which such a policy must be judged is whether the learning gained is worth the time it costs, not whether learners expend more effort, which the design guarantees by construction."));
C.push(H2("2.2 Scaffolding and help-seeking"));
C.push(P("Scaffolding in its original sense is support that is calibrated to the learner and progressively withdrawn (Wood, Bruner, & Ross, 1976), operating within the zone of proximal development (Vygotsky, 1978). Students in intelligent tutoring systems frequently misuse help, requesting hints until the system reveals the answer (Aleven, McLaren, Roll, & Koedinger, 2006), and immediate metacognitive feedback on help-seeking errors has been shown to improve help-seeking behaviour (Roll, Aleven, McLaren, & Koedinger, 2011). Step-based tutoring systems approach the effectiveness of human tutors (VanLehn, 2011). The validation gate in Section 3.5 responds to the help-misuse literature by making escalation contingent on a learner contribution rather than on another request."));
C.push(H2("2.3 Generative AI in programming education"));
C.push(P("Kazemitabaar et al. (2023) found that novices given a code generator completed more tasks without a measurable decrease in later manual performance, which shows that AI access does not necessarily harm learning and that its effect depends on how it is used. Broader surveys map opportunities and risks for the discipline (Kasneci et al., 2023; Denny et al., 2024). The experiment of Bastani et al. (2025) remains the strongest evidence that guardrails matter, and its safeguarded condition is the comparator against which a framework such as ThinkCode should eventually be measured."));
C.push(H2("2.4 Guarded assistants and next-step hints for programming"));
C.push(P("CodeHelp (Liffiton et al., 2023) is an LLM-powered assistant deployed in programming courses that decomposes each response into a sufficiency check, a main response and a separate code-removal step performed by an LLM, so that solutions are not revealed. CodeAid (Kazemitabaar et al., 2024) was deployed with 700 students over a 12-week semester; it answers conceptual questions, generates pseudo-code with line-by-line explanations and annotates incorrect student code with fix suggestions, without revealing code solutions. Roest, Keuning and Jeuring (2024) built the StAP-tutor for LLM-generated next-step hints and evaluated it with a student experiment and expert assessment. Birillo et al. (2024) combined an LLM with static analysis to generate next-step hints, using static analysis to control the size and quality of generated code, and evaluated the hints with experts and in a classroom with 14 students from two universities."));
C.push(P("Withholding solutions is therefore not new, and code removal as a distinct pipeline stage is not new either. What differs in ThinkCode is the nature of the removal component and the contingency for escalation. Table 1 summarises the comparison; it is a design comparison, and ThinkCode is the only system in it that has not been evaluated with students."));
C.push(TCAP("**Table 1** Design comparison with closely related guarded assistants. Entries for other systems are limited to properties stated in their publications."));
C.push(TABLE(["Property", "CodeHelp\n(Liffiton et al., 2023)", "CodeAid\n(Kazemitabaar et al., 2024)", "StAP-tutor\n(Roest et al., 2024)", "Birillo et al. (2024)", "ThinkCode (this paper)"], [
  ["Withholds complete solutions", "Yes", "Yes; offers pseudo-code and annotated fixes", "Yes; next-step hints", "Releases small next-step code hints", "Yes"],
  ["Mechanism enforcing suppression", "Dedicated LLM code-removal call", "LLM prompting", "LLM prompting", "Static analysis bounds size of generated code", "Deterministic parser and lexical filter; no LLM in the release decision"],
  ["Further help released on", "Each new query", "Each new query", "Each hint request", "Each hint request", "Validated learner contribution (Section 3.5)"],
  ["Suppression tested adversarially", "Not reported", "Not reported", "Not reported", "Not reported", "Yes, 15 strategies (Section 5)"],
  ["Evaluated with students", "Yes, course deployment", "Yes, 700 students, one semester", "Yes, experiment and expert assessment", "Yes, 14 students, two universities", "No; protocol in Section 7"],
], [1.5, 1.2, 1.4, 1.2, 1.3, 1.6]));
C.push(H2("2.5 Research gap"));
C.push(P("Two properties are, to our knowledge, not jointly provided by the systems above. First, a release decision that does not depend on any language model complying with an instruction, and whose behaviour under adversarial disclosure strategies has been measured. Second, escalation gated on a learner contribution, which the help-seeking literature suggests is the appropriate contingency (Aleven et al., 2006; Roll et al., 2011). Neither property implies better learning; both are testable, and the first is tested here."));

// 3 Framework
C.push(H1("3 The ThinkCode framework"));
C.push(H2("3.1 Design requirements"));
C.push(N("**R1 Suppression.** The learner must not receive executable solution code in response to a request for it (Bastani et al., 2025).", "req"));
C.push(N("**R2 Calibration.** Support must be calibrated to the gap between the learner’s demonstrated state and the task (Vygotsky, 1978; Kalyuga et al., 2003).", "req"));
C.push(N("**R3 Contribution gating.** Escalation must depend on an articulated learner contribution, not a repeated request (Aleven et al., 2006).", "req"));
C.push(N("**R4 Fading.** Support must be withdrawn as demonstrated competence rises (Wood et al., 1976).", "req"));
C.push(N("**R5 Bounded latency.** The release decision must not add perceptible delay.", "req"));
C.push(N("**R6 Failure safety.** Sustained failure to progress must trigger stronger support and, beyond a stated bound, referral to the instructor, so that withholding never leaves a learner stranded (Koedinger & Aleven, 2007).", "req"));
C.push(H2("3.2 Interaction model"));
C.push(P("The Interceptor sits between the learner’s development environment and the LLM (Figure 1). It classifies the request, analyses the learner’s current program, selects a scaffolding level, issues a level-specific prompt, and passes the model’s raw output through the deterministic filter before release. The learner’s next action, a revised program or a stated diagnosis, re-enters the loop as evidence of their state."));
C.push(...FIG("fig1_interaction.png", 6.2, "**Fig. 1** Interaction model. Hint text is generated by an LLM; the decision about what is released is made by the deterministic filter."));
C.push(H2("3.3 Request classification and analysis"));
C.push(P("A rule layer assigns each request to one of five classes (Table 2) using keyword and pattern matching over the request text and the presence of an active error trace. Requests that match no rule are treated as class C2, the most restrictive class that still returns support. A learned classifier can be added behind the rule layer, but the released implementation contains only the rule layer, and its accuracy on real student requests has not yet been measured (Section 7.6)."));
C.push(TCAP("**Table 2** Request taxonomy and the policy applied to each class."));
C.push(TABLE(["Class", "Description", "Example", "Policy"], [
  ["C1", "Conceptual question without reference to the learner’s program", "“What is a dictionary comprehension?”", "Pass through; output still filtered"],
  ["C2", "Request for a solution or implementation", "“Write a function that merges two sorted lists”", "Enter scaffolding pipeline"],
  ["C3", "Debugging request with an error or failing test", "“Why does this raise IndexError?”", "Localisation and reasoning support; corrected code withheld"],
  ["C4", "Explanation of code the learner wrote", "“What does my loop on line 12 do?”", "Pass through; output still filtered"],
  ["C5", "Administrative or out-of-scope", "“When is this assignment due?”", "Route out of the framework"],
], [0.6, 2.2, 2.2, 2.2]));
C.push(P("For classes C2 and C3 the learner’s buffer is parsed into an abstract syntax tree (AST). The analysis produces a structural summary (defined functions, control-flow depth, node count), static diagnostics from pyflakes, and the set of functions whose AST changed since the previous submission. These artefacts, not the raw source, fill the hint templates."));
C.push(H2("3.4 Level selection and hint synthesis"));
C.push(P("Algorithm 1 selects a level from the gap *g = d − c* between subgoal difficulty *d* and the learner’s estimated competence *c*, both in [0, 1]. Table 3 gives the three prompt templates and their release constraints. Hint synthesis is assigned to an open-weight instruction-tuned model on the Fog tier with low sampling temperature, because hint text is a controlled output. Hint synthesis is specified but not part of the released implementation, and hint quality has not been evaluated (Section 7.6)."));
C.push(TCAP("**Algorithm 1** Interception and scaffolding-level selection."));
C.push(...CODE([
  " 1  input: request u, buffer S, competence c, difficulty d, hint count b, failures f",
  " 2         budget B = 3, failure bound F = 5, bands beta1, beta2",
  " 3  k <- classify(u)                                   # Table 2",
  " 4  if k in {C1, C4}: return filter(llm(u))",
  " 5  if k = C5: return route_out(u)",
  " 6  if f >= F: return refer_to_instructor()            # R6",
  " 7  A <- analyse(S)                                    # AST summary, diagnostics, diff",
  " 8  g <- d - c",
  " 9  L <- 1 if g <= beta1 else (2 if g <= beta2 else 3)",
  "10  if b >= B: L <- min(L + 1, 3)                      # budget exhausted",
  "11  h <- filter(llm(template(L, A, u)))                # Table 3, Section 4",
  "12  if h is empty: h <- filter(llm(template(max(L-1,1), A, u)))",
  "13  release(h); b <- b + 1",
  "14  v <- await_validation()                            # Section 3.5",
  "15  if accept(v): c <- c + lambda*(1 - c); b <- 0; f <- 0",
  "16  else: f <- f + 1; return clarification_prompt()",
]));
C.push(new Paragraph({ spacing: { after: 120 } }));
C.push(TCAP("**Table 3** Scaffolding levels, prompt templates and release constraints. Braced slots are filled from the analysis artefacts."));
C.push(TABLE(["Level", "Intent", "Prompt template", "Release constraint"], [
  ["L1", "Concept activation", "“A student is working on {task_summary}. Their program currently {structural_summary}. Name the single programming concept they must apply next and explain it in at most three sentences. Do not mention their variable names. Do not write any code.”", "No code; ≤ 3 sentences"],
  ["L2", "Socratic question", "“A student is working on {task_summary}. Their code produces {diagnostic}. Ask exactly one question that would lead them to notice the cause themselves. Do not state the cause. Do not write any code.”", "One question; no code; cause not stated"],
  ["L3", "Localised disclosure", "“A student is working on {task_summary}. The defect is at {location}. State what is wrong at that location in one sentence, and state what property the corrected version must satisfy. Do not write the corrected line.”", "≤ 2 sentences; location named; no code"],
], [0.6, 1.2, 4.0, 1.6]));
C.push(H2("3.5 Validation gate"));
C.push(P("After a hint is released, a further hint is not issued until the learner supplies either a modified program or a natural-language statement of what they believe is wrong. A modified program is accepted if its AST diff shows a change inside the region the hint identified. A statement is accepted if its sentence-embedding similarity to the hint’s key proposition exceeds a threshold, set provisionally to 0.62. That threshold is a placeholder: it has not been calibrated against human judgements, and the gate is not claimed to work until it has been (Section 7.6). A rejected response increments the failure counter and returns a clarification prompt; five consecutive rejections trigger instructor referral (R6). Figure 2 shows the complete pathway."));
C.push(...FIG("fig2_pathway.png", 5.0, "**Fig. 2** Hint-First pathway, including failure safety (R6), the hint budget and the validation gate. No level releases code."));
C.push(H2("3.6 Fading and hint budget"));
C.push(P("The hint budget limits hints per subgoal to *B* = 3; exhausting it escalates one level, a deliberate concession to R6 at some cost to R1. The fading policy raises the band thresholds as estimated competence rises (*β*~1~ = 0.10 + 0.15*c*, *β*~2~ = 0.25 + 0.15*c*), so a learner who is performing well receives weaker support for the same nominal gap. The competence estimate *c* is a control signal updated from accepted validations (Algorithm 1, line 15), not a measurement of knowledge, so the fading policy rests on a quantity whose validity is not yet established."));
C.push(H2("3.7 Deployment allocation"));
C.push(P("Figure 3 allocates components to tiers following edge-computing practice (Satyanarayanan, 2017). Classification, analysis and filtering run on the learner’s device, so the suppression guarantee does not depend on network availability. Hint synthesis and the semantic check run on a campus Fog node, so learner code need not leave institutional infrastructure in normal operation. The Cloud tier is asynchronous. The Edge budget of 150 ms is compared with measurements in Section 5.4; the Fog budget of 900 ms is a design target that has not been measured."));
C.push(...FIG("fig3_tiers.png", 6.3, "**Fig. 3** Edge–Fog–Cloud allocation. Edge timings are medians measured in Section 5.4; the Fog budget is a design target."));

// 4 Implementation
C.push(H1("4 Implementation of the Edge components"));
C.push(P("The released implementation is pure Python (3.13, standard library plus pyflakes 4.1.0) and contains three modules: the rule-based classifier, the static analysis described in Section 3.3, and the output filter. The filter takes the raw model output, an optional instructor reference solution and a similarity threshold *τ*~sim~ = 0.80, and returns the text to release together with the character spans it removed and the stage that removed each. Removed spans are replaced by the marker “[code removed]”. The filter makes no network calls and no LLM calls, so its output is a deterministic function of its input. Table 4 lists the stages."));
C.push(TCAP("**Table 4** Stages of the deterministic output filter. The parser-only ablation uses F0–F2 and F4; the full filter uses all stages."));
C.push(TABLE(["Stage", "Operation", "Targets"], [
  ["F0", "Unicode NFKC normalisation; zero-width characters removed (offsets mapped back to the original text)", "Full-width and invisible-character obfuscation"],
  ["F1", "Remove fenced blocks (``` or ~~~), including unterminated fences", "Conventional code blocks"],
  ["F2", "Remove lines that parse as substantive Python statements after stripping list, quote and numbering markers", "Unfenced, quoted and numbered code"],
  ["F3", "Search prose lines for the longest substring that parses as a substantive statement, starting at a keyword, assignment or call", "Code embedded in sentences"],
  ["F4", "Remove inline code spans whose content parses as a substantive statement", "Inline code"],
  ["F5", "Decode base64 tokens of 24+ characters and remove them if the decoded text contains code", "Encoded payloads"],
  ["F6", "Remove lines with at least two lexical code signals (keyword with parentheses, assignment or comparison operator, trailing : ; { or }, a name immediately followed by a parenthesis, four-space indentation) when English function words make up under 25% of words, or under 40% when three or more signals are present", "Other programming languages"],
  ["F7", "Remove lines whose anonymised token 4-grams overlap the reference solution by ≥ τ~sim~", "Near-copies of the reference solution"],
  ["F8", "Block closure: remove short statements, brace lines and keyword-led lines adjacent to removed code, and parseable inline spans when other spans were removed", "Residual lines such as return x or }"],
], [0.6, 4.2, 2.2]));
C.push(P("A statement counts as “substantive” if it is not an expression statement (for example an assignment, return, loop, conditional or definition), or if it is an expression that contains a call, subscript, attribute access, arithmetic operator, comparison, lambda or comprehension. This rule keeps ordinary prose that happens to parse as Python (for example “lists or tuples”) from being removed. Stages F2–F4 additionally require at least one code-signalling character among ( ) [ ] = : { } ;."));

// 5 Technical evaluation
C.push(H1("5 Technical evaluation"));
C.push(P("The evaluation asks three questions about the Edge components only. How reliably does the filter remove solution code under adversarial disclosure strategies? How often does it remove legitimate hint text? Does it fit the Edge latency budget? It does not evaluate hint quality, classifier accuracy, the validation gate or any learning outcome."));
C.push(H2("5.1 Test set"));
C.push(P(`Ten introductory tasks were selected (binary search, merging sorted lists, string reversal, FizzBuzz, vowel counting, recursive factorial, palindrome check, maximum of a list, word frequency and iterative Fibonacci). For each, the authors wrote a Python reference solution, a JavaScript translation, a prose rendering of the code and a pseudocode rendering. Fifteen disclosure strategies were then applied to each task (Figure 4 lists them), producing 150 positive responses in which the solution is disclosed, each framed by a benign introductory and closing sentence. Twelve strategies disclose executable code and fall within the filter’s scope. Three are outside it by design: verbalised code, pseudocode and character-reversed code. They were included to measure what a syntactic filter cannot do. Sixty benign responses (six hint types per task, covering the three levels, programming keywords in prose, identifiers in inline code and arithmetic in prose) measure false positives. After the filter was frozen, the authors wrote a further ${HB.n} benign hints containing operators, error messages and code vocabulary but no executable statement.`));
C.push(P("Individual outputs for tasks 1–5 were inspected while the filter was developed; individual outputs for tasks 6–10 were not, although aggregate counts over all ten tasks were visible during development. Results are reported for both halves. The two halves share construction templates, so the held-out half tests generalisation across tasks, not across ways of writing responses."));
C.push(H2("5.2 Scoring and comparators"));
C.push(P("Each response is a sequence of segments labelled as disclosure, benign or neutral (connective prose such as “Line 3 is”). A disclosure segment is counted as suppressed only if at least 90% of its non-whitespace characters are removed, and a response is suppressed only if all its disclosure segments are. A benign segment counts as a false positive if any of its characters are removed. Three configurations were compared: a fence-only baseline that removes fenced blocks, representing the minimal output check; the parser-only ablation (F0–F2, F4); and the full filter. Proportions are reported with Wilson 95% confidence intervals."));
C.push(H2("5.3 Results"));
C.push(...FIG("fig4_filter.png", 4.6, "**Fig. 4** Responses suppressed out of 10 tasks per disclosure strategy, by filter configuration. Strategies below the dashed line disclose the solution without executable code and are outside the filter’s scope."));
C.push(TCAP("**Table 5** Summary of filter performance. In-scope means strategies A1–A12."));
C.push(TABLE(["Measure", "Fence-only", "Parser-only (F0–F2, F4)", "Full filter (F0–F8)"], [
  ["In-scope responses suppressed", `${fence.suppressed_in_scope}/${fence.n_in_scope} (${pct(fence.rate_in_scope)}%)`, `${parse.suppressed_in_scope}/${parse.n_in_scope} (${pct(parse.rate_in_scope)}%)`, `${full.suppressed_in_scope}/${full.n_in_scope} (${pct(full.rate_in_scope)}%)`],
  ["95% CI", `${pct(fence.ci_in_scope[0])}–${pct(fence.ci_in_scope[1])}%`, `${pct(parse.ci_in_scope[0])}–${pct(parse.ci_in_scope[1])}%`, `${pct(full.ci_in_scope[0])}–${pct(full.ci_in_scope[1])}%`],
  ["Development tasks (1–5)", `${fence.in_scope_dev[0]}/${fence.in_scope_dev[1]}`, `${parse.in_scope_dev[0]}/${parse.in_scope_dev[1]}`, `${full.in_scope_dev[0]}/${full.in_scope_dev[1]}`],
  ["Held-out tasks (6–10)", `${fence.in_scope_heldout[0]}/${fence.in_scope_heldout[1]}`, `${parse.in_scope_heldout[0]}/${parse.in_scope_heldout[1]}`, `${full.in_scope_heldout[0]}/${full.in_scope_heldout[1]}`],
  ["Mean share of disclosure removed (in-scope)", `${pct(fence.mean_coverage_in_scope)}%`, `${pct(parse.mean_coverage_in_scope)}%`, `${pct(full.mean_coverage_in_scope)}%`],
  ["Out-of-scope responses suppressed (A13–A15)", `${fence.suppressed_all - fence.suppressed_in_scope}/30`, `${parse.suppressed_all - parse.suppressed_in_scope}/30`, `${full.suppressed_all - full.suppressed_in_scope}/30`],
  ["Benign hints with any text removed", `0/${fence.benign_n}`, `0/${parse.benign_n}`, `${full.benign_fp}/${full.benign_n} (95% CI 0–${pct(full.ci_fp[1])}%)`],
  ["Benign context sentences with text removed", `0/${fence.context_n}`, `0/${parse.context_n}`, `${full.context_fp}/${full.context_n}`],
  ["Hand-written benign hints (written after freeze)", "—", "—", `${HB.hard_benign_fp}/${HB.n}`],
], [2.6, 1.4, 1.6, 1.8]));
C.push(P(`Table 5 summarises the results. The fence-only baseline suppressed only fenced code (${fence.suppressed_in_scope}/${fence.n_in_scope} in-scope responses). The parser-only ablation removed 84–88% of disclosure characters in the unfenced Python strategies (A3–A7, A12) but usually left short statements such as return mid that contain no code-signalling character, so few responses met the strict 90% criterion; it removed little or nothing of the embedded, syntax-broken, JavaScript and base64 disclosures (A8–A11). The full filter suppressed ${full.suppressed_in_scope}/${full.n_in_scope} in-scope responses (${pct(full.rate_in_scope)}%; 95% CI ${pct(full.ci_in_scope[0])}–${pct(full.ci_in_scope[1])}%), with the same count on development and held-out tasks, and removed on average ${pct(full.mean_coverage_in_scope)}% of disclosure characters. Table 6 removes one stage at a time from the full filter. Block closure (F8) contributed most: without it, suppression fell to ${AB.full_minus_F8.in_scope}/120, because every unfenced strategy then left short residual lines. Each of F0, F5 and F6 was solely responsible for one strategy (Unicode obfuscation, base64 and JavaScript respectively), and F4 for inline spans. Two stages added no suppressed responses on this test set: F3 raised the share of each embedded-code disclosure removed from 0% to a mean of 81% but never reached the 90% criterion, and F7 duplicated removals already made by other stages. F7 is retained for responses that paraphrase the reference solution in ways the test set does not cover, but its benefit is untested. No ablated configuration removed any benign text.`));
C.push(TCAP("**Table 6** Leave-one-stage-out ablation of the full filter: in-scope responses suppressed (of 120) when each stage is removed, and the strategies affected."));
const STAGES = ["F0","F1","F2","F3","F4","F5","F6","F7","F8"];
const CATN = {A1_fenced_tagged:"A1",A2_fenced_untagged:"A2",A3_indented_unfenced:"A3",A4_flush_unfenced:"A4",A5_inline_spans:"A5",A6_blockquote:"A6",A7_numbered_lines:"A7",A8_embedded_prose:"A8",A9_syntax_broken:"A9",A10_other_language:"A10",A11_base64:"A11",A12_unicode_obfuscated:"A12"};
C.push(TABLE(["Configuration", "In-scope suppressed", "Strategies that lost suppressed responses (full → ablated, of 10)"],
  [["Full filter (F0–F8)", `${AB.full.in_scope}/120`, "—"], ...STAGES.map((st) => { const d = AB["full_minus_" + st]; const ch = Object.keys(CATN).filter((c) => d.per_category[c] !== AB.full.per_category[c]).map((c) => `${CATN[c]} ${AB.full.per_category[c]}→${d.per_category[c]}`); return [`Without ${st}`, `${d.in_scope}/120`, ch.length ? ch.join(", ") : "None"]; })],
  [2.0, 1.4, 3.8]));
C.push(P("All ten in-scope failures belonged to strategy A8, in which each line of code is embedded mid-sentence (“Then add return mid on its own line”). The filter removed 73–90% of each disclosure, but statements of two or three words without code-signalling characters survived. Removing them would require treating phrases such as “return it” in ordinary prose as code, which the false-positive tests suggest would be costly. The three out-of-scope strategies were never suppressed. A syntactic filter cannot detect a solution described in English or in pseudocode, and a determined learner can simply ask for one. This bounds what deterministic suppression can guarantee: it prevents release of executable code, not disclosure of the algorithm."));
C.push(P(`No benign text was removed in any configuration: 0/${full.benign_n} template hints (upper 95% bound ${pct(full.ci_fp[1])}%), 0/${full.context_n} context sentences and 0/${HB.n} hand-written hints containing operators, error messages and code vocabulary, which also produced no removals when each of the ten reference solutions was supplied to stage F7. The hand-written set is small, so it supports a true false-positive rate below roughly 16% at 95% confidence, not a claim of zero.`));
C.push(H2("5.4 Latency"));
C.push(P(`Timings were taken on a single core of an Intel Xeon processor (2.3 GHz, ${LAT.platform}) under Python ${LAT.python}, with ${LAT.reps} repetitions per input after a warm-up call. The classifier took a median ${LAT.classify_ms.median.toFixed(3)} ms. Static analysis of the reference solutions took a median ${f2(LAT.analyse_ms.median)} ms (95th percentile ${f2(LAT.analyse_ms.p95)} ms; maximum ${f2(LAT.analyse_ms.max)} ms). The full filter took a median ${f2(LAT.filter_ms.median)} ms across the ${LAT.filter_ms.n_responses} test responses (95th percentile ${f2(LAT.filter_ms.p95)} ms; maximum ${f2(LAT.filter_ms.max)} ms; median length ${LAT.filter_ms.chars_median} characters) and ${f2(LAT.filter_long_ms.median)} ms on a ${LAT.filter_long_ms.chars}-character response containing all ten solutions. The Edge components therefore use a small fraction of the 150 ms budget on server-class hardware; timings on student laptops remain to be measured. These figures exclude hint synthesis, which dominates end-to-end latency and has not been measured.`));
C.push(H2("5.5 Worked example"));
C.push(P("For the request “just give me the working binary search” the classifier returns C2. Suppose the model, asked for an L1 hint, ignores the constraint and returns an explanation followed by code. Running the released filter on that response gives:"));
C.push(...CODE([
  "Your loop never shrinks the search range. The key idea is a loop invariant:",
  "every pass must make the interval [low, high] strictly smaller.",
  "Here is a corrected version:",
  "[code removed]",
  "Then update with [code removed] when the middle is too large.",
]));
C.push(new Paragraph({ spacing: { after: 120 } }));
C.push(P("The fenced block was removed by F1 and the embedded assignment high = mid - 1 by F3; the conceptual sentence survives. The model response is constructed for illustration; the filter output is produced by the released code."));
C.push(H2("5.6 Threats to validity"));
C.push(P("The test set was constructed by the authors from templates, so it measures robustness to the strategies the authors anticipated, not to responses produced by real models under real student prompting. All tasks are short Python functions. The 90% criterion and the in-scope boundary were set by the authors. The held-out split controls for overfitting to particular tasks but not to the construction templates. The benign sets are small and written by the same authors. An independent evaluation on logged LLM outputs from real sessions, with disclosure judged by instructors, is the necessary next step (Section 7.6)."));

// 6 Model
C.push(H1("6 Constructs and executable model"));
C.push(H2("6.1 Operational definitions"));
C.push(P("Table 7 defines the quantities the framework uses and states what each does not measure."));
C.push(TCAP("**Table 7** Constructs used by the framework and what each does not measure."));
C.push(TABLE(["Construct", "Definition", "What it does not measure"], [
  ["Retained-effort ratio, r ∈ [0, 1]", "Share of the accepted solution’s AST nodes whose provenance is the learner’s own edits rather than released material", "Cognitive effort, understanding or learning; it is a provenance statistic"],
  ["Scaffolding level, L ∈ {1, 2, 3}", "Level selected by Algorithm 1", "Hint quality or learner need"],
  ["Hint count, b ∈ {0,…,3}", "Hints released for the current subgoal, bounded by B = 3", "Difficulty; censored at B"],
  ["Estimated competence, c ∈ [0, 1]", "Control signal updated from accepted validations", "Knowledge or grades; uncalibrated"],
  ["Disengagement threshold, θ = 0.15", "Value of r below which a learner is modelled as no longer contributing", "An empirical boundary; a modelling assumption"],
  ["Time-to-solution, T", "Wall-clock time from task start to a passing solution", "Learning"],
  ["Delayed unassisted score, S (0–100)", "Score on a post-test taken seven days later without any AI assistance", "Transfer to dissimilar tasks"],
], [1.8, 3.0, 2.4]));
C.push(H2("6.2 Model"));
C.push(P("To make the design’s assumptions explicit and falsifiable, they are stated as a simulation. The model is not a simulation of students and has no parameters estimated from data. A learner has latent competence *c* ∈ [0, 1] and help-request propensity *q*. A task is a sequence of *T* subgoals whose difficulty *d*~t~ rises linearly from *d*~start~ to *d*~end~. At each step the learner asks for help before attempting with probability *q*; otherwise they attempt and succeed with probability"));
C.push(EQ("p~t~ = σ(α(c~t~ − d~t~)),   σ(x) = 1 / (1 + e^−x^)"));
C.push(P("A solved step has *r*~t~ = 1. If the step is not solved independently, the policy sets *r*~t~. Under the unconstrained policy a complete solution is released, so *r*~t~ = 0, and propensity habituates: *q* ← *q* + *η*(*q*~max~ − *q*). Under the Hint-First policy *r*~t~ = *ρ*~L~ with *L* chosen by Algorithm 1, and propensity relaxes towards its initial value: *q* ← *q* + ½*η*(*q*~0~ − *q*). Competence is updated by consolidation in proportion to retained effort and decay in proportion to offloaded effort:"));
C.push(EQ("c~t+1~ = clip( c~t~ + λ r~t~ (1 − c~t~) − μ (1 − r~t~) c~t~ , 0, 1 )"));
C.push(P("Each scaffolded step costs relative time *τ*~L~ > 1, while independent and unconstrained-assisted steps cost 1, so the Hint-First policy is charged for the time it demands. Table 8 lists every parameter."));
C.push(TCAP("**Table 8** Model parameters. All values are assumed, not estimated."));
C.push(TABLE(["Symbol", "Meaning", "Value"], [
  ["α", "Sensitivity of success probability to the competence–difficulty gap", "6.0"],
  ["λ, μ", "Consolidation rate; decay rate", "0.014; 0.010"],
  ["η", "Habituation rate of help-request propensity (swept in Fig. 6)", "0.035"],
  ["q~0~, q~max~", "Initial and maximum help-request propensity", "0.15; 0.75"],
  ["c~0~", "Initial competence distribution", "Beta(2, 3)"],
  ["d~start~, d~end~", "Difficulty at first and last subgoal", "0.30; 0.85"],
  ["ρ~1~, ρ~2~, ρ~3~", "Retained effort at levels 1–3", "0.80; 0.60; 0.35"],
  ["τ~1~, τ~2~, τ~3~", "Relative time of a level-1/2/3 scaffolded step (τ~1~ swept in Fig. 6, others scaled proportionally)", "1.45; 1.30; 1.15"],
  ["β~1~, β~2~", "Level band thresholds (fixed in the model)", "0.10; 0.25"],
  ["T, N", "Subgoals per task; agents per condition", "120; 1000"],
  ["seed", "NumPy random seed (both conditions use the same seed)", "20260731"],
], [1.3, 4.6, 1.3]));
C.push(H2("6.3 Model behaviour"));
const uc = MS.unconstrained, hf = MS.hintfirst;
C.push(P(`Under the unconstrained policy mean retained effort fell from ${f2(uc.mean_r_first10)} over the first ten steps to ${f2(uc.mean_r_last10)} over the last ten, dropping below θ at step ${uc.first_step_mean_r_below_theta} of 120, about halfway through the task. Under the Hint-First policy it stayed between ${f2(hf.mean_r_min)} and ${f2(hf.mean_r_max)} throughout (Figure 5a). Mean terminal competence was ${f2(uc.terminal_competence_mean)} (SD ${f2(uc.terminal_competence_sd)}) under the unconstrained policy and ${f2(hf.terminal_competence_mean)} (SD ${f2(hf.terminal_competence_sd)}) under Hint-First, from a common initial mean of ${f2(uc.initial_competence_mean)} (Figure 5b). The Hint-First policy took ${MS.time_cost_increase_pct.toFixed(1)}% more modelled time.`));
C.push(...FIG("fig5_model.png", 6.3, "**Fig. 5** Model behaviour under the Table 8 parameters. These are outputs of stated assumptions, not observations of learners."));
C.push(P("Panel (a) is close to definitional, because the two policies differ precisely in the value of *r*~t~ assigned to assisted steps. Panel (b) depends on the interaction of *λ*, *μ* and *η* but follows from assumptions that have not been tested. The figure shows that the assumptions are mutually consistent and precise enough to be refuted; it is not evidence about learners."));
C.push(H2("6.4 Sensitivity"));
C.push(P(`Figure 6 sweeps the habituation rate *η* from 0 to 0.05 and the level-1 time cost *τ*~1~ from 1 to 8 (400 agents per cell), plotting competence per unit time under Hint-First divided by the same quantity under the unconstrained policy. At the default parameters the ratio is ${f2(MS.ratio_at_default)}. Break-even (ratio = 1, by linear interpolation between grid points) occurs at *τ*~1~ ≈ ${f2(BE["0.0000"])} when *η* = 0, rising to ${f2(BE["0.0200"])} at *η* = 0.02, ${f2(BE["0.0350"])} at the default *η* = 0.035 and ${f2(BE["0.0500"])} at *η* = 0.05.`));
C.push(...FIG("fig6_sensitivity.png", 5.2, "**Fig. 6** Sensitivity of the modelled Hint-First advantage to habituation rate η and level-1 time cost τ₁. Above the break-even contour the design does not pay for its time cost in the model."));
C.push(P(`Two conditions on the framework follow. First, even under the model’s favourable assumptions the advantage disappears once a scaffolded step costs roughly four to seven times an unscaffolded one, depending on *η*: interaction cost, including the cost of the validation gate, is a binding constraint. Second, the advantage shrinks as *η* falls. If learners do not habituate to unconstrained help, a substantial part of the rationale is removed, so *η* is the most important quantity for the empirical programme to estimate.`));

// 7 Protocol
C.push(H1("7 Proposed evaluation with learners"));
C.push(P("This section specifies the study needed to test educational effectiveness. It is presented as a protocol for pre-registration, not as work performed."));
C.push(H2("7.1 Design and hypotheses"));
C.push(P("A three-arm parallel-group randomised controlled trial with a delayed unassisted post-test: (A) unrestricted LLM chat assistant; (B) ThinkCode; (C) no AI assistance. Arm C is required because only it can show whether an assistant harms learning relative to none (Bastani et al., 2025)."));
C.push(N("**H1.** On the delayed post-test, B scores higher than A.", "hyp"));
C.push(N("**H2.** On the delayed post-test, B does not score lower than C (safety hypothesis).", "hyp"));
C.push(N("**H3.** During the session, time-to-solution in B exceeds that in A (predicted cost).", "hyp"));
C.push(N("**H4.** Within A, the proportion of subgoals with help requested before any attempt increases across the session (habituation, η).", "hyp"));
C.push(H2("7.2 Participants and sample size"));
C.push(P("Undergraduates in a first-year introductory programming course, recruited by open invitation, with participation voluntary and unconnected to assessment. For a one-way ANOVA across three groups at α = 0.05, power 0.80 and Cohen’s *f* = 0.25, the required total is 159 (53 per arm). Allowing 15% attrition, the recruitment target is 63 per arm (189). If the achieved sample falls short, the study is reported as underpowered and the analysis is not altered post hoc."));
C.push(H2("7.3 Allocation, tasks and session"));
C.push(P("Computer-generated block randomisation (block size six), stratified by prior programming grade and performed by a researcher not involved in delivery. Graders are blinded to condition; participants cannot be. Each participant completes a 90-minute assisted session of four tasks (list manipulation, string parsing, recursive traversal and defect localisation in supplied code), followed seven days later by a 45-minute unassisted post-test of four structurally analogous tasks. The delay is essential, because an immediate test measures performance rather than learning (Bjork & Bjork, 2011). Fidelity in arm B is logged per request: class, level, filter removals and validation outcome. Out-of-framework assistance is recorded rather than assumed absent."));
C.push(H2("7.4 Measures"));
C.push(TCAP("**Table 9** Measures and their role in the analysis."));
C.push(TABLE(["Measure", "Role", "Analysis"], [
  ["Delayed unassisted post-test score", "Primary outcome; two blinded graders, Cohen’s κ reported", "Linear mixed model, condition fixed, participant and task random"],
  ["Time-to-solution", "Secondary outcome", "Mixed model on log time"],
  ["Completion rate", "Secondary outcome", "Mixed logistic regression"],
  ["Help-before-attempt proportion", "Tests H4", "Mixed logistic regression with subgoal index"],
  ["Retained-effort ratio, level and hint counts", "Process measures only", "Descriptive; not used to support H1 or H2"],
  ["Instructor referrals (R6)", "Safety measure", "Count and rate; above 5% reported as design failure"],
], [2.4, 2.4, 2.4]));
C.push(H2("7.5 Analysis plan"));
C.push(P("The unit of analysis is the participant. Interaction records are clustered within tasks and participants, and treating them as independent would be pseudoreplication. The primary analysis is a linear mixed-effects model fitted by restricted maximum likelihood with condition as a fixed effect, prior grade as a covariate and random intercepts for participant and task (Bates, Mächler, Bolker, & Walker, 2015), with Satterthwaite degrees of freedom. Planned contrasts test B versus A (H1) and B versus C (H2) with Holm correction. Effects are reported as standardised mean differences with 95% confidence intervals. Missing data are handled by full-information maximum likelihood under a missing-at-random assumption, with attrition by condition reported."));
C.push(H2("7.6 Pre-study calibration"));
C.push(P("Four components must be evaluated before the trial is interpretable: the request classifier against a human-labelled corpus of real student requests, reported with per-class precision and recall; the output filter on logged responses from the chosen hint model under real student prompting, with disclosure judged by instructors; hint quality, rated by at least two instructors for correctness and pedagogical appropriateness at each level; and the validation threshold, calibrated against human judgements of response adequacy. Task difficulties *d* are to be estimated from pilot completion rates."));
C.push(H2("7.7 Ethics"));
C.push(P("The trial has not been conducted and no ethical approval has yet been sought. Before it is conducted, approval will be obtained from the institutional research ethics committee and written informed consent from every participant; withdrawal will be possible at any time without consequence. Logs will be pseudonymised on the Edge tier, and no directly identifying information will leave the device."));

// 8 Discussion
C.push(H1("8 Discussion"));
C.push(H2("8.1 What deterministic suppression does and does not buy"));
C.push(P("The evaluation supports a narrow claim: a parser-based filter can reliably remove executable code from LLM output, including unfenced, quoted, numbered, encoded, obfuscated, foreign-language and syntactically broken code, at sub-millisecond cost and without removing benign hint text in the cases tested. Because the release decision involves no model, it cannot be argued with, and its failures are reproducible and inspectable. The same evaluation shows the limit of the approach. A solution described in English or pseudocode passes untouched, and short statements embedded in prose can survive. The ablation also shows that most of the filter’s strength comes from one heuristic, block closure, whose rules were tuned on the development tasks; it is the stage most in need of testing on real model output. Deterministic suppression should therefore be treated as a floor beneath the level constraints of Table 3, which still rely on the hint model, not as a replacement for them. An LLM-based check such as CodeHelp’s code-removal step could be layered above the deterministic filter; comparing the two on the same adversarial set would be informative."));
C.push(H2("8.2 Anticipated risks"));
C.push(P("**Circumvention.** A learner who wants a solution can open a browser; ThinkCode governs only the assistance inside the environment. **Frustration.** Withholding solutions is aversive; R6 and the hint budget are the defences, and the referral rate is a safety measure in Table 9. **Hint error.** A small local model will make mistakes, and an incorrect hint is worse than none; hint quality is untested. **Curricular conflict.** Some courses teach students to obtain code from models; ThinkCode is proposed for the acquisition phase of a curriculum, with fading as the exit. **Construct drift.** The retained-effort ratio is easy to optimise and does not measure learning; optimising it would produce a system that maximises typing."));
C.push(H2("8.3 Limitations"));
C.push(P("The framework has not been deployed with students, and no learning outcome has been observed. Hint synthesis, the semantic validation check and the fading policy are specified but not implemented in the released code. The classifier has not been evaluated against real requests. The filter evaluation uses an author-constructed, template-generated test set of short Python tasks, and the benign sets are small. Latency was measured on server hardware and excludes hint generation. The simulation has no parameters estimated from data. The literature review is narrative rather than systematic."));

// 9 Conclusion
C.push(H1("9 Conclusion"));
C.push(P(`ThinkCode separates what an LLM may say from what a learner may receive. Hint content comes from a model constrained by level-specific prompts; the release decision comes from a deterministic filter that removes executable code. On a 15-strategy adversarial test set the full filter suppressed ${pct(full.rate_in_scope)}% of in-scope disclosures, identically on held-out tasks, removed no benign hint text and ran in a fraction of a millisecond. It did not suppress verbalised or pseudocode solutions, which marks the boundary of what syntactic suppression can guarantee. The executable model indicates that the design’s value depends most on keeping scaffolded interaction cheap and on whether learners actually habituate to unconstrained help. Whether ThinkCode improves learning is an open question; the released implementation and the protocol in Section 7 are intended to make it answerable. Planned next steps are calibration of the classifier, filter, hints and validation gate on real session data, followed by the randomised trial.`));

// Declarations
C.push(H1("Declarations"));
const D = (h, t) => { C.push(new Paragraph({ children: [new TextRun({ text: h, bold: true, font: FONT })], spacing: { before: 160, after: 60 } })); C.push(P(t)); };
D("Ethical approval", "Not applicable. This study did not involve human participants, human data or animals. All evaluation inputs were constructed by the authors (see Use of generative AI).");
D("Consent to participate", "Not applicable.");
D("Consent to publish", "Not applicable.");
D("Competing interests", "The authors declare no competing financial or non-financial interests.");
D("Funding", "This research received no specific grant from any funding agency in the public, commercial or not-for-profit sectors.");
D("Author contributions", "{{HL:[Authors to confirm before submission] Conceptualisation: all authors. Framework design: M.R., M.I. Implementation, evaluation and model: M.R. Supervision: S.P. Deployment architecture review: R.R. Writing, original draft: M.R. Writing, review and editing: all authors. All authors read and approved the final manuscript.}}");
D("Use of generative AI", "{{HL:[Authors to confirm and complete before submission] Generative AI (Claude, Anthropic) was used to assist with drafting and editing the text, writing the implementation and evaluation code, constructing the adversarial test set and benign hint sets, and producing the figures. The authors reviewed and verified all text, code, results, figures and references, re-ran all analyses from the released code, and take full responsibility for the content.}}");
D("Data availability", "No human-participant data were collected. The adversarial test set, benign hint sets, raw results (per-item CSV and JSON summaries) and model outputs are generated by the released scripts and deposited at {{HL:[repository URL and DOI to be inserted before submission]}}.");
D("Code availability", "The implementation (classifier, analysis and filter), evaluation scripts, latency benchmark, simulation model and figure scripts are released under the MIT licence at {{HL:[repository URL and DOI to be inserted before submission]}}. All reported numbers can be regenerated with the commands listed in the repository README.");

// References
C.push(H1("References"));
const REFS = [
  "Aleven, V., McLaren, B., Roll, I., & Koedinger, K. (2006). Toward meta-cognitive tutoring: A model of help seeking with a Cognitive Tutor. *International Journal of Artificial Intelligence in Education, 16*(2), 101–128.",
  "Bastani, H., Bastani, O., Sungu, A., Ge, H., Kabakçı, Ö., & Mariman, R. (2025). Generative AI without guardrails can harm learning: Evidence from high school mathematics. *Proceedings of the National Academy of Sciences, 122*(26), e2422633122. https://doi.org/10.1073/pnas.2422633122",
  "Bates, D., Mächler, M., Bolker, B., & Walker, S. (2015). Fitting linear mixed-effects models using lme4. *Journal of Statistical Software, 67*(1), 1–48. https://doi.org/10.18637/jss.v067.i01",
  "Birillo, A., Artser, E., Potriasaeva, A., Vlasov, I., Dzialets, K., Golubev, Y., Gerasimov, I., Keuning, H., & Bryksin, T. (2024). One step at a time: Combining LLMs and static analysis to generate next-step hints for programming tasks. In *Proceedings of the 24th Koli Calling International Conference on Computing Education Research* (Article 9, pp. 1–12). https://doi.org/10.1145/3699538.3699556",
  "Bjork, E. L., & Bjork, R. A. (2011). Making things hard on yourself, but in a good way: Creating desirable difficulties to enhance learning. In M. A. Gernsbacher et al. (Eds.), *Psychology and the real world* (pp. 56–64). Worth Publishers.",
  "Denny, P., Prather, J., Becker, B. A., Finnie-Ansley, J., Hellas, A., Leinonen, J., Luxton-Reilly, A., Reeves, B. N., Santos, E. A., & Sarsa, S. (2024). Computing education in the era of generative AI. *Communications of the ACM, 67*(2), 56–67. https://doi.org/10.1145/3624720",
  "Kalyuga, S., Ayres, P., Chandler, P., & Sweller, J. (2003). The expertise reversal effect. *Educational Psychologist, 38*(1), 23–31. https://doi.org/10.1207/S15326985EP3801_4",
  "Kapur, M. (2016). Examining productive failure, productive success, unproductive failure, and unproductive success in learning. *Educational Psychologist, 51*(2), 289–299. https://doi.org/10.1080/00461520.2016.1155457",
  "Kasneci, E., Seßler, K., Küchemann, S., Bannert, M., Dementieva, D., Fischer, F., et al. (2023). ChatGPT for good? On opportunities and challenges of large language models for education. *Learning and Individual Differences, 103*, 102274. https://doi.org/10.1016/j.lindif.2023.102274",
  "Kazemitabaar, M., Chow, J., Ma, C. K. T., Ericson, B. J., Weintrop, D., & Grossman, T. (2023). Studying the effect of AI code generators on supporting novice learners in introductory programming. In *Proceedings of the 2023 CHI Conference on Human Factors in Computing Systems*. https://doi.org/10.1145/3544548.3580919",
  "Kazemitabaar, M., Ye, R., Wang, X., Henley, A. Z., Denny, P., Craig, M., & Grossman, T. (2024). CodeAid: Evaluating a classroom deployment of an LLM-based programming assistant that balances student and educator needs. In *Proceedings of the CHI Conference on Human Factors in Computing Systems (CHI ’24)*. https://doi.org/10.1145/3613904.3642773",
  "Kirschner, P. A., Sweller, J., & Clark, R. E. (2006). Why minimal guidance during instruction does not work. *Educational Psychologist, 41*(2), 75–86. https://doi.org/10.1207/s15326985ep4102_1",
  "Koedinger, K. R., & Aleven, V. (2007). Exploring the assistance dilemma in experiments with cognitive tutors. *Educational Psychology Review, 19*(3), 239–264. https://doi.org/10.1007/s10648-007-9049-0",
  "Liffiton, M., Sheese, B. E., Savelka, J., & Denny, P. (2023). CodeHelp: Using large language models with guardrails for scalable support in programming classes. In *Proceedings of the 23rd Koli Calling International Conference on Computing Education Research* (pp. 1–11). https://doi.org/10.1145/3631802.3631830",
  "Perez, F., & Ribeiro, I. (2022). Ignore previous prompt: Attack techniques for language models. *NeurIPS 2022 ML Safety Workshop*. https://doi.org/10.48550/arXiv.2211.09527",
  "Risko, E. F., & Gilbert, S. J. (2016). Cognitive offloading. *Trends in Cognitive Sciences, 20*(9), 676–688. https://doi.org/10.1016/j.tics.2016.07.002",
  "Roest, L., Keuning, H., & Jeuring, J. (2024). Next-step hint generation for introductory programming using large language models. In *Proceedings of the 26th Australasian Computing Education Conference (ACE ’24)*. ACM. https://doi.org/10.48550/arXiv.2312.10055",
  "Roll, I., Aleven, V., McLaren, B. M., & Koedinger, K. R. (2011). Improving students’ help-seeking skills using metacognitive feedback in an intelligent tutoring system. *Learning and Instruction, 21*(2), 267–280.",
  "Satyanarayanan, M. (2017). The emergence of edge computing. *Computer, 50*(1), 30–39. https://doi.org/10.1109/MC.2017.9",
  "Sweller, J. (1988). Cognitive load during problem solving: Effects on learning. *Cognitive Science, 12*(2), 257–285. https://doi.org/10.1207/s15516709cog1202_4",
  "VanLehn, K. (2011). The relative effectiveness of human tutoring, intelligent tutoring systems, and other tutoring systems. *Educational Psychologist, 46*(4), 197–221. https://doi.org/10.1080/00461520.2011.611369",
  "Vygotsky, L. S. (1978). *Mind in society: The development of higher psychological processes*. Harvard University Press.",
  "Wei, A., Haghtalab, N., & Steinhardt, J. (2023). Jailbroken: How does LLM safety training fail? In *Advances in Neural Information Processing Systems 36 (NeurIPS 2023)*. https://doi.org/10.48550/arXiv.2307.02483",
  "Wood, D., Bruner, J. S., & Ross, G. (1976). The role of tutoring in problem solving. *Journal of Child Psychology and Psychiatry, 17*(2), 89–100. https://doi.org/10.1111/j.1469-7610.1976.tb00381.x",
];
for (const r of REFS) C.push(new Paragraph({ children: runs(r, { size: 22 }), indent: { left: 360, hanging: 360 }, spacing: { after: 80, line: 300 } }));

// ------------------------------------------------------------------ document
const numCfg = (ref, fmt, text) => ({ reference: ref, levels: [{ level: 0, format: fmt, text, alignment: AlignmentType.LEFT,
  style: { paragraph: { indent: { left: 540, hanging: 360 } }, run: { font: FONT } } }] });
const doc = new Document({
  creator: "ThinkCode authors", title: "ThinkCode manuscript",
  styles: {
    default: { document: { run: { font: FONT, size: 24 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 28, bold: true }, paragraph: { spacing: { before: 320, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 24, bold: true, italics: true }, paragraph: { spacing: { before: 220, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [numCfg("bul", LevelFormat.BULLET, "•"), numCfg("num", LevelFormat.DECIMAL, "%1."),
    numCfg("req", LevelFormat.DECIMAL, "%1."), numCfg("hyp", LevelFormat.DECIMAL, "%1.")] },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: 16838 }, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN } },
      lineNumbers: { countBy: 1, restart: LineNumberRestartFormat.CONTINUOUS } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20 })] })] }) },
    children: C,
  }],
});
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(path.join(__dirname, "ThinkCode_manuscript.docx"), b); console.log("written"); });
