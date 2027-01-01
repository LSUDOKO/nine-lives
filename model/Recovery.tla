----------------------------- MODULE Recovery -----------------------------
EXTENDS Naturals
CONSTANT Max, RequireFence
VARIABLES phase, original, replacement, epoch, ticket, ack, replica, shown
vars == <<phase, original, replacement, epoch, ticket, ack, replica, shown>>

Init == /\ phase = "serving" /\ original = TRUE /\ replacement = FALSE
        /\ epoch = 0 /\ ticket = 0 /\ ack = 0 /\ replica = 0 /\ shown = 0
Write == /\ phase = "serving" /\ ack < Max
         /\ replica' = ack+1 /\ ack' = ack+1 /\ shown' = ack+1
         /\ UNCHANGED <<phase,original,replacement,epoch,ticket>>
Request == /\ phase = "serving" /\ phase' = "fencing"
           /\ UNCHANGED <<original,replacement,epoch,ticket,ack,replica,shown>>
Fence == /\ phase = "fencing" /\ phase' = "restore"
         /\ original' = FALSE /\ epoch' = 1
         /\ UNCHANGED <<replacement,ticket,ack,replica,shown>>
Restore == /\ phase = "restore" \/ (~RequireFence /\ phase = "fencing")
           /\ phase' = "check" /\ ticket' = epoch
           /\ shown' = replica /\ replacement' = TRUE
           /\ UNCHANGED <<original,epoch,ack,replica>>
Interrupt == /\ phase = "check" /\ epoch < Max
             /\ epoch' = epoch+1 /\ replacement' = FALSE /\ phase' = "restore"
             /\ UNCHANGED <<original,ticket,ack,replica,shown>>
Publish == /\ phase = "check" /\ ticket = epoch /\ phase' = "ready"
           /\ UNCHANGED <<original,replacement,epoch,ticket,ack,replica,shown>>
Next == Write \/ Request \/ Fence \/ Restore \/ Interrupt \/ Publish
Spec == Init /\ [][Next]_vars /\ WF_vars(Next)
SingleOwner == ~(original /\ replacement)
NoLostAck == phase = "ready" => (shown >= ack /\ ticket = epoch /\ replacement)
Completes == (phase = "fencing") ~> (phase = "ready")
=============================================================================
