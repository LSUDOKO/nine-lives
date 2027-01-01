--------------------------- MODULE Ballot ----------------------------
EXTENDS Naturals, FiniteSets
CONSTANT Adopt
Nodes == 1..3
Rounds == 1..2
VARIABLES promise, votes, seen, sent
vars == <<promise, votes, seen, sent>>
Init == /\ promise = [i \in Nodes |-> 0]
        /\ votes = {}
        /\ seen = [b \in Rounds |-> {}]
        /\ sent = [b \in Rounds |-> 0]
\* A promise captures the prior accepted value at that instant. With
\* two rounds, only ballot 1 can be a prior acceptance.
Prepare(b,i) ==
    /\ promise[i] < b /\ sent[b] = 0
    /\ promise' = [promise EXCEPT ![i] = b]
    /\ seen' = [seen EXCEPT ![b] = @ \cup {<<i, IF <<1,i>> \in votes THEN 1 ELSE 0>>}]
    /\ UNCHANGED <<votes,sent>>
Send(b) ==
    /\ sent[b] = 0 /\ Cardinality(seen[b]) >= 2
    /\ sent' = [sent EXCEPT ![b] = IF Adopt /\ (\E pair \in seen[b]: pair[2]=1)
                                   THEN 1 ELSE b]
    /\ UNCHANGED <<promise,votes,seen>>
Accept(b,i) ==
    /\ sent[b] # 0 /\ promise[i] = b
    /\ votes' = votes \cup {<<b,i>>}
    /\ UNCHANGED <<promise,seen,sent>>
Next == \E b \in Rounds: Send(b) \/ (\E i \in Nodes: Prepare(b,i) \/ Accept(b,i))
Spec == Init /\ [][Next]_vars
Chosen(b) == Cardinality({i \in Nodes: <<b,i>> \in votes}) >= 2
Agreement == (Chosen(1) /\ Chosen(2)) => sent[1]=sent[2]
======================================================================
