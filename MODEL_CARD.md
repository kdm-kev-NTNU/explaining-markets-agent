<!-- em-model-card v1 disclosure=minimal -->

A hosted language model reads the competition's earnings materials and predicts where the stock's next-day abnormal return will rank across the quarter; a small model trained on the competition archive adds a weighted second opinion.

| Category | Classification |
| --- | --- |
| Approach | Hybrid |
| Models | Claude Opus 5.x; boosted trees |
| Information set | competition facts; earnings / fundamentals; estimates; prices / returns; historical company information |
| Learning / adaptation | zero-shot / prompted; historically trained ML |
| Agent architecture | single-pass; ensemble |
| Prediction construction | direct LLM score; weighted / learned ensemble |

## What is predicted

The abnormal (market-adjusted) stock return on the trading day after the earnings release, as a percentile between 0 and 1 across the quarter's events. A short rationale may be produced along the way. Only the percentile is submitted.

## Input context

The system reads the materials bundle delivered with the event: a pre-release research note when one is attached, pre-release option-market statistics when they are available, and a summary of the earnings call. It does not retrieve transcripts, filings, news, or the web, and it has no tools. A separate gradient-boosted model was fitted once on past quarters of the competition archive; it uses these same materials plus the company's own earnings-day reactions in earlier quarters of that archive, which were published before the quarter began.

## Model & harness

A hosted general-purpose language model is prompted once per asset and asked for the percentile directly, with its answer constrained to a fixed structured format. A gradient-boosted model then scores the same event from simple features of the materials: the tone and topics of the call summary, the option statistics, the company's size and recent price range as stated in the research note, and how the stock reacted to its own earlier earnings announcements in past quarters. Its score is turned into a percentile and blended with the language-model answer at a small fixed weight, chosen on one past quarter and checked on the next. The model is not retrained during the quarter. There is no task-specific training, fine-tuning, or use of worked examples. If the call returns no usable number, a non-learned backup from the same bundle is submitted when one is available; otherwise a neutral midpoint is submitted so the event is not left blank.

## Data flow

Event notification → fetch the event materials → one model call → blended with the archive-trained model → percentile checked to lie between 0 and 1 → submitted.

## Limitations

- The same materials can produce a different percentile on another run.
- When the bundle is thin, the model has little besides the call summary and may lean on general knowledge it already has about the company.
- This description does not separate that prior from the supplied materials.
- When the model call fails or is declined, the backup is non-learned or a neutral midpoint, not an independent judgment.
- The archive-trained model learned from five past quarters; the patterns it relies on may weaken.
- Delivery depends on a third-party model host.
