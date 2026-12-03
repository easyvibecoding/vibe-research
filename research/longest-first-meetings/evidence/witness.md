# Exact witness

The input consists of three half-open intervals with integer endpoints:
A = [0,2), B = [1,4), C = [3,5). Their lengths are 2, 3, and 2.

Longest-first must pick B because it is uniquely longest. A intersects B
on [1,2), and C intersects B on [3,4). Neither remaining meeting is
compatible with B, so the rule stops with one meeting.

A and C are disjoint, so two meetings can be scheduled. All three cannot
be scheduled because A and B intersect. The optimum is therefore exactly two.
