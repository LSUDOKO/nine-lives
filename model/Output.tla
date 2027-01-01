----------------------------- MODULE Output ------------------------------
EXTENDS Naturals
CONSTANT Max, DurableFirst, CheckTerm
VARIABLES ack, replica, primary, term, pending, oldReply, stale, lost, isolated
vars == <<ack, replica, primary, term, pending, oldReply, stale, lost, isolated>>

Init == /\ ack=0 /\ replica=0 /\ primary=0 /\ term=1
        /\ pending=FALSE /\ oldReply=FALSE /\ stale=FALSE /\ lost=FALSE /\ isolated=FALSE

Issue == /\ ~pending /\ ack < Max /\ pending'=TRUE
         /\ UNCHANGED <<ack,replica,primary,term,oldReply,stale,lost,isolated>>

Save == /\ pending /\ replica=ack /\ replica'=ack+1
        /\ UNCHANGED <<ack,primary,term,pending,oldReply,stale,lost,isolated>>

Execute == /\ pending /\ term=1 /\ primary=ack /\ ~lost
           /\ (~DurableFirst \/ replica=ack+1)
           /\ primary'=ack+1 /\ oldReply'=TRUE
           /\ UNCHANGED <<ack,replica,term,pending,stale,lost,isolated>>

Fail == /\ ~lost /\ lost'=TRUE
        /\ UNCHANGED <<ack,replica,primary,term,pending,oldReply,stale,isolated>>

Partition == /\ isolated'=~isolated
             /\ UNCHANGED <<ack,replica,primary,term,pending,oldReply,stale,lost>>

Release == /\ pending /\ oldReply /\ ~isolated
           /\ (~CheckTerm \/ term=1)
           /\ ack'=ack+1 /\ oldReply'=FALSE /\ pending'=FALSE
           /\ stale'=(term=2)
           /\ UNCHANGED <<replica,primary,term,lost,isolated>>

Fallback == /\ pending /\ replica=ack+1
            /\ (term=2 \/ isolated \/ lost)
            /\ term'=2 /\ ack'=ack+1 /\ pending'=FALSE
            /\ UNCHANGED <<replica,primary,oldReply,stale,lost,isolated>>

Advance == Issue \/ Save \/ Execute \/ Release \/ Fallback
Spec == Init /\ [][Advance \/ Fail \/ Partition]_vars /\ WF_vars(Advance)
SafeAck == ack <= replica
Exclusive == ~stale
Progress == (lost /\ pending) ~> ~pending
=============================================================================
