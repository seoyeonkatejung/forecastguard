# Agentic development record

## Tool and division of labor

Kate Jung specified ForecastGuard's intended audience, required statistical methods, data source,
cleaning interaction, and course deliverables through an actual Codex coding-agent session. Codex
inspected the local project/specifications and course HTML, wrote code and documentation, executed
commands/tests, and inspected the running Streamlit app. This was one agent using tools; no
parallel-agent delegation was used. The model identifier is not independently recorded here, so no
specific model/version is invented. The user should add any personal review/reflection separately.

## Representative episodes

1. **Requirements as constraints.** The existing spec required seven forecast candidates, while
   the later request added SARIMA, optimizer choice and uploads. The implementation retained the
   original seven, added SARIMA, and documented the superseding scope rather than silently dropping
   the original comparisons. Statistical model selection remains distinct from numerical optimization.
2. **A real data mismatch.** The supplied cleaned CSV contained 52 complete weeks, not the 104 weeks
   assumed by the older notebook. The agent measured coverage, documented the compact four-by-13-week
   profile and its weaker uncertainty evidence, and retained a standard profile for longer inputs.
3. **A wrong turn caught by testing.** Streamlit accepted the initial page but later rejected `✓`
   as a toast emoji in the first full UI run. AppTest exposed the exception; the notification was
   corrected and every view and cost submission was exercised again. Source/data-unit checks alone
   would not have caught this interface failure.
4. **Temporal/numerical verification.** Tests compared inventory solutions against exhaustive small
   integer search, checked CRPS against known answers, perturbed future sales/errors, rejected failed
   selection folds, checked common scoring dates, and verified EWMA recurrence. Real-data checks
   covered three initial-ranked products, frozen selection before test, support cutoffs, save/reopen,
   and workspace relocation. UI tests confirmed that cost changes leave forecast-run references unchanged.
5. **Limits of automation.** Actual Chrome rendered the overview/inventory screens. An automated
   browser file-chooser attempt stalled and did not establish an end-to-end manual upload check.
   Backend upload/cleaning functions and the upload form were tested separately. This limitation is
   recorded instead of calling the browser upload rehearsal successful.

## Evidence

- [Focused automated tests](tests/)
- [Validation report and real-data example](docs/validation.md)
- [Implementation amendment](docs/implementation-amendment.md)
- [Earlier notebook](notebooks/forecast_optimization_demo.ipynb), a separate two-year experiment
- The actual Codex conversation, which the owner can show/export for the agentic-workflow portion
  of the video. No public session URL has been generated or fabricated.

## Verification boundaries

Tests check specified calculations and information cutoffs; they do not prove business benefit,
calibrated extreme tails, or safe operational deployment. A selected model may lose on held-out data.
Expected cost under its own predictive distribution is not independent validation of an inventory
policy. The local-first app has no verified public deployment, and the final narrated video and
Canvas submissions remain user actions. The agent has not claimed to perform human review or to
produce a video that has not been recorded.

## Reflection prompts for the author

Add your own short reflection before submission: Which specification decisions did you make?
Which outputs did you personally inspect? Which agent mistake changed how you verified later work?
What would you do differently with more time/data? These prompts are not a substitute for your
own account of the project.
