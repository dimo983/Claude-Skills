# KA220 Cooperation Partnerships: award criteria, as an evaluator reads them

Rules below are for the **2027 call** (Erasmus+ Programme Guide 2027, Part B,
Cooperation Partnerships). They change between calls: check the guide for your
call year and the National Agency's "European priorities in the national
context" before scoring.

## Points, thresholds, tie-break

| Criterion | Max | Minimum to be funded |
|---|---|---|
| Relevance of the project | 25 | 18 (70% of 25) |
| Quality of the project design and implementation | 30 | 15 |
| Quality of the partnership and the cooperation arrangements | 20 | 10 |
| Impact | 25 | 13 |
| **Total** | **100** | **70** |

A proposal below any one minimum is rejected even if the total is above 70.
Ties are broken by the higher Relevance score, then the higher Impact score, so
these two sections must be the strongest.

Eligibility points the scorer does not cover but `plan_consistency_checker.py`
does: lump sum EUR 120,000 / 250,000 / 400,000; 12-36 months; at least three
organisations from three EU Member States or associated third countries; one
project management WP at no more than 20% of the budget; at most four
implementation WPs recommended.

## Sub-criteria (paraphrased; the guide's words win)

The ids are this skill's own labels, used in the ratings file.

### Relevance (25)
- **R1** Relevant to the objectives and priorities of the Action. Each selected priority is addressed by a concrete mechanism, not only named.
- **R2** Objectives are clearly defined, realistic and address issues that matter to the partners and target groups.
- **R3** Built on a genuine and adequate needs analysis (sourced figures, partner-specific gaps, how the needs were identified).
- **R4** Innovative and/or complementary to initiatives already carried out by the partners or others.
- **R5** European added value: results that activities in a single country could not achieve.
- **R6** Suitable for realising EU common values (human dignity, freedom, democracy, equality, rule of law, human rights) and fighting discrimination.
- **R7** Synergies between fields of education, training, youth and sport. Rate only if the proposal claims them.

### Quality of the project design and implementation (30)
- **D1** A clear and complete work plan with phases for preparation, implementation, monitoring, evaluation and sharing of results.
- **D2** Methodology and activities fit the objectives; work packages are linked (each WP says what it takes in and what it delivers).
- **D3** Realistic timing; no activity uses a result before it exists.
- **D4** Cost-effectiveness: each activity has a proportionate, justified amount.
- **D5** Quality control, monitoring, evaluation and risk management are concrete (who, when, which tool, which threshold).
- **D6** Inclusive design and accessibility, with measurable commitments for participants with fewer opportunities.
- **D7** Green practices, measurable.
- **D8** Digital tools and learning methods; participation and civic engagement.
- **D9** Where there are training, teaching or learning activities: appropriateness, practical arrangements, and recognition of learning outcomes (Europass, micro-credentials). Rate only if the project has them.

### Quality of the partnership and the cooperation arrangements (20)
- **P1** The mix of organisations has the profile, experience and expertise the project needs.
- **P2** Newcomers and less experienced organisations are involved.
- **P3** Tasks are distributed so every partner shows commitment and an active contribution.
- **P4** Effective coordination and communication mechanisms.
- **P5** Added value of any non-associated third-country partner. Rate only if there is one.

### Impact (25)
- **I1** Concrete, logical steps to integrate results into the partners' regular work.
- **I2** Potential to benefit participants, partner organisations and wider communities, with a mechanism per level (local to European).
- **I3** Results usable outside the partnership, during and after the project; open licences.
- **I4** Concrete steps to make results known and to acknowledge EU funding.
- **I5** Sustainability after the grant: who keeps what running, where, and for how long.
- **I6** How achievement of the objectives will be assessed (asked in the application form under Impact).

## Rating scale used by `award_criteria_scorer.py`

| Rating | Meaning | Typical evaluator comment |
|---|---|---|
| 0 | absent | "The proposal does not address ..." |
| 1 | weak | "described in general terms"; "not substantiated" |
| 2 | fair | "partially addressed"; "some shortcomings" |
| 3 | good | "convincingly described", minor gaps |
| 4 | excellent | "very clear, specific and measurable" |

Points per criterion = maximum x (mean rating / 4), rounded to 0.5. This is a
heuristic to show where points are lost. Real evaluators give one mark per
criterion, then a consensus mark.

## How to rate honestly

1. Rate from the form text only. What is in an annex but not in the form is
   usually not scored.
2. Quote the sentence that earns the rating in `evidence`. No quote, no rating
   above 2.
3. A claim without a number, owner or date is a 1 or 2, however well written.
4. Do not reward length. A long answer that repeats another answer loses points
   in both places.
5. Read as a tired expert on their twelfth proposal: what is missing is noticed
   faster than what is present.
