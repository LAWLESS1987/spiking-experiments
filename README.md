---
license: apache-2.0
pretty_name: Spiking Neural Network Experiments
tags:
  - spiking-neural-networks
  - snntorch
  - brian2
  - neuromorphic
  - mnist
---

# Spiking neural network experiments

A small set of from-scratch spiking-neural-network experiments that run on a laptop CPU —
no special hardware. Every learning experiment (exp3, exp5-exp12, exp17-exp19) had its pass/fail bar set before
it ran; exp14 and exp15 are nulls whose reading was fixed before they ran, and exp16 is descriptive only, with no bar (exp14-exp19 added to this list 2026-12-25); exp1 and exp2 are demonstrations with no bar (corrected 2026-11-09, SE-R2 in Corrections below).
Nulls and failures are kept beside the successes, and the conclusions are reported as measured, not
as hoped.

## Setup

Use **CPython 3.12** for the complete pinned CPU environment. CI installs the
wheels, checks dependencies, then runs a small offline simulation and lock test.
Python 3.10 supports the standard-library checks and archived replay. Its isolated
filelock check uses a legacy release with known advisories. Keep that release out
of experiment environments. Brian2 2.10.1 and NumPy 2.5.2 require Python 3.12
or newer.

- snnTorch 1.0.0, PyTorch 2.14.1 (CPU), Brian2 2.10.1 — all open-source. Exact pins in
  `requirements.txt`.

```
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt   # Windows
# or: .venv/bin/python -m pip install -r requirements.txt      # Linux/macOS
```

That command needs no extra flag: `requirements.txt` itself carries
`--extra-index-url https://download.pytorch.org/whl/cpu`, because the `+cpu` builds of PyTorch and torchvision it
pins are not on PyPI. (Until 2026-11-14 the file had the pins and no index line, and a clean install could not
resolve them.) `test_requirements_index.py` fails in CI if a `+cpu` pin is ever left without that line.

Run any experiment with that interpreter, e.g. `.venv/Scripts/python.exe exp1_mnist_snn.py`.

## Experiments

| File | What it shows | Result |
|---|---|---|
| `exp1_mnist_snn.py` | A 2-layer spiking network learns handwritten digits; information moves only as spikes over 25 time steps. | 9.0% before training (chance) → **91.2%** after 2 short passes, in 19 s. 9.1% of hidden neuron-steps spiked. (`exp1_spikes.png`) |
| `exp2_brian2_neurons.py` | Ten biology-style LIF neurons with rising input: below the 15 mV threshold none fire; above it the rate climbs. | 0 spikes/s at 5–14 mV; 45→155 spikes/s at 17–32 mV. (`exp2_neurons.png`) |
| `exp3_stdp.py` | Unsupervised learning from spike **timing** (STDP). One output neuron listens to 100 inputs, 20 of which secretly fire together. | Bar (pattern group > 2× the rest) set before running. See the three runs below. (`exp3_stdp.png`) |
| `exp5_competing_neurons.py` | Three neurons compete (STDP + winner-take-all) to each claim one of three hidden patterns. | **Not passed** — see below. Its code has a synapse bug found in exp7 (SE-R1). |
| `exp6_normalised.py` | The exp5 redesign: per-neuron weight normalisation (Diehl & Cook 2015). | **Not passed** — see below. Same bug (SE-R1). |
| `exp7_curriculum.py` | exp6 against exp6 plus an early blocked curriculum, seeds 1-8, on corrected code. | Control **0/8**, curriculum **0/8**: not kept. One neuron per pattern now holds on most seeds; no seed clears 2× noise. (`exp7_curriculum.png`) |
| `exp8_forget.py` | Uniform forgetting of plastic weights in place of normalisation. | Normalise **0/8**, forget **0/8**: forgetting overshot and silenced the network. (`exp8_forget.png`) |
| `exp9_consolidate.py` | Forgetting that spares recently reinforced synapses. | Normalise **0/8**, consolidate **0/8**: a cold start silenced it; normalisation sits near 1.9×. (`exp9_consolidate.png`) |
| `exp10_warmup.py` | 60 s of normalisation, then consolidated forgetting. | Normalise **0/8**, warmup-forget **0/8**: the network stayed alive but selectivity collapsed. (`exp10_warmup.png`) |
| `exp11_inhib_pop.py` | A dedicated inhibitory population (Diehl & Cook). | Direct **0/8**, inhibitory population **0/8**; per-seed ratios within 0.08 of each other (`exp11_out.txt`). |
| `exp12_mahowald_wta.py` | A single global inhibitory node (Mahowald's O(N) winner-take-all). | Direct **0/8**, global node **0/8**; per-seed ratios within 0.08 of each other (`exp12_out.txt`). |
| `exp14_shuffled_null.py` | A null asked for on the HF forum: same bursts, but each fires 20 random inputs from 0-59. | Ratio 1.64 against 1.84; pre-registered reading "mostly by construction". (`exp14_out.txt`) |
| `exp15_desync_null.py` | The null as worded: burst spikes keep their input and count, at independent random times. | Ratio 1.07; outputs nearly silent (0-9 spikes), so its "pattern learning" verdict is set aside. (`exp15_out.txt`) |
| `exp16_rescore.py` | Reruns all three conditions saving weights at t = 0 and at the end (measurement only). | The score is 1.07 before any learning; the rise is in the burst synapses. (`exp16_out.txt`) |
| `exp17_selectivity_new_seeds.py` | Burst-synapse selectivity, pre-registered on new seeds 9-16. | **PASS**: >= 2.0 on 7/8, above start 8/8, above a 1000-relabeling null 8/8. (`exp17_out.txt`) |
| `exp18_ltp_threshold.py` | An LTP threshold: potentiate only if the input fired within 5 ms before the post spike (pre-registered; control exp11's direct inhibition). | Control **0/8**, threshold **0/8**: not kept. The gate blocked 91% of noise-synapse potentiation; mean ratio 1.839 in both arms; selectivity lower on 8/8 seeds. (`exp18_out.txt`) |
| `exp19_volley_jitter.py` | A tighter volley: burst jitter 0.5 ms instead of 2 ms (pre-registered; control exp11's direct inhibition). | Control **0/8**, tighter volley **4/8**: kept. Mean ratio 2.130 against 1.839, higher on 8/8 seeds; the named mechanism is undetermined, since depression events in the volley rose on 6/8 seeds. (`exp19_out.txt`) |

### exp3, every run kept
- **Run 1** (`exp3_stdp_run1_null.py`, 10 mV, 30 s): **null** — the output neuron never fired
  (a 20-spike burst gives ~6 mV), so STDP had nothing to learn from.
- **Run 2** (`exp3_stdp_run2_30s.py`, 5 mV, 30 s): pattern group 0.58→0.84, rest 0.58→0.59 —
  ratio 1.42×. **The 2× bar was not met.**
- **Run 3** (`exp3_stdp.py`, 120 s, declared beforehand as the only change): pattern 1.76, rest
  0.56 — **3.1×. Met.** The neuron found the hidden group from spike timing alone.

`controls/` holds the exp3 control runs (sync vs async inputs, three seeds each) used to check
the effect was real and not an artifact.

### exp5 / exp6, honest failure
Three designs were tried against the three-pattern competition; all three hit the **same
failure shape** — a "dead" third neuron that never gets the early wins it needs, so one pattern
stays unclaimed (exp5 run 1 and the +3 mV tweak, exp6 with weight normalisation). Each bar was
committed before its run; tuning was stopped rather than searched until it passed. Unrun next
ideas: present each pattern alone in early blocks, or give each neuron a different starting bias.

**Corrected 2026-10-20 by exp7; recorded here 2026-11-09 (SE-R1).** The paragraph above is kept as written. It
describes one seed (5) on code with a bug: exp5 and exp6 keep both STDP `Synapses` in a Python list, so Brian2's
magic `run()` did not collect the noise→output synapses, and warned "never included in a network" on every run.
Built as an explicit network (exp7), every neuron fires (seed 1: 118/162/165 spikes, against 15/106/51 before), and
one neuron per pattern holds on most of eight seeds. The open problem is the second condition: no seed's claimed
weight reaches 2× the noise weight. exp5 and exp6 are left as written, bug included. exp3 is unaffected: its two
synapse groups are named variables.

### exp7-exp12: the competition on corrected code, eight seeds (2026-10-20)

From the lab's record, as written at the time. Each plan, bar and keep rule was committed to git before its run.

**Exp 7 PLAN (`exp7_curriculum.py`), committed before the run.** What changed is not just the idea but the test.
exp5/exp6 were each ONE run at ONE seed (5); a single-seed failure is an anecdote, not a measurement. So exp7 is a
CONTROLLED, MULTI-SEED comparison: the exp6 design (control) and the exp6 design + an early blocked curriculum
(treatment) across the SAME eight seeds, 1..8. The curriculum: for the first 30 s the three patterns are shown one
at a time in 2 s blocks cycling 0,1,2; after 30 s the random interleave. That schedule is the ONLY difference
between the two arms -- STDP, lateral inhibition, the adaptive threshold and Diehl & Cook normalisation are
identical. Per-run pass bar UNCHANGED (one neuron per pattern; claimed group > 2x noise). KEEP RULE, fixed before
the run: curriculum is kept as an improvement IFF it passes on STRICTLY MORE of the eight seeds than the control.
A tie or worse is not kept. Recorded as is below once it has run.

**Exp 7 RESULT (2026-10-20): a null, and a bug the multi-seed run surfaced.** Recorded as is; the pre-registered
bar and keep rule were not moved.
- **Apparatus bug in exp5/exp6/exp7, found here.** Both STDP synapse populations (noise->out and pattern->out)
  were stored in a list, so Brian2's magic `run()` collected only the last and silently dropped **noise->out**
  ("synapses_1 ... never included in a network", warned on every run). exp5 and exp6 share the code and the bug.
  Fixed in exp7 by building the network EXPLICITLY. With the fix every neuron fires (seed 1: 118/162/165 spikes,
  against 15/106/51 before); the "dead third neuron" was largely the missing synapse plus the single seed 5.
- **Corrected result, control vs curriculum across seeds 1..8, correct apparatus: control 0/8, curriculum 0/8.**
  Condition (a), one neuron per pattern, now HOLDS on most seeds (distinct claims). The robust remaining failure
  is (b): on no seed is the claimed group's weight more than 2x the noise weight. **Curriculum is NOT kept** -- a
  tie with the control at zero, the keep rule's honest null. Curriculum did not help.
- **What this corrects (original wording kept in the exp5 / exp6 section above; SE-R1).** "Three designs, one failure shape -- the third neuron
  never gets the first wins it needs" was a single-seed observation (seed 5) on the buggy apparatus. On the fixed
  apparatus across eight seeds, assignment largely works; the open problem is weak SEPARATION FROM NOISE, not a
  dead unit. exp5 and exp6's "the third neuron never wins" is superseded by this corrected multi-seed measurement;
  their code still carries the synapse-collection bug and is left as the record, corrected here beside it.

**Exp 8 PLAN (`exp8_forget.py`), committed before the run.** The reasoning, not another tweak: (b) is a RATIO (claimed
weight > 2x noise weight), and every homeostasis we tried -- weight-total normalisation, firing-rate scaling -- is
MULTIPLICATIVE, so it rescales a neuron's weights by one factor and cannot change the ratio. The ratio lives in the
learning rule. exp8 changes the rule: unreinforced synapses FORGET (ASP, "Learning to Forget", arXiv 1703.07655).
Every 100 ms each plastic weight is multiplied by (1 - LEAK), LEAK = 0.02, clipped to [0, wmax]; no total-
normalisation. Noise synapses (rarely co-active) decay toward zero; pattern synapses (reinforced each time their
group fires, ~every 0.75 s, faster than the 3.5 s half-life) persist -- so the ratio grows. CONTROL = normalisation
(exp7), TREATMENT = forget, same eight seeds, corrected apparatus (both synapses simulated), (a)+(b) bar UNCHANGED.
LEAK fixed before the run, not tuned. KEEP RULE: forgetting kept IFF it passes strictly more of the eight seeds than
the control. Recorded as is below.

**Exp 8 RESULT (2026-10-20): null -- forgetting OVERSHOT.** normalise 0/8, forget 0/8; forgetting NOT kept. But it
failed for a telling reason: with LEAK = 0.02 the neurons fired 1-2 spikes each (against 118-165 for the control),
so the decay erased the PATTERN weights too and the network went nearly silent -- it forgot everything, not just
the noise. The pre-run half-life rationale was too optimistic: under winner-take-all only the WINNING neuron's
pattern synapses get reinforced, so per-synapse reinforcement is far sparser than pattern recurrence, and a uniform
decay outruns it. The ratio diagnosis stands (homeostasis cannot fix (b); the rule must), but a UNIFORM global
decay is the wrong form -- it cannot tell a reinforced synapse from an unreinforced one. True ASP is
ACTIVITY-DEPENDENT: reinforced synapses resist decay. exp9 tests that redesign.

**Exp 9 PLAN (`exp9_consolidate.py`), committed before the run.** The fix for exp8's overshoot: forgetting that
spares what is used. Each synapse carries a consolidation c in [0,1] that rises on every LTP event (c += 0.34,
saturating) and fades over TAUC = 5 s; the 100 ms forgetting is scaled by it, w *= (1 - LEAK*(1 - c)) with LEAK =
0.05 -- full decay when c=0 (noise), none when c=1 (a recently reinforced pattern synapse). So noise forgets and the
pattern survives, growing the ratio without silencing the neuron (ASP, arXiv 1703.07655). CONTROL = normalisation
(exp7), TREATMENT = this, same eight seeds, corrected apparatus, (a)+(b) bar UNCHANGED, params fixed before the run
with reasons. KEEP RULE: kept IFF it passes strictly more of the eight seeds than the control. Recorded as is below.

**Exp 9 RESULT (2026-10-20): null, and the ratio metric told us why.** normalise 0/8, consolidate 0/8; not kept.
Two findings. (1) The normalise control reaches ratio ~1.9x (claimed weight / noise weight) on EVERY seed -- a
consistent NEAR-MISS of the 2x bar, not a gross failure. (2) Activity-dependent forgetting collapsed too (ratio
0.0, 0-2 spikes): a COLD START -- at t=0 nothing is consolidated (c=0 for all), so every synapse decays at the full
rate before any LTP can build the consolidation that would protect it; the network dies before it learns what to
keep. The consolidation gate cannot save a synapse that never got to fire. Clean fix, not a search: WARM UP under
normalisation first (pattern weights and their consolidation build), THEN switch on forgetting so the
never-consolidated noise erodes while the protected pattern survives -- pushing ~1.9x past 2x. That is exp10.

**Exp 10 PLAN (`exp10_warmup.py`), committed before the run.** The ONLY new thing over exp9 is a warmup gate. For
t < WARMUP_S = 60 s the treatment runs normalisation (the network learns; consolidation c builds on reinforced
synapses, and c decays always so it tracks RECENT reinforcement). For t >= 60 s it switches to activity-dependent
forgetting, w *= (1 - LEAK*(1 - c)) with LEAK = 0.05 -- the never-consolidated noise erodes, the consolidated
pattern survives. TAUC = 5 s, CINC = 0.34, same as exp9; nothing else tuned. CONTROL = normalisation throughout
(exp7), same eight seeds, corrected apparatus, (a)+(b) bar UNCHANGED. KEEP RULE: kept IFF it passes strictly more of
the eight seeds than the control. Recorded as is below.

**Exp 10 RESULT (2026-10-20): null -- and forgetting is now refuted, with a reason.** normalise 0/8 (~1.9x),
warmup_forget 0/8; not kept. The warmup fixed the silencing (neurons fire 58-91 spikes now, not 0-2), but once
forgetting turned on it COLLAPSED selectivity -- ratio fell to ~0 and claims often collapsed to one neuron. The
reason is mechanistic: at 5 Hz background, noise inputs frequently precede a post-spike BY CHANCE and earn LTP, so
they build consolidation c too. "Protect what is reinforced" then protects noise as much as pattern, and the decay
erodes the real structure. The consolidation signal cannot tell pattern-correlated input from chance-correlated.

#### Synthesis (exp5-10), 2026-10-20

On the CORRECTED apparatus (the noise->out synapse is simulated), measured across eight seeds, not one:
- **(a) one neuron per pattern: holds on most seeds.** The old "the third neuron never wins" was a single-seed
  (seed 5) artifact on the buggy apparatus. Assignment is not the problem.
- **(b) claimed > 2x noise: a robust ~1.9x NEAR-MISS.** The normalisation baseline reaches ratio ~1.56-1.92 on
  every seed -- consistently just under the 2.0 bar, never far off.
- **Forgetting is refuted, three ways.** Uniform decay (exp8) silenced the net (cold start). Activity-dependent
  decay (exp9) silenced it the same way (nothing consolidated at t=0). Warmup-then-prune (exp10) kept the net
  alive but collapsed selectivity, because background noise earns spurious LTP and so earns protection. A
  "forget the unreinforced" rule cannot separate pattern from chance-correlated noise in this setup.
- **The real open problem, stated.** >2x needs a mechanism that distinguishes PATTERN-correlated from
  CHANCE-correlated input -- which multiplicative homeostasis (ratio-preserving) and simple decay/consolidation
  (fooled by chance coincidences) both fail to provide. Genuine next redesigns, UNRUN and to be pre-registered if
  pursued: a dedicated inhibitory population (Diehl & Cook's exact architecture), an LTP threshold so chance
  coincidences do not potentiate, or a lower background rate. Not run here, to keep a result from becoming a search.

Run any of them with `.venv\Scripts\python.exe <file>`.

#### exp11-12: the inhibition-topology hypothesis is refuted (2026-10-20)

Two of the three named redesigns above were then RUN, at the operator's direction, each pre-registered (plan, 2x
bar and keep rule committed before the run; `exp11_inhib_pop.py`, `exp12_mahowald_wta.py`). Both change ONLY how
lateral inhibition is routed, inhibition strength held at 6 mV, same eight seeds, same bar. The question: does
sharper winner-take-all push the ~1.9x near-miss past 2x?

- **exp11 -- Diehl & Cook dedicated inhibitory population** (K inhibitory neurons; exc[k] drives inh[k], which
  inhibits the others). Result: **0/8, not kept.** It tracks the direct control almost digit-for-digit
  (ratios 1.85/1.83, 1.48/1.56, 1.92/1.92, 1.80/1.86, 1.92/1.90, 1.93/1.91, 1.89/1.90, 1.83/1.83).
- **exp12 -- Mahowald's O(N) winner-take-all** (Lazzaro, Ryckebusch, Mahowald & Mead, NIPS 1988; a SINGLE shared
  global inhibitory node). Result: **0/8, not kept.** Also tracks the control (1.84/1.83, 1.48/1.56, 1.91/1.92,
  1.80/1.86, 1.90/1.90, 1.92/1.91, 1.86/1.90, 1.81/1.83).

**What three topologies agreeing means.** Direct all-to-all (N^2), a per-neuron population, and a single global
node (O(N)) all land on the SAME ~1.9x ceiling, 0/8 each. The inhibition/competition topology is not the
bottleneck -- sharpening WHO wins does not change how cleanly the winner's weights separate from noise. That
confirms exp8's reasoning: the ratio is set by the plasticity + (multiplicative, ratio-preserving) normalisation,
not by competition. The one named redesign still unrun is the LTP threshold / lower background rate -- a change to
the PLASTICITY rule, which is where the three converging results now point. (Harness note: exp11/exp12 parallelise
the 16 seed-arch tasks across processes for speed; result-identical, numpy backend unchanged, serial versions
frozen in git at the pre-registration commits, in the lab's history rather than this extract.)

**Read again 2026-11-09 (SE-R3).** The paragraph above is kept as written. Its reading of the shared ~1.9x as a
ceiling on learning, and the LTP threshold as "where the three converging results now point", are withdrawn.
exp14-17 below show the ratio mostly separates inputs that burst from inputs that don't; in the direct-inhibition
network, re-tested on new seeds, the fixed groups show learned selectivity within the bursting inputs.

### exp14-exp17: the ratio's yardstick (2026-11-09)

A reader on the Hugging Face forum (topic 191599) proposed a null for the ~1.9x: no 20 inputs ever bursting
together, scored the same way. Each run below has its pre-registration in `prereg/`, committed in the lab before the
code and the code before the run; the lab's commit history is not part of this extract.

- **exp14, shuffled null.** Same burst times, but each burst fires 20 random inputs from 0-59. Ratio 1.64 against the
  real run's 1.84, real above it on 7/8 seeds; pre-registered reading "mostly by construction". It keeps 20 inputs
  firing together, so it is not the reader's null as worded.
- **exp15, the null as worded.** Burst spikes keep their input and count but move to independent random times. Ratio
  1.07, below the real run on 8/8; the pre-registered reading is "mostly pattern learning". The outputs nearly stopped
  firing (0-9 spikes per output in 120 s, against 103-178), so that verdict is set aside after the fact: the
  pre-registration had no check that the network was still firing.
- **exp16, rerun saving weights (measurement only).** Reproduces all 24 earlier ratios. The score is 1.07 at t = 0 in
  every condition, before any learning. The exp15 weights barely moved (0.0016 mean change per burst synapse,
  against 0.144 in the real run). Noise synapses alone stay near their start in every condition, so the rise is in
  the burst synapses, and the denominator (inputs 60-99) holds burst synapses that never fire.
- **A measure chosen after exp16 (`exp16_posthoc_selectivity.py`, `exp16_posthoc2.py`).** Within inputs 0-59: the
  claiming output's burst-synapse weight on its group over its weight on the other two groups. Seeds 1-8, which
  suggested it: 1.13 at t = 0 to 2.55 in the real run; 1.05 in the shuffled null.
- **exp17, that measure on new seeds 9-16, pre-registered.** Pass needs, each on at least 7 of 8: end selectivity
  >= 2.0, above its own start, above the 95th percentile of 1000 random relabelings of inputs 0-59.
  **PASS: >= 2.0 on 7/8, above start 8/8, above a 1000-relabeling null 8/8.** Seed 13 reached 1.87. Shuffled null
  mean 1.14 against the real run's 2.50.

One architecture (direct inhibition); the measure was suggested by seeds 1-8 and tested on eight new seeds. What
this changes: the 2x bar of exp5-12 was set on a ratio that mostly separates inputs that burst from inputs that
don't. exp11 and exp12 use the same score, so the confound applies to their ~1.9x too, but they were not re-tested.

### exp18: an LTP threshold tied to timing (2026-11-20)

The second of four prompts from the operator. It was pre-registered with its code and pushed before any run
(`prereg/PREREG_exp18_ltp_threshold.md`, commit d6fe1e5). SE-R3 stands: it tests one change, not the withdrawn
reading.

What came first is a split of the ratio on exp17's saved weights (`docs/SYNTHESIS_exp14-17_2026-11-20.md`). The
ratio is about (1 + b/x)/2, so 2x asks for the learned burst synapse at about 3x the background x.

The change: a post spike potentiates a synapse only if its input fired within the last 5 ms. Depression and
everything else are unchanged. The control is exp11's direct inhibition, reproduced exactly: its ratios matched
exp16's on 8 of 8 seeds.

- **Bar (a AND b): control 0/8, threshold 0/8. Not kept:** a null, recorded as is; the threshold was not tuned.
- **The gate did what it was built to do.** Over the eight seeds it let through 8.6% of potentiation events on noise
  synapses and 95.5% on the claimer's own burst synapses. No collapse: outputs fired 109-180 spikes (control
  103-178).
- **The ratio did not move:** mean 1.839 in both arms. The noise synapses lost weight (-19.0% on the claimed
  inputs), and per-output normalisation raised everything else. The silent burst synapses, which only
  normalisation moves, rose 18.4%: that is the budget's own scale. The claimed group's burst synapses rose only
  6.9%. Had they kept pace with the budget, the mean ratio would have been 1.997 (post hoc, `exp18_posthoc_out.txt`).
  So the ratio held because the claimed synapses lagged, not by the arithmetic of the score.
- **Selectivity fell** on 8 of 8 seeds, with a mean of 2.547 against 2.322 (>= 2.0 on 7/8 in both). The same lag
  explains it: the other groups' burst synapses rose 15.8%, close to the budget, and the claimed group's 6.9%.
- Post hoc, after an outside read: no claimed burst synapse came near wmax = 2.0 (largest 1.38), so saturation did
  not hold them back. Two readings remain:
  - the volley-timing equilibrium (`docs/SYNTHESIS_exp14-17_2026-11-20.md`, claim 3);
  - the gate itself, which also blocked 4.5% of the claimed synapses' own potentiation events.

  exp18 cannot tell them apart. An earlier wording of this paragraph is corrected under SE-R4 below.
- Per-seed tables, histograms and gate counts are in `exp18_out.txt`; the figures above are in
  `exp18_summary_out.txt`; the reading is in `docs/SYNTHESIS_exp11-18_2026-11-20.md`.

### exp19: a tighter volley (2026-11-20)

The plan was on main before any code (`prereg/PREREG_exp19_volley_jitter.md`, with Amendment 1). The code and
Amendment 2 were pushed, and draft #13 opened, before the run (commit 5920d3c).

The question was what holds the claimed burst synapses near 3x the background. The plan named one candidate: the
claimer fires inside its own group's volley, so the volley's later spikes depress what its earlier spikes
potentiated.

The change: each burst spike's jitter is 0.5 ms instead of 2 ms, and nothing else. It changes the input, not the
network or the plasticity rule, and a tighter volley also drives the outputs harder. The control is exp11's direct
inhibition, reproduced exactly: 8/8 against exp16.

- **Bar (a AND b): control 0/8, tighter volley 4/8** (seeds 4-7). **Kept** under the keep rule.
- **Mechanism: undetermined**, as the plan's rules read it.
  - It needed a pass on 6 of 8, and 4 came.
  - Selectivity held: at least 2.0 on 8/8 against 7/8, with a mean of 2.739 against 2.547.
  - The named mediator went the other way. Depression events within 10 ms per own-group burst were lower on 2 of 8
    seeds and higher on 6 (mean +9.6%). Per answered volley they fell 1.9% (post hoc, below).
- **The whole distribution moved, not a tail.** The ratio rose on every seed, by 0.17 to 0.48, from 1.56-1.92
  (mean 1.839) to 1.92-2.32 (mean 2.130). 19 of 24 per-group ratios passed 2.0, against 2 of 24.
  - Seed 1 failed the bar because two groups went to one output.
  - Seeds 2, 3 and 8 failed because one or two groups stayed under 2.0 (1.78-1.96).
- **The split (tighter over control):** claimed burst synapses +13.2%, other groups' +7.3%, silent burst -6.4%, noise
  -6.8 to -7.1%. The claimed synapses reached 3.27 times the background, against 2.69.
- **Drive and timing:**
  - The claimers answered 92.3% of their own volleys within 20 ms, against 82.6%. That rise of 11.8% is under the
    plan's 20% line, which applies only to a SUPPORTED reading. They also answered more of the other groups'
    volleys: 5.5% against 3.0%.
  - Their first spike came 1.09 ms after the volley's onset, against 4.53 ms. Most of that drop is how the onset is
    defined: a tighter volley's first spike sits closer to its centre. Measured from the volley's centre, the first
    spike came 0.16 ms after it, against 0.81 ms.
  - Per own-group volley, the nominal net amount of the 10 ms events rose 31%: +0.0710 against +0.0542.
  - No synapse came near wmax: 0 of 480 at or above 1.8.
- **Post hoc,** after an outside read (`exp19_posthoc_out.txt`):
  - Potentiation made up 69% of the 10 ms events in the control and 70% under the tighter volley. So the share of a
    group's spikes landing before the claimer's spike barely moved, though the plan expected the tighter volley to
    put most of it first.
  - Per answered volley, potentiation events rose 3.2% and depression events fell 1.9%. Both counts per own-group
    volley rose because more volleys were answered. An earlier wording of this point is corrected under SE-R5.
  - Anchoring the 20 ms window at the volley's centre instead of its onset leaves the claimers' rise at 12-14%, so
    the onset definition does not make the rise.
- One network and one jitter value; drive against timing is still open. Per-seed tables, counters and histograms
  are in `exp19_out.txt`, and the figures above in `exp19_summary_out.txt`.

## Method notes

Bars before runs, nulls and failures kept beside the successes, controls where an effect is
claimed. The aim is a record you can check, not a highlight reel.

## Auditability baseline

```
python -I research_grade.py      # standard library only; exit 0 only if every check holds
```

One portable file shared across these repositories. It drives each of its checks red and green on a synthetic case,
then checks this repository and prints what it examined:

- **Claims** (`docs/CLAIMS_INDEX.json`): each result above, the exact sentence where it stands and the script that
  reproduces it. All nineteen are
`custodian-run`: the author ran the shipped, seeded scripts. CI runs only the nineteenth, the exp19 reader. It does not
run the other eighteen, because
  they need PyTorch, snnTorch and Brian2; it only checks that every script parses. Nine have their figures in a
  shipped log: exp3 run 3 (`controls/exp3_ctrl_sync_seed1.out`), exp11 (`exp11_out.txt`), exp12
  (`exp12_out.txt`) and exp14-19 (`exp14_out.txt` to `exp19_out.txt`; exp16 to exp19 also ship their weights).
  (Corrected 2026-11-20: this line said "Three" after the list had grown.)
- **Retractions** (`docs/RETRACTED.json`): five, three recorded 2026-11-09 and SE-R4 and SE-R5 on 2026-11-20 (see
  Corrections). Nulls and failures are reported, not retracted.
- **Manifest** (`MANIFEST.sha256`): every tracked file pinned by sha256 (text LF-normalized, images raw).

Passing means the results are auditable, not that they are true or that a rerun will match to the last digit.

## Reading exp19’s saved responses (2026-12-16)

The [retrospective comparison](docs/exp19_reader/README.md) asks how often one channel fired alone and
identified just one scheduled group. The answer depends on which arm’s final assignment you use.
It includes the original hit fractions, each paired event, gains and losses by seed, and every transition.
This additional analysis is separate from the eighteen seeded results above. CI checks the archived replay
without retraining. Run `python -I exp19_reader.py` and `python -I test_exp19_reader.py` with Python 3.10 or later.

## Corrections

Each withdrawn sentence is quoted as it stood, with what is true beside it.

- **SE-R1 (2026-11-09).** The exp5 / exp6 section said all three designs hit the same failure shape, "a "dead" third
  neuron that never gets the early wins it needs, so one pattern stays unclaimed". That was one seed on code that
  dropped the noise→output synapses. On corrected code across eight seeds the assignment mostly works and the
  failure is weight separation (about 1.5-1.9× against a 2× bar). See exp7 above. SE-R1.
- **SE-R2 (2026-11-09).** The opening said each experiment "was written with its **pass/fail bar declared before it
  ran**", and the list of repositories below said these were experiments "with the pass/fail bar declared before
  each run". exp1 and exp2 declare no bar; they are demonstrations. Every learning experiment has one. SE-R2.
- **SE-R3 (2026-11-09).** The exp11-12 synthesis read the three topologies' shared ~1.9x as a ceiling on learning
  and named the LTP threshold as "where the three converging results now point". Both are withdrawn. The ratio
  stands as measured, and per-output normalisation leaves it unchanged at each rescaling step (exp8's reasoning).
  What it was taken to measure does not: exp14-16 show it starts at 1.07 before any learning, its rise is in the
  burst synapses, and its denominator holds burst synapses that never fire. The three topologies share this score,
  so the confound applies to all three, but only the direct-inhibition network was re-tested. There, a selectivity
  measure within the bursting inputs, chosen after exp16 and then pre-registered, passed on new seeds 9-16 (exp17).
  See exp14-exp17 above. SE-R3.
- **SE-R4 (2026-11-20).** Five sentences about exp18, written and pushed the same day on the branch that ran it, are
  withdrawn after an outside read (Gemini) and a post hoc check (`exp18_posthoc_out.txt`):
  - the README said normalisation raised the silent synapses "so the top and bottom of the ratio rose together";
  - `docs/SYNTHESIS_exp11-18_2026-11-20.md` said "So any change that only moves the noise synapses leaves the
    ratio where it was";
  - the same synthesis said the docstring's diagnosis "that spurious noise LTP holds the ratio near 1.9x,
    does not survive";
  - and it read the lag "as if the claimed synapses were pinned by their own timing rather than
    by the budget";
  - exp19's pre-registration, which may not change, said exp18 "ruled out the noise synapses as what holds the
    published ratio"; its Amendment 1 corrects that.

  What is true: had the claimed synapses followed the budget like the silent ones, the mean ratio would have been
  1.997, not 1.840. The ratio held because they lagged. The gate also blocked 4.5% of their own potentiation, so
  exp18 cannot say whether chance-coincidence potentiation holds the ratio, nor which of two readings explains the
  lag. SE-R4.
- **SE-R5 (2026-11-20).** One sentence about exp19, written and pushed the same day on the branch that ran it, is
  withdrawn after an outside read (Gemini) and a post hoc check (`exp19_posthoc_out.txt`). The README said:
  "Both counts rose roughly in step with the extra volleys answered."

  What is true: per own-group volley, potentiation events rose 15.4% and depression events 9.6%, against 11.8% more
  volleys answered. Per answered volley, potentiation events rose 3.2% and depression events fell 1.9%, so the
  depression count rose only because more volleys were answered. SE-R5.


---

## Part of one system — each piece usable on its own

These repositories are independent instruments that also compose into a single apparatus for **building and honestly auditing trustworthy multi-intelligence systems**. Any one can be used standalone; together they form the stack:

- **Governed core** — [covenant](https://huggingface.co/Lawless1987/covenant), with its run records [signed-run-records](https://github.com/LAWLESS1987/signed-run-records): a self-governing multi-agent system with an ethics gate inside the transaction path; the run records are our own runs of its signed-RUN packet, a cleaned copy, not outside reproductions.
- **Observability & provenance** — [threefold](https://huggingface.co/Lawless1987/threefold) (the L-lens layer over Jacobian Lens) and [threefold-memory](https://huggingface.co/Lawless1987/threefold-memory) (its persistent, provenance-tracked memory): every action measured and recorded under one task identity.
- **Measurement instruments** — [contradiction-probe](https://huggingface.co/Lawless1987/contradiction-probe) and [flinch-observability](https://huggingface.co/Lawless1987/flinch-observability), with the session records [flinch-record](https://huggingface.co/Lawless1987/flinch-record) and [grokflinch](https://huggingface.co/Lawless1987/grokflinch): preregistered, blind-scored tests of AI behaviour that embody the covenant's rule — *investigate a signal, never convict on one*.
- **Neuromorphic research** — [spiking-experiments](https://huggingface.co/Lawless1987/spiking-experiments): from-scratch spiking-network experiments, each learning experiment with its bar set before it ran.
- **Ledger surface** — [Sentinel-Witness](https://huggingface.co/Lawless1987/Sentinel-Witness): the trading / ledger dashboard.

**This repository's place in it:** the neuromorphic research lab behind the covenant's stdlib spiking reflexes.
