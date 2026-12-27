from .ast_nodes import Number, Var, BinOp, Let, If, Bool, FnDef, Call, Lambda, Str, List, Rewind, Checkpoint, Spec, ADTConstructor, Match, ConstructorPattern, PatternVar, PatternWildcard,  Tuple, TuplePattern
from .evaluator import closure, Builtin, call_builtin, apply_op, BUILTINS, Effect, Partial, TauPath, TauADT, match_pattern  #The CEK machine reuses the naive evaluator's builtin impelementatin so that both engines agree
from dataclasses import dataclass
import math as maths
from .rpn import eval_rpn, is_arith 
#CEK machine is the step evaluator. State = (control, env, kont).
#Every part of it is in plain data, so a state can be printed,  saved, and later rewound or even interleaved with other states. It is this feature that makes the time travel aspects possible.

#These constants define Tau's default temporal wave. The amplitude is 1 so small demo branches do not finish before the rewind and switch behaviour becomes visible. The period is 16 ticks, making the wave easy to test and long enough to show several distinct scheduler states in the playground
WAVE_AMPLITUDE = 1
WAVE_PERIOD = 16
WAVE_FREQUENCY  = 2*maths.pi /WAVE_PERIOD
WAVE_PHASE = 0


#The drift is deliberately positive. It is a pacing bias rather than a strict progress requirement because negative phases do not erase retained branch frontiers. It makes forward exploration slightly longer than the rewind and switch time, and because it is multiplied by amplitude, scaling the wave scales the oscillations and forward bias together
WAVE_DRIFT = 0.14

#This is a safety limit for degenerate wave settings
#It is delilberately large so ordinary low-amplityde waves still have time to acvcumulate fractional movement.
STALL_LIMIT = 1000

#Calculates how quickly Tau's temporal focus is moving at one logical tick. Positive values move the focused branch forward, negative values begin a rewind and switch phase and zero pauses movement. The helper is separate from the contest loop so the playground and tests can inspect exactly the same sine wave that the scheduler uses.
def sine_velocity(tick, amplitude = WAVE_AMPLITUDE, frequency=WAVE_FREQUENCY, phase=WAVE_PHASE, wave_drift=WAVE_DRIFT):
    wave = amplitude * (maths.sin(frequency * tick + phase)+ wave_drift)
    return wave

#Converts the continuous wave velocity into discrete CEK work
#The wave produces fractional movement, but the machine cagn only perform whole steps, so the leftover fraction is stored in a signed carry for later ticks. 
#The carry is added before truncation because several small velocities may combine into one step; positive and negative fractions can also cancel each other instead of being rouded away
#Truncation must be towards zero rather than the floor: floor(-1.4) would incorrectly produce two backwards steps, while the velocity only  contains 1 backward step
#This helper deliberately does not reset the carry on branch switches or failures - that is scheduler  policy and belongs in the contest loop rather than in the arithmetic conversion
def velocity_to_steps(velocity, carry):
    total = velocity + carry
    if total // 1 == total/1:
        whole_steps = int(total)
    else:
        if total >= 0:
            whole_steps = maths.floor(total)
        else: 
            whole_steps = maths.floor(total) + 1
    new_carry = total - whole_steps
    return (whole_steps, new_carry)        


#a control is finished when it holds a real value. 
#This can be a number, a boolean, None, Builtin, or a closure. Bool is checked before int, as in python every bool is also an int
def is_value(x):
    return isinstance(x, bool) or isinstance(x, int) or isinstance(x, float) or isinstance(x, str) or isinstance(x, list) or x is None or isinstance(x, closure) or isinstance(x, Builtin) or isinstance(x, Effect) or isinstance(x, Partial) or isinstance(x, TauADT) or isinstance(x, tuple)

#waiting for the right operand, then the operator can be applied
@dataclass(frozen=True)
class BinOpR:
    op: str
    rightExpr: object
    savedEnv: object

#both operands are done, and the operator can be applied
@dataclass(frozen=True)
class BinOpDo:
    op:str
    leftValue: object

#the condition is done, and you have to pick the then or the else branch
@dataclass(frozen=True)
class IfKont:
    thenExpr: object
    elseExpr: object
    savedEnv: object

#the function is done, and you must now evaluate the argument
@dataclass(frozen=True)
class CallArg:
    argExpr: object
    savedEnv: object

#the argument is now done, and you must now run the closure's body
@dataclass(frozen=True)
class ApplyKont:
    funcValue:object

#The RHS is done, it can be bound, and the body continues
@dataclass(frozen=True)
class LetKont:
    name:str
    restStmts:list
    savedEnv:object

#a statement list used as the control. Programs and functions both run as one, so the machine only ever needs to evaluate expressions
@dataclass(frozen=True)
class Body:
    statements:list

#the mid-body expressions are done, so the values can be dropped, and the machine can keep going
@dataclass(frozen=True)
class Discard:
    restStmts: list
    savedEnv:object

#collecting list elements left to right - restExpres still to evaluate, accValues already collected
@dataclass(frozen=True)
class ListKont:
    restExprs:list
    accValues:object
    savedEnv:object

#Collecting positional ADT fields left to right
#Tag is retained white restExprs are evaluated aand accValues accumulates finished field values
@dataclass(frozen = True)
class ADTKont:
    tag:str
    restExprs:list
    accValues:object
    savedEnv:object

#Collecting tuple fields left to right
@dataclass(frozen = True)
class TupleKont:
    restExprs:list
    accValues:object
    savedEnv:object

#The match target has finishedor is still evaluating
#arms are retrained in source order; savedEnv is the environment outside the match
@dataclass(frozen=True)
class MatchKont:
    arms:list
    savedEnv:object


#checkpoint's work is deferred to a kont frame - when it pops, the evn snaphsot is pushed onto the trail
@dataclass(frozen=True)
class CheckpointKont:
    restStmts:list

#rewind's work is defferred in the same way - when it pops the most recent snapshot is restored
@dataclass(frozen=True)
class RewindKont:
    restStmts:list

#one small reduction. two kinds of step: an expression descends into a subexpression and pushes a frame, or a finished value pops the top frame which decides what happens next
def step(control, env, kont):
    if isinstance(control, Number):
        return (control.value, env, kont)
    if isinstance(control, Bool):
        return (control.value, env, kont)
    if isinstance(control, Str):
        return (control.value, env, kont)
    if isinstance(control, List):
        if not control.elements:
            return([], env, kont)
        return (control.elements[0], env, [ListKont(control.elements[1:], [], env)] + kont)
    if isinstance(control, Tuple):
        if control.fields == []:
            return (), env, kont
        return control.fields[0], env,  [TupleKont(control.fields[1:], [], env)] + kont
    if isinstance(control, ADTConstructor):
        if control.fields == []:
            return TauADT(control.tag, ()), env, kont
        #evaluate the firs poisitonal field and retain the tag along with remaining fields in the continuation
        return control.fields[0], env, [(ADTKont(control.tag, control.fields[1:], [], env))] + kont
    if isinstance(control, Match):
        #evaluate the taraget first and retain all arms in source order
        return control.value, env, [MatchKont(control.arms, env)] + kont
    if isinstance(control, Var):
        if control.name in env:
            return(env[control.name], env, kont)
        else:
            raise Exception(f"undefined variable {control.name}")
    if isinstance(control, Lambda):
        return (closure(control.param, control.body, env), env, kont)
    if isinstance(control, BinOp):
        #return (control.left, env, [BinOpR(control.op, control.right, env)] + kont)
        #pure arithmetic subtrees evaluate using RPN
        #anything else still handled by CEK machine
        #~50% steps saving
        if is_arith(control):
            return(eval_rpn(control, env)[0], env, kont)
        return (control.left, env, [BinOpR(control.op, control.right, env)] + kont)
    if isinstance(control, If):
        return (control.cond, env, [IfKont(control.then, control.else_branch, env)] + kont)
    if isinstance(control, Call):
        return (control.func, env, [CallArg(control.arg, env)] + kont)
    #running a body = running its statements left to right; let binds using LetKont, fndef self binds for recursion, and only the last statement's value matters
    if isinstance(control, Body):
        if not control.statements:
            return (None, env, kont)
        s = control.statements[0]
        rest = control.statements[1:]
        if isinstance(s, Let):
            return (s.value, env, [LetKont(s.name, rest, env)] + kont)
        if isinstance(s, FnDef):
            C = closure(s.param, s.body, env)
            env2 = {**env}
            env2[s.name] = C
            C.env = env2
            return (Body(rest), env2, kont)
        #cehckpoint is a statement, not an expression - it pushes a frame so the snapshot happens at pop time, then continues with restStmts
        if isinstance(s, Checkpoint):
            return (None, env, [CheckpointKont(rest)] + kont)
        #rewind pushes its frame the same way - the env restore happens at pop time
        if isinstance(s, Rewind):
            return (None, env, [RewindKont(rest)] + kont)
        if rest:
            return (s, env, [Discard(rest, env)] + kont)
        else:
            return (s, env, kont)
    if is_value(control):
        v = control
        if not kont:
            return ("halt", v, env)
        frame = kont[0]
        kont = kont[1:]
        if isinstance(frame, BinOpR):
            return (frame.rightExpr, frame.savedEnv, [BinOpDo(frame.op, v)] + kont)
        if isinstance(frame, BinOpDo):
            return (apply_op(frame.op, frame.leftValue, v), env, kont)
        if isinstance(frame, IfKont):
            if v:
                return (frame.thenExpr, frame.savedEnv, kont)
            else:
                return (frame.elseExpr or None, frame.savedEnv, kont)
        if isinstance(frame, CallArg):
            return (frame.argExpr, frame.savedEnv, [ApplyKont(v)] + kont)
        if isinstance(frame, ApplyKont):
            f = frame.funcValue
            #A builtlin call runs its implementation directly - the argument v is already a value
            if isinstance(f, Builtin):
                #inside a spec branch, commit! records effect descriptions LOCALLY rather than performing them - we don't want a loser to be doing actions
                if f.name == "commit!" and "<effects>" in env:
                    if isinstance(v, list):
                        collected = env["<effects>"] + v
                    else:
                        collected = env["<effects>"] + [v] #single effects and batches are both normalised into one ordered collection
                    env2 = {**env}
                    env2["<effects>"] = collected
                    return(v, env2,kont)
                return (call_builtin(f.name, v), env, kont)
            if isinstance(f, Partial):
                return(f.step(v), env, kont)
            if not isinstance(f, closure):
                raise Exception(f"calling non-function")
            callEnv = {**f.env}
            callEnv[f.param] = v
            return (Body(f.body), callEnv, kont)
        if isinstance(frame, LetKont):
            name = frame.name
            #the .report suffix is an internal binding marker, and is not part of the variable name that the user sees. 
            if name.endswith(".report"):
                name = name[:-7]
                if "<contest>" not in env:
                    raise Exception(f".report used wihtout a spec contest")
                v = env["<contest>"] #plain lets receive the winner value, while report lets receive the hidden contest report
            env2 = {**frame.savedEnv}
            #A spec contest can finish while evaluatirn ght eright side of let
            #its hidden machine metadata must survive the user visible binding
            if "<effects>" in env:
                env2["<effects>"] = env["<effects>"]
            if "<contest>" in env:
                env2["<contest>"] = env["<contest>"]
            if "<spec_events>" in env:
                env2["<spec_events>"] = env["<spec_events>"]
            if isinstance(v, closure):
                v.env = {**env2}
                v.env[name] = v
            env2[name] = v
            return (Body(frame.restStmts), env2, kont) 
        #most dicarded expressions are pure, so restoring the saved environment is correct.
        #However, commit! is different because it records hidden branch effects inside the environment.
        #(issue flagged by reviewer)
        #copy that hidden effect collection forward, ass otherwise each new statement forgets earlier commits
        if isinstance(frame, Discard):
            if "<effects>" in env:
                env2 = {**frame.savedEnv}
                env2["<effects>"] = env["<effects>"]
            else:
                env2 = frame.savedEnv
            return (Body(frame.restStmts), env2, kont)
        #checkpoint pops: snapshot the current env onto the <trail> lists inside env itself, capped at 100
        if isinstance(frame, CheckpointKont):
            try:
                trail = env["<trail>"]
            except:
                trail = []
            if len(trail) >= 100:
                raise Exception(f"checkpoint limit reached")
            env2 = {**env, "<trail>": trail + [env]}
            return (Body(frame.restStmts), env2, kont)
        #rewind pops : restores env from trail[-1]. sp the checkpoint stays reachable. Empty trail is an error
        if isinstance(frame, RewindKont):
            try:
                trail = env["<trail>"]
            except:
                trail = []
            if trail == []:
                raise Exception(f"rewind with no checkpoint")
            env2 = {**trail[-1], "<trail>": trail}
            return (Body(frame.restStmts), env2, kont)
        if isinstance(frame, ListKont):
            acc = frame.accValues + [v]
            if frame.restExprs:
                return (frame.restExprs[0], frame.savedEnv, [ListKont(frame.restExprs[1:], acc, frame.savedEnv)] + kont)
            return (acc, env, kont)
        if isinstance(frame, TupleKont):
            acc = frame.accValues + [v]
            if frame.restExprs != []:
                return frame.restExprs[0], frame.savedEnv, [TupleKont(frame.restExprs[1:], acc, frame.savedEnv)] + kont
            return tuple(acc), env, kont
        if isinstance(frame, ADTKont):
            acc= frame.accValues + [v]
            if frame.restExprs != []:
                return frame.restExprs[0], frame.savedEnv, [(ADTKont(frame.tag, frame.restExprs[1:], acc, frame.savedEnv))] + kont
            return TauADT(frame.tag, tuple(acc)), env, kont
        if isinstance(frame, MatchKont):
            for arm in frame.arms:
                bindings = match_pattern(arm.pattern, v)
                if bindings is not None:
                    env2 = {**frame.savedEnv}
                    env2.update(bindings)

                    #Spec metadata created while calculating the target must not be forgotten when the successful arm starts
                    if "<effects>" in env:
                        env2["<effects>"]= env["<effects>"]
                    if "<contest>" in env:
                        env2["<contest>"] = env["<contest>"]
                    if "<spec_events>" in env:
                        env2["<spec_events>"] = env["<spec_events>"]
                    return Body(arm.body), env2, kont
            raise Exception(f"no matching pattern")

        
#creates one independent timeline entry for every labelled spec branch
def spawn_spec_timelines(spec_node, env):
    timelines = []
    for (label, statements) in spec_node.branches:
        branch_env = {**env}  #copying the parent env keeps branch bindings isolated from one another
        branch_env["<effects>"] = [] #every branch starts with its own empty hidden effect collection
        initial_state = (Body(statements), branch_env, [])
        entry = {
            "label": label,
            "state": initial_state, #froniter machien state used for future CEK steps
            "trace":[initial_state], #retained states let temporal focus rewind without haaving to discard already evaluated work
            "focus":0,  #the index into the trace that is currently being observed. Starts as 0
            "frontier":0, #The furthest computed index in the trace. Also starts at 0
            "parent": None,  #the following are tree-ready fields for ensted spec, built in now for later functionality, but not needed at the moemntr
            "children": [],
            "depth": 0,
            "status":"running",
            "detail":None
        }
        timelines.append(entry)
    return timelines

#advances one timeline beyond its retained frontier
#|old states stay in trace so negative scheduler phases can rewind attention awithout discardign specualtive work
def advance_timeline(entry):
    control, branch_env, kont = entry["state"]
    #nested speculation myst fail the whole contest, so reject it before any nested timelien is stepped
    if isinstance(control, Spec):
        raise Exception("nested spec is not supported")
    new_state = step(control, branch_env, kont)
    entry["state"] = new_state
    entry["trace"].append(new_state)
    entry["frontier"] +=1 
    entry["focus"] = entry["frontier"] #The work that hasjust been computed is observed immediately in a forward phase
    return new_state


#This moves the temporal focus forward through a timeline
#Focus first catches up through retained trace entires, and only a focussed frontier extends thebranch with new CEK work, so you are not repeating completed work
def move_focus_forward(entry, step_count):
    while step_count>0:
        if entry["focus"] < entry["frontier"]:
            entry["focus"] += 1
        else:
            new_state = advance_timeline(entry)
            if new_state[0] == "halt":
                return new_state #unused velocity is irrelevant once the contest has a winner
        step_count -= 1
    return entry["trace"][entry["focus"]]

#This moves the temporal fucus backwards towards the spec origin
#The trace and frontier are deliberately preserved: rewinding attenbtion must not discard completed speculative work
def move_focus_backward(entry, step_count):
    entry["focus"] = max(0, entry["focus"] - step_count)
    return entry["trace"][entry["focus"]]


#This moves the temporal focus in the direction represented by a signed whole-step count
#Positive counts advance, negative counts reqind, and zero pauses while still returning th ecurrently observed state.
def move_temporal_focus(entry, whole_steps):
    if whole_steps > 0:
        return move_focus_forward(entry, whole_steps)
    if whole_steps <0:
        return move_focus_backward(entry, 0 -whole_steps)
    return entry["trace"][entry["focus"]]


#This chooses the next live branch in deterministic round-robin order
#later, this will be updated to a ML type choosing
#if the current branch was removed after failing, the first higher live index is used before wrapping to the start
def next_live_branch(active,current):
    if active == []:
        return None
    for position in range(0, len(active)):
        if active[position] == current:
            return active[(position + 1) % len(active)]
    for index in active:
        if index > current:
            return index

    return active[0]


#converts internal timeline entries into stable report rows in original branch order
def build_contest_report(timelines, winner_index, winner_value):
    report = []
    for index in range(0, len(timelines)):
        entry = timelines[index]
        if index == winner_index:
            report.append([entry["label"], "won", winner_value])
        elif entry["status"] == "failed":
            report.append([entry["label"], "failed", entry["detail"]])
        else:
            report.append([entry["label"], "pruned", None])  #branches still running when the contest ends are reported as pruned
    return report

#finishes the contest, replays only the winner effects, and stores report for .report bindings
def finish_spec_contest(timelines, winner_index, winner_state, parent_env, events, perform = True):
    winner_value = winner_state[1]
    winner_env = winner_state[2]
    if "<effects>" in winner_env:
        effects = winner_env["<effects>"]
    else:
        effects = []

    report = build_contest_report(timelines, winner_index, winner_value)
    #losing branch effects are never performed because only the winner's env is inspected
    contest_env = {**parent_env}
    if effects != []:
        if perform:
            call_builtin("commit!", effects)
        else:
            #deferred mode preserves the winner effecs in order instead of executring them while a trace is merely being generated
            contest_env["<effects>"] = contest_env.get("<effects>", []) + effects
    contest_env["<contest>"] = report  #the report is hidden under an internal key so normal programs cannot confuse it with user data
    contest_env["<spec_events>"] = events #hiddent internal key, following the same pattern as contest
    return (winner_value, contest_env)

#Failure removes the branch index, not its current list position; positions will shift after the removals
def fail_focused_branch(timelines, active, focus, error):
    entry = timelines[focus]
    entry["status"] = "failed"
    entry["detail"] = str(error)
    if focus in active:
        active.remove(focus)
    return next_live_branch(active, focus)


#Events are dictionaries rather than objects so they remain serialisable and replayable
def record_spec_event(events, kind, tick, wave, direction, focus, label = None, detail = None, position = None, frontier = None):
    event = {
        "kind": kind,
        "tick": tick,
        "wave": wave,
        "direction": direction,
        "focus": focus,
        "label": label,
        "detail":detail,
        "position": position,
        "frontier": frontier

    }
    events.append(event)
    return event

#steps active branch states round-robin in one Python thread until the first branch halts
def run_spec(spec_node, env, wave = None, perform = True):
    timelines = spawn_spec_timelines(spec_node, env)
    if wave == None:
        wave = {}
    amplitude = wave.get("amplitude", WAVE_AMPLITUDE)
    frequency = wave.get("frequency", WAVE_FREQUENCY)
    phase = wave.get("phase", WAVE_PHASE)
    stall_limit = wave.get("stall_limit", STALL_LIMIT)
    active = []
    for index in range(0, len(timelines)):
        active.append(index)
    #Scheduler state is contest-wide rather than branch-specific
    focus = 0
    tick = 0
    carry = 0
    ticks_without_progress = 0
    events= []
    for index in range(0, len(timelines)):
        entry = timelines[index]
        record_spec_event(events, "branch", 0, 0, 0,index, entry["label"], None, 0,0 )
    switch_after_rewind = False
    while active != []:
        velocity = sine_velocity(tick, amplitude, frequency, phase)
        direction = 0
        if velocity > 0:
            direction = 1
        if velocity <0:
            direction = -1

        if direction ==1 and switch_after_rewind:
            old_focus = focus
            next_focus = next_live_branch(active, focus)
            if next_focus != None and next_focus != focus:
                carry = 0
                focus = next_focus
                record_spec_event(events, "switch", tick, velocity, direction, focus, timelines[focus]["label"], timelines[old_focus]["label"])
            switch_after_rewind  = False

        whole_steps, carry  = velocity_to_steps(velocity, carry)
        entry = timelines[focus]
        failed = False
        try:
            focus_before = entry["focus"]
            move_temporal_focus(entry, whole_steps)
            record_spec_event(events, "tick", tick, velocity, direction, focus, entry["label"], whole_steps, entry["focus"], entry["frontier"])
        except Exception as e:
            if isinstance(entry["state"][0], Spec):
                raise e
            failed_focus = focus
            failed_label = entry["label"]
            next_focus = fail_focused_branch(timelines, active, focus, e)
            record_spec_event(events, "failure", tick, velocity, direction, failed_focus, failed_label, str(e))
            focus = next_focus
            if focus != None and focus != failed_focus:
                record_spec_event(events, "switch", tick, velocity, direction, focus, timelines[focus]["label"], failed_label)
            carry = 0
            switch_after_rewind= False
            failed = True
        if not failed:
            if entry["state"][0] == "halt":
                record_spec_event(events, "winner", tick, velocity, direction, focus, entry["label"])
                return finish_spec_contest(timelines, focus, entry["state"], env, events, perform)
            if direction == -1:
                switch_after_rewind= True
        #Forward movement through retained states also counts as progress.
        #Frontier growth is not required becasue a positive phase may first be catching up after a rewind
        if failed or entry["focus"] > focus_before:
            ticks_without_progress = 0
        else:
            ticks_without_progress += 1
        if active != [] and ticks_without_progress >= stall_limit:
            detail = f"no speculative progress for {stall_limit} logical ticks"
            record_spec_event(
                events,
                "stall",
                tick,
                velocity,
                direction,
                focus,
                timelines[focus]["label"],
                detail,
                timelines[focus]["focus"],
                timelines[focus]["frontier"]
            )
            error = Exception(detail)
            error.spec_events = events
            raise error
        tick += 1
    error  = Exception(f" all spec branches failed")
    error.spec_events = events  #Tooling can still inspect failures when no winner exists
    raise error


    
#driver-facing wrapper that treats a spec control as one atomic parent-machine step
def step_with_spec(control, env, kont, wave = None, perform = True):
    if isinstance(control, Spec):
        winner_value, contest_env = run_spec(control, env, wave, perform)
        return (winner_value, contest_env, kont)  #the paused parent continuation is preserved so the winner rejoins the caller
    return step(control, env, kont)
        
#the driver
#starts with the whole program as a Body and steps until halt
#it returns the same (result, env) as run_program, as the CEK machine is a replacement for it
def run_program_machine(statements,env, wave = None, perform = True):
    #Every program starts with the builtins bound, aso user bindings can still shadow them, as env is merged over the builtins
    env = {**BUILTINS, **env}
    if not perform:
        #The hidden collection makes ordinary commit! calls built descriptions instead of executing while a trace is generated
        env["<effects>"] = []
    state = (Body(statements), env, [])
    while state[0] != "halt":
        state = step_with_spec(state[0], state[1], state[2], wave, perform)
    return (state[1], state[2])

#This is a stepper. It is the same driver as the run_program_machine, but it records every state into a tracelist
#trace[0] is the starting state, and trace[-1] is the halt state --> this powers both the step-forward feature, and later the rewind feature
def run_stepped(statements, env, wave = None, perform = True):
    env = {**BUILTINS, **env}
    if not perform:
        #The hidden collection makes ordinary commit! calls built descriptions instead of executing while a trace is generated 
        env["<effects>"] = []
    state = (Body(statements), env, [])
    trace = [state]
    while state[0] != "halt":
        state = step_with_spec(state[0], state[1], state[2], wave, perform)
        trace.append(state)
    return trace

def fmt_val(v):
    #runtime vlaue -> a short display string
    #Closures are not exampnded, as a closure's env can contain itself, so printin git would never end
    #A boolean is checked before integers, as every boolean is also an integer in python

    if isinstance(v, bool):
        if v:
            return "true"
        else:
            return "false"
    if isinstance(v, TauPath):
        if v.allow_absolute:
            return '@path.absolute("' + str(v) + '")'
        return '@path("' + str(v) + '")'
    if isinstance(v, TauADT):
        if v.fields == ():
            return "#" + v.tag
        field_text = ", ".join(fmt_val(field) for field in v.fields)
        return "#" + v.tag + "(" + field_text + ")"
    if isinstance(v, tuple):
        if len(v) == 0:
            return "()"
        field_text = ", ".join(fmt_val(field) for field in v)
        if len(v) == 1:
            return "(" + field_text + ",)"
        return "(" + field_text + ")"
    if isinstance(v, str):
        return '"' + v + '"'
    if isinstance(v, list):
        return "[" + ", ".join(fmt_val(element)for element in v) + "]"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, Partial):
        return "partial:" + v.name.strip("<>") +"/" + str(len(v.args))
    if v is None:
        return "none"
    if isinstance(v, Builtin):
        return "builtin:" + v.name
    if isinstance(v, Effect):
        return v.name + "(" + ", ".join(fmt_val(element)for element in v.args) + ")"
    if isinstance(v, closure):
        return "fn(" + v.param + "){...}"
    return str(v)


#Pattermn nodes area not expressions, so they need a separate compact formatter
#The recursive constructor field formatting is future-proof
#only permits indentifiers and wildcards as direct fields
def fmt_pattern(p):
    if isinstance(p, ConstructorPattern):
        if p.fields == []:
            return "#" + p.tag
        field_text = ", ".join(fmt_pattern(field) for field in p.fields)
        return "#" + p.tag + "(" + field_text + ")"
    if isinstance(p, TuplePattern):
        if p.fields == []:
            return "()"
        field_text = ", ".join(fmt_pattern(field) for field in p.fields)
        if len(p.fields) == 1:
            return "(" + field_text + ",)"
        return "(" + field_text + ")"
    if isinstance(p, PatternVar):
        return p.name
    if isinstance(p, PatternWildcard):
        return "_"
    return str(p)


def fmt_node(n):
    #Ast node -> tuaish source string
    # this is sued for control, and for theexpression fields inside kont frmaes
    # bodies are plain listsof statements, and so they are handled too
    if isinstance(n, Number):
        return str(n.value)
    if isinstance(n, Bool):
        if n.value:
            return "true"
        else:
            return "false"
    if isinstance(n, Str):
        return '"' + n.value + '"'
    if isinstance(n, List):
        return "[" + ", ".join(fmt_node(element) for element in n.elements) + "]"
    if isinstance(n, Tuple):
        if n.fields == []:
            return "()"
        field_text = ", ".join(fmt_node(field) for field in n.fields)
        if len(n.fields) == 1:
            return "(" + field_text + ",)"
        return "(" + field_text + ")"
    if isinstance(n,  ADTConstructor):
        if n.fields == []:
            return "#" + n.tag
        field_text = ", ".join(fmt_node(field) for field in n.fields)
        return "#" + n.tag + "(" + field_text + ")"
    if isinstance(n, Var):
        return n.name
    if isinstance(n, BinOp):
        return fmt_node(n.left) + " " + n.op + " " + fmt_node(n.right)
    if isinstance(n, If):
        s = "if " + fmt_node(n.cond) + " then " + fmt_node(n.then)
        if n.else_branch is not None:
            s = s + " else " + fmt_node(n.else_branch)
        return s
    if isinstance(n, Call):
        return fmt_node(n.func) + " -> " + fmt_node(n.arg)
    if isinstance(n, Lambda):
        return "fn(" + n.param + "){" + fmt_node(n.body) + "}"
    if isinstance(n, FnDef):
        return "fn " + n.name + "(" + n.param + "){" + fmt_node(n.body) + "}"
    if isinstance(n, Let):
        return "let " + n.name + " = " + fmt_node(n.value)
    if isinstance(n, Spec):  #formats spec back into Tau-like source so trace output stays readable
        pieces = []
        for (label, statements) in n.branches:
            pieces.append(label + "{" + fmt_node(statements) + "}")
        return "spec{" + ", ".join(pieces) + "}"
    if isinstance(n, Match):
        pieces = []
        for arm in n.arms:
            peice = fmt_pattern(arm.pattern) + "{" + fmt_node(arm.body) + "}"
            pieces.append(peice)
        return "match " + fmt_node(n.value) + "{" + ", ".join(pieces) + "}"
    if isinstance(n, Body):
        return "{" + fmt_node(n.statements) + "}"
    if isinstance(n, list):
        out = ""
        first = True
        for item in n:
            if not first:
                out = out + "; "
            out = out + fmt_node(item)
            first = False
        return out
    if n is None:
        return "none"
    return str(n)

def fmt_frame(f):
    #kont frame -> short display string
    #savedEnv is NEVER printed, as it is a whole environment, which is huge, and can contain itself
    #Rest statements is shown as a count only, and not dumped, to keep frames one line each, while still giving an indication of progress
    if isinstance(f, BinOpR):
        return "BinOpR(" + f.op + ", " + fmt_node(f.rightExpr) + ")"
    if isinstance(f, BinOpDo):
        return "BinOpDo(" + f.op + ", " + fmt_val(f.leftValue) + ")"
    if isinstance(f, IfKont):
        return "IfKont(then " + fmt_node(f.thenExpr) + ", else " + fmt_node(f.elseExpr) + ")"
    if isinstance(f, CallArg):
        return "CallArg("  + fmt_node(f.argExpr) + ")"
    if isinstance(f, ApplyKont):
        return "ApplyKont(" + fmt_val(f.funcValue) + ")"
    if isinstance(f, LetKont):
        #updated the len to now be wrapped in a string, so that python doesn't throw a type error
        return "LetKont(" + f.name + ", " + str(len(f.restStmts)) + " left)"
    if isinstance(f, Discard):
        #Updated the len in Discard as well so that is also wrapped in a string, so that python doesn't throw a type error again
        return "Discard(" + str(len(f.restStmts)) + " left)"
    if isinstance(f, ListKont):
        return "ListKont(" + str(len(f.restExprs)) + " left)"
    if isinstance(f, TupleKont):
        return "TupleKont(" + str(len(f.restExprs)) + " left)"
    if isinstance(f, ADTKont):
        return "ADTKont(" + f.tag + ", " + str(len(f.restExprs)) + " left)"
    if isinstance(f, MatchKont):
        return "MatchKont(" + str(len(f.arms)) + " arms)"
    if isinstance(f, CheckpointKont):
        return "CheckpointKont(" + str(len(f.restStmts)) + " left)"
    if isinstance(f, RewindKont):
        return "RewindKont(" + str(len(f.restStmts)) + " left)"
    return str(f)

def format_state(state):
    #One machine state is the display string
    #state is the (control, env, kont) tuple that step() consumes and produced
    #HALT state is ("halt", value, env"), and thereis no kont any more

    control = state[0]
    resultLine = ""

    #control can be thehalt marker, a finished value, or an expression still being evaluated
    if control == "halt":
        c= "halt"
        resultLine = "result:" + fmt_val(state[1]) + "\n"
        env = state[2]
        kont = []
    else:
        if is_value(control):
            c = fmt_val(control)
        else:
            c = fmt_node(control)
        env = state[1]
        kont = state[2]

    #env is name of value; every binding is shown, including builtins
    e = "{"
    first = True
    for name in env:
        if not first:
            e = e + ", "
        e = e + name + ": " + fmt_val(env[name])
        first = False
    e = e + "}"


    #kont is a list of frames, wit the topof stack being the first. 
    #" | " is used to keep each frame readable, by acting as a separator for each frame
    k = "["
    first = True
    for f in kont:
        if not first:
            k = k + " | "
        k = k + fmt_frame(f)
        first = False
    k = k + "]"

    return "control: " + c + "\n" + resultLine + "env: " + e + "\n" + "kont: " + k
        