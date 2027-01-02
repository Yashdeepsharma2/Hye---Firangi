# Experimental study calculator

Not production-ready. Authenticated **user** sessions can call `POST /tools/math` with a JSON object. Owner tokens are rejected. A separate `math` IP/account limiter applies after session verification; limiter unavailability fails closed. It does not call the agent or Gemini, enforce a plan/quota, or store calculation history. Success is `200` with `Cache-Control: no-store`, `answer`, `steps`, `spoken_text`, Boolean `approximate`, and nullable `notice`. The route manually reads at most 2,048 bytes in five seconds, rejects unsupported content encoding, duplicate JSON keys and unknown fields, and does not echo invalid input. Input strings and outputs may still be exposed to the operator, network infrastructure, keyboard provider or logs outside the route; never submit personal information or secrets. HTTPS, access-log redaction, retention and proxy limits must be independently configured and reviewed.

Each body requires `language` (`en` or `hi`) and one of:

- `{"kind":"arithmetic","language":"en","expression":"(2+3)*4"}`: bounded decimal arithmetic with +, -, *, / and parentheses; no powers, functions or general algebra.
- `{"kind":"linear","language":"en","a":"2","b":"4","c":"10"}`: ax + b = c, signed decimal coefficients. For zero a, the answer is all real numbers if b = c and no solution otherwise. Extreme intermediate values are rejected.
- `{"kind":"percentage","language":"en","part":"1","whole":"4"}`: part as a percentage of nonzero whole.
- `{"kind":"gst","language":"en","amount":"100","rate_percent":"18","inclusive":false}`: inclusive/exclusive single-rate estimate.
- `{"kind":"emi","language":"en","principal":"1200","annual_rate_percent":"0","months":12}`: fixed monthly payments, nominal annual rate / 12, no fees; 1–360 months.

Numeric fields other than months are decimal strings, not JSON numbers; amounts have at most two decimal places. Signed inputs are accepted only for linear coefficients; financial inputs are nonnegative. Arithmetic and linear calculations use 28-digit Decimal precision with half-even intermediate rounding, and percentages are rounded to at most four decimal places (half up). The `approximate` flag is true when these calculations incur inexact arithmetic or rounding; steps use ≈ when appropriate. GST computes net/tax rounded to paise, half up. EMI now computes its bounded formula using exact rational arithmetic before half-up paise rounding; this fixes half-paise cases such as principal 3.00, annual rate 2%, one month (3.005 → 3.01). A true approximation flag warns about rounding; false is not a guarantee that assumptions, tax treatment or real-world results are correct. Older clients that do not understand this new field cannot reliably display the approximation warning; update clients and server together. Further strict bounds and rounding are in `study_math.py`. GST and EMI are estimates, **not financial or tax advice**; users must independently verify assumptions and results. Basic calculator labels and notices have English/Hindi source strings, but translation, accessibility, number pronunciation and layout have not been independently validated. General questions and unsupported inputs return generic errors. Typical status codes: 400 invalid/unsupported calculation or JSON, 401 invalid/revoked user session, 408 body timeout, 413 too large, 415 unsupported content type/encoding, 422 schema validation failure, 429 rate limit, 503 unavailable session/limiter. OpenAPI describes the manually streamed request as a discriminated union and includes the response model; the bounded parsing and duplicate-key rejection are runtime controls that OpenAPI alone cannot express. Generated clients must still handle the documented errors and strict decimal-string inputs.

The experimental Android source has a manual user-home screen, transmits only submitted fields through the authenticated client, clears visible input/results on pause, and does not connect to the agent or voice recognition. A separate manual answer-speech path has now been added in source: the user must explicitly confirm before a bounded calculator-shaped answer is submitted to a system TTS engine. It is not general assistant speech. The form rejects zero percentage denominators, non-positive EMI principal, amounts above one billion or with more than two decimal places, and rates above 100%; the server independently enforces its own rules and can reject additional cases. Response presentation requires a bounded nonempty string answer, 1–10 bounded string steps, and a Boolean `approximate` flag; malformed responses show a generic error. Control characters and unpaired UTF-16 surrogates are rejected, while tabs in steps are displayed as spaces. This validation cannot establish correctness or backend authenticity, and older servers lacking the flag are incompatible. Strings/network copies cannot be securely erased. Selected debug Android Gradle/JVM and API 35 emulator builds have passed; physical devices, actual TTS provider and production TLS remain unverified. Pure Kotlin host tests cover form construction and response presentation, not Compose, HTTP, lifecycle, keyboard behavior or device privacy. The tests compare selected EMI and GST cases, including half-paise boundaries, with exact rational references; they are not professional financial/tax validation. Disposable Mongo plus in-process HTTP exercised the real user guard, shared limiter, five operations and session revocation in [push #53018526505](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53018526505). Synthetic TLS/Compose emulator checks exercised submission, clear, pause, late response and revoked-session behavior in [manual #53018449787](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53018449787). Production end-to-end, localization, accessibility, financial correctness and physical devices remain pending.


## Unverified explanation changes

The source now includes bounded intermediate arithmetic steps and additional English/Hindi explanatory lines for linear equations, percentages, GST and EMI. The calculation contracts and financial disclaimers remain unchanged. Backend regression tests have run; localization, arithmetic presentation and financial/tax assumptions still need independent review. Existing clients must continue enforcing their bounded response limits.


## Experimental calculator answer speech

After displaying a valid answer, the calculator offers a separate opt-in confirmation to read that answer aloud. The new source builds a restricted local utterance rather than speaking arbitrary backend text or the calculation steps. It requests a provider-marked locally available English or Hindi voice, and requests stop on pause, input changes, explicit stop, emergency stop or timeout. These are best-effort controls, not guarantees about OS scheduling or remote effects. The system speech provider receives the answer and may transmit, retain or mispronounce it despite its offline marker; nearby listeners and accessibility services may also hear or expose it. No secure erasure is claimed. Selected debug builds and automated tests have run; synthetic UI tests verify confirmation/cancel, foreground and stale-stop gating with injected fake speech; emulator preflight tests also exercise the production controller's invalid-input, background and stale-stop rejection without starting an engine ([run #53019618591](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53019618591)). However, focus, production speech-engine behavior, stop races, accessibility, Hindi/English pronunciation and number/currency formatting remain pending. Speech-status labels have English/Hindi source strings, but their translations and accessibility behavior still require review.

A fake-controller check is supplied at `android-app/tools/run_math_speech_fake_checks.sh` and pure speech-text cases are included in `run_math_result_host_checks.sh`. These fake-controller and pure host checks do not exercise Android's real engine or establish privacy, pronunciation, UI or device behavior.

Clear and pause suppress late synthetic TLS responses in the emulator. This does not cancel or undo a request already sent to the server or securely erase copies. Process death, real providers and physical-device lifecycle/network behavior remain pending.

## Explanation consistency checks

GST output now includes the corresponding inclusive or exclusive formula and
indicates which amount was rounded before the subtraction or addition. EMI
output distinguishes zero-interest division from the fixed-rate amortization
formula, identifies the nominal annual-rate convention and states the equal
payment and no-fee assumptions. The wording remains an estimate, not financial
or tax advice. Neither text nor the computation accounts for variable rates,
fees, taxes on fees, lender-specific rounding, payment timing or final-payment
adjustments.

`test_math_explanation_consistency.py` independently checks displayed operands,
intermediate calculations, linear isolation, percentage rounding, GST component
reconciliation and EMI values against rational arithmetic in both language
modes. Seeded input examples and selected boundaries are covered; the checks do
not establish linguistic quality, pronunciation, professional tax/financial
correctness, real lending terms, accessibility or physical-device behavior.
The original financial notice remains in the HTTP response. Independent human
Hindi/English language and tax/financial reviews are still required.

### Unverified temporary answer list

The calculator source now offers an explicit, in-memory-only list of up to five
saved answer values. Saving requires a separate tap; calculation inputs and
steps are not automatically copied into the list. Items can be removed singly or
all at once; the list clears when the screen pauses or is disposed and is scoped
to the current client. The normal form Clear button does not clear saved answers.
This is not secure erasure, durable account history, or a guarantee that an
answer does not itself contain sensitive information. The added code and
synthetic tests are not yet built or run; they are not included in prior CI.
