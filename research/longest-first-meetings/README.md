# Longest-first meetings

Can the rule “always schedule a longest remaining compatible meeting”
pick fewer meetings than the optimum for half-open integer intervals?

**Yes.** Claim `longest-first-meetings:C001` gives three meetings where
longest-first schedules one and the optimum schedules two. The longest
meeting is unique, so tie-breaking cannot fix this example.

The objective is to maximize the number of meetings, and a meeting is
compatible if it is disjoint from every already selected meeting. The
result concerns finite sets of positive-length half-open intervals with
integer endpoints. It does not quantify how poorly the rule can do.

[Exact witness and proof](evidence/witness.md) · [Manual replay](REPLAY.md)

The fresh Codex session checked the lengths and all three pairwise relationships by hand. A separate acceptance check subsequently enumerated all subsets to confirm the optimal count. There is no machine recipe registered for this topic. No failed attempts affected the result.

If a quantitative guarantee is needed, the next question is how small
the ratio of the greedy count to the optimum can get.
