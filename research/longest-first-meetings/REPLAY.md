# Manual replay

No software is needed. This check covers only `longest-first-meetings:C001`.

1. Read the three intervals in [the witness](evidence/witness.md). Check
   that each has integer endpoints and positive length.
2. Subtract starts from ends. Expect lengths 2, 3, 2, so B must go first.
3. Check the pairs. A and B overlap, B and C overlap, and A and C are
   disjoint. Expect longest-first to stop at one and the optimum to be
   exactly two, since the only three-meeting subset contains overlaps.
