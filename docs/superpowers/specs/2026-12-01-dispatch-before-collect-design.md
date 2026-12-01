# Submit a dependency wave before collecting originals

The owner wants eligible prompts submitted at least five seconds apart, with originals downloaded one at a time only after that group's generation. Preserve characters, then empty backgrounds, then composed scene openings with verified saved references. A five-second interval never authorizes exceeding actual provider capacity or duplicating an unknown submission.

Chosen approach: change the existing queue contract rather than rely on another reminder. Distinguish accepted jobs awaiting files from generation-in-flight. Observed completed media free the local generation slot; all current-wave prompts must be submitted and all outputs identified before collection. Unknown submission, stale dependencies or explicit failures remain blockers. Completed local originals still gate later dependency waves.

The controller records completed provider status/media separately and resumes dispatch before offering collection. The original-download transaction rejects a normal new import until the queue permits collection; explicit refresh tests of already verified originals remain allowed. Do not reset existing jobs or change pending capacity silently. Actual Flow DOM identity mapping remains a separate limitation; offline scheduler checks do not prove live five-second throughput.

If a wave contains an explicit provider failure, preserve successful completed originals after the other submissions are reconciled. This salvage exception prevents accepted successes from blocking a later evidence-backed revision forever. It does not authorize replacement spending, remaining dispatch in the failed wave, or a dependent wave.
