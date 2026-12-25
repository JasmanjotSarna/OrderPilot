# Electrical matching evaluation

Run `..\.venv\Scripts\python.exe evaluate.py` in backend. No live inference, cloud data or customer messages are used. The script uses the actual parser, indexed terms and scoped product lookup in disposable SQLite. Labels are assigned by fixture construction independently of matcher output. Two businesses each have 600 products across 12 families. A shop nickname maps to different products in the two businesses. Both splits contain 120 messages and 360 lines. The second split changes SKU selection and phrasing but shares templates and product families. It provides limited evidence about unseen natural language.

| Metric | Development | Held-out variation |
|---|---:|---:|
| Correct first candidate on supported lines | 300/300 | 300/300 |
| Correct product within first three | 300/300 | 300/300 |
| Confident correct links | 280/300 | 280/300 |
| Explicit quantities | 316/316 | 316/316 |
| Explicit units | 316/316 | 316/316 |
| Expected specification fields recovered | 208/208 | 208/208 |
| Ambiguities detected | 20/20 | 20/20 |
| Unknowns detected | 20/20 | 20/20 |
| Hard conflicts linked | 0/20 | 0/20 |
| Invented quantities | 0/44 | 0/44 |
| Incorrect confident links | 0 | 0 |
| Foreign candidate or selected ID | 0 | 0 |
| Lines requiring manual selection | 80/360 | 80/360 |
| Mean / P95 parser time in ms | 8.37 / 18.83 | 15.00 / 42.77 |

Top-1 identification exceeds 95% on these fixtures. Automatic linking is 93.33%, below 95% if identification requires a selected link. All 20 misspelled switch cases per split stayed suggestions. Keep the manual check. Explicit quantity and unit recovery exceed 98% and 95% respectively. The 22.22% manual selection rate excludes additional human checks for missing quantities. Every final order requires owner approval.

Specifications are scored for labelled fields only. Extra attributes are not penalized. Inputs cover model numbers, decimals, multi-unit lists, Hinglish conjunctions, missing amounts, repeated lines, conflicting currents, shared ambiguous aliases and arbitrary unknown text. Repeated order requests are tested separately in the API suite. The shop aliases are business-wide, with no customer-specific override. The fixture has repeated templates and a limited typo vocabulary. Timing includes local database work during other workstation activity. Do not extrapolate these rates to a real catalogue or to AI inference.
