# HackClubTerra_Functional_Programming_Language
This is a repository for my submission to the Hack Club Terra programming competition

My submission is creating my own functional programming language, with time-travel features (by treating time as a sinusoidal wave, rather than linear), allowing for programs to revert time, and quantum features, allowing for parallel features

## Niche
Tau acts as a speculative "what-if" engine for decisions, due to its time travelling and multi-branch processing. It can be used for simulating real-world scenarios, e.g. how closing a road will affect the traffic elsewhere, as multiple factors and parameters can be fed into the machine, as they can vary across timelines, and only the winner will be output. 

## Try it
Live playground link
https://maanavnagda.github.io/HackClubTerra_Functional_Programming_Language/

## Run it locally
Run the interactive REPL:
python main.py

Run a Tau file:
python main.py examples/hello.tau

Core example programs include "lambdas.tau", "numbers.tau", "conditionals.tau", "pipelines.tau", "strings.tau", "lists.tau", and "speculation.tau"

There are also some sine scheduler examples which are there to specifically show off how the sine scheduler works (5 examples in total), and are made specifically to be copy pasted or imported into the WEB PLAYGROUND.Their main feature is the ability to see the sine wave in action, but that is not possible in a terminal. 
Currently, the amplitude, frequency, and phase instructions are comments, becasue those values are currently playground controls rather than Tau syntax (that will be added later)

## What Tau is today
- Tau is a functional programming langauge written in Python, built from a lexer,  recursive-descent parsive, naive tree-walk evaluator, and CEK step machine
- The CEK machine represents evaluation states at plain data: controls, environment, and continuation. This is what makes the execution inspectable, replayable, and suitable for the time travel aspects of Tau
- The naive evaluator and CEK machines are checked agains each other through oralce tests for their shared langauge features (the web playground only uses the CEK machine, local running in the terminal can use either with the --engine flag)
- Tau currently supportslet bindings, arithmetic with BODMAS precedence, integer and float literals, compariosn, booleans, if/elseif/else condditionals, strings, heterogeneous lists, and ;; comments
- Functions are first-class values. Tau supports named fucntions, anonymous lambdas, clousres, recursion, currying, -> function application, and |> pipelining
- Tau includes checkpoint and rewind primitives for capturig and restoring program environments, plus playground Step and Back controls for moving through execution states (and a --step flag for running in the terminal)
- Strings use backslash escapes and mixed-type concatenation. 
- Lists support heterogeneous values and the ++ append operator
- The dot operator supports postfix style operations such as x.name. The list operations .map and .filter are intentionally available only in this form as they operate exclusively on other functions
- Tau has an effect-description vocabulary: dispatch!, reroute!, page!, close!, and write! produce effect values rather than immediately performing real-world actions. commit! performs the committed effects, alowing speculative branches to describe actions without every branch executing them
- spec{label{body}, ...} creates labelled speculative branches that execute as idnependent CEK machine states. Nested speculation is currently rejected, but support will be added later. Branch failures are isolated, and total failures raise an error
- Speculative execution uses a sine-wave temporal backtracking scheduler. Positve wave phases advance the focused branch, negative phases rewind back to the speculation origin, and the next positive phase switches to another live branch
- The scheduler uses logical ticks and fractional carry rather than wall-clock time, keeping eceution deterministic, testable, replayabvle, and compatible with time travel
- The first speculative branch to ahlt wins. Failed branches are isolated, remaining branches are pruned, and only the winning branch's committed effects are kept
- The playground visualises speculation with a sine-wave diagram and one lane per branch. it shows forward movement, backward movement, branch switching, failures, winners, and pruned branches
- Amplitude, frequency, and phase controls change the speculative exploration rhythm. They are currently playground controls rather than Tau syntax, although source level wave parameters are planned
- Tau can run in the web playground, an interactive REPL, or through file execution. Command line flags select options such as the evaluator engine and stepped execution
- The builtin vocabulary now includes simple maths, strings, list, conversion, type checking, and predicate utilities, including abs, sqrt, floor, ceil, min, max, mod, upper, lower, trim, split, join, len, head, tail, reverse, sum, get, set, str, int, float, bool, type, is_number, is_int, is_float, is_string, is_list, and is_function
- File writing effects use explicit constructor paths. @path creates sandboxed relative paths, @path.absolute explicity permits absolute paths, and relative-path traversal is rejeceted
- Tau supports positional algebraice data types using constructors such as #Success and #Success(value, attempts). ADT values are immutable and compared structurally
- match expressions destructure values with constructor, variable, wildcard, and tuple patterns
- Constructor patterns require the exact tag and field count, and the first matching arm runs
- Tuples use (), (value, ) and (value1, value2) syntax. They are immutabel runtime values with structural equality and exact-arity tuple patterns
- The advanced string builtins starts_with, ends_with, contains_str, replace, chars, chunks, repeat, slice, index_of_str, capitalise, title, is_alpha, is_digit, is_space, ord, and chr are implemented
- Advanced maths builtins round, trunc, sign, exp, log, log2, log10, ln, sin, cos, tan, sec, csc, cot, asin, acos, atan, asec, acsc, acot, sinh, cosh,tanh, gcd, lcm, clamp, factorial, is_nan, is_inf are implmented
- Advanced list builtins take, drop, insert, remove_at, contains, index_of, sort, range, concat, zip, any, all, find, flat_map, partition, and enumerate are implemented
- List operations now return new lists rather than mutating their inputs
- Speculative contest metadata is preserved when match expression directly matches a spec outcome, keeping contest reports and scheduler events available after successfuly pattern matching

## Timeline so far

Week 1:
- Let bindings
- Arithmetic
- BODMAS
- Everything is an expression, and env is immutable
- Example block
- Conditionals
- Comparisons
- Booleans
- ;; comments
- Web playground

Week 2:
- Named functions (fn name(x){...}), -> application, closures, recursion
- Anonymous lambdas (fn(x){..}) which are useable anywhere a value is
- Currying - multi-argument functions as chains of single-argument ones
- |> pipelines, which desugars into a function call
- CEK step machine, where control/env/kont state is plain, printable data (CEK machine necessary for time travel capabilities)
- oracle tests asserting both engines produce the same output
- --engine flag to pick which evaluator is chosen when running locally; the playground runs fully on the CEK machine

Week 3:
- print builtin - env bojnd value that returns its arguments so pipelines can keep flowing
- builtin names are now reserved and  cannot be overwritten by user bindings
- more example programs
- step through functionality added to web playground and main cli (currently broken)
- Swapped out basic text field  for Code mirror with syntax highlighting

Week 4:
- NEWLINE token - top level newlines now separate statements (fixes lines starting with unary minus from merging into previous expression); (), [], {} still allow mult-line expressions
- Rewind - playground button allows you to step BACKWARDS through the code as well as forward, cli flags let you do the same locally, the first stage of time travel
- Step-through is now fixed, as the python helpers were moved from inline JS template strings to their own separate file, which is imported with the other files. This makes the code clearer, cleaner, and makes it easier to see errors, as well as keeping python in python files and not in html files
- Strings - added strings datatype, accessible with double quotes(""), + feature allows cross-datatype concatenation
- Lists - added lists datatype, accessible using square brackets ([]), heterogeneous by design, allowing multiple datatypes to exist in the same list
- Added appending feature to lists, through the appending (++) operator. This is for appending in general, as well as to concatenate lists with other lists, as well as other types
- consolidated apply_op, to remove duplicated code & functions, so it is now a shared operator function between evaluator, CEK machine, and RPN 
- Added floats as a datatype, so if a float is returned, it doesn't automatically crash

Week 5:
- checkpoint/rewind language primitives - snapshot and restore the environment mid-program, a persistent trail, with a 100 checkpoint cap (hard coded for now, may later be allowed to be user-configurable), works in both evaluators
- Effect vocabulary - dispatch!, reroute!, page!, write! commands that are like a todo list. They are commands which can be stored, and their results seen by the rest of the branch, but they will not be executed until the very end. This is so if there are multiple competing branches, only the final branch's todo list should be run, as it produces the optimal output, and we can only figure this out at the end
- . operator - this is for a) floats, as it is used to show decimals (e.g. 13.14), and for b) function/builtin upon function acting, where you can use function.builtin or function.function (also works for lists, sets etc), where it indicates that the builtin/function is acting on a another function.
- Map builtin - allows for a function to be easily applied to an entire list. As it requires a function, only exists as a .map, and cannot use -> or |>
- Filter builtin - allows to discard all elements from a list that cause the assigned function to evaluate to false, and keeps all the elements from the list that cause the evaluated function to evaluate to true. Once again, as there must be a function involved, filter only exists in the .filter form, and cannot use -> or |>

Week 6:
- Superposition: "spec {label{body}, ... }" runs labelled branches as independent CEK machine states in a deterministic round-robin contest. The first branch to halt wins, failed branches are isolated (to not crash the rest of the branches, as only one needs to work for a solution to be found), nested speculation is rejected, and if every branch fails, only then does the spec block fail
- Contest reports: .report binds the full ordered contest report, showing all the branches, why they failed (or if they won), and their output
- Safe speculative effects - commit! saves the effects locally, so only the winning branch executes those; all other branches have their commit! effects discarded
- Simple maths builtins: abs, sqrt, ceil, min, max, mod, floor functionality has been added to Tau
- Mathematical operators: these were deemed to be better off as symbolic operators rather than builtins. These are ** for powers, // for floor division, and % for remainder
- Simple string builtins: upper, lower, trim, split, and join have been added to Tau
- Simple list builtins: len, is_empty, head, tail, last, init, reverse, sum, get, and set (to make a list unique and remove any duplicates) have been added to Tau

Week 7:
- Sine wave temporal backtracking scheduler - positive phases advance the focused speculative branch, negative phases rewind attention toward the spceculation orgin, and retained frontiers prevent completed work from being erased
- logical ticks and fractional carry - fractional wave velocities accumulate until they become whole CEK steps, keeping execution deterministic and replayable
- Deterministic branch switching - the next positve phase after rewinding switches to another live branch, failed branches switch focus immediately, the first halted branch wins, and only the winner's effects are kept
- Scheduler event recording - tick, wave, direction, focus, switch, failure, and winner events are recorded as plain replayable data 
- playground timeline visualisation - the playgrouind draws the sine wave and one lane per branch, showing forward movement, backward movement,switching, failure, winning, and pruning.
- Wave controls - amplitude, frequency, and phase controls change the speculative exploration rhythm  and can change which branch wins
- Failure visualisation - isolated failure, immediate focus switching, total speculation failure, and winenr selection are visible in the timeline diagram
- Playground polish - spec/checkpoint/rewind syntax highlighting, clearer error output, improved visualisation layout, and step/back controls that use the same wave settings as run
- simple misc builtins - str, int, float, bool, type, is_number, is_int, is_string, is_bool, is_float, is_list, and is_function added

Week 8:
- Concrete effect system - dispatch!, reroute!, page!, close!, and write! produce effect descriptions, while commit! performs only effects from the winning speculative timeline
- Constructor paths - @path -> "relative-file" creates a sandboxed relative path, while @path.absolute -> "/absolute/file" explicitly permits absolute-path writes
- Safe file writes - write! is curried path-then-content, writes real UTF-8 files only when commited, rejects relative-path traversal, and requires .absolute for absolute paths
- Ordered winner-only efects - speculative branches collect effects without executing them, multuiple commited effects remain ordered across statements, losing branch effects are discraded, and the only the winning branch's collection is replayed
- Structured action output - committed effects prodcue visible action ... lines rather than hidden side effects
- Playground effect integration - Run displays committed action output, written Pyodide files can be inspected or downloaded, and Step defers trace-gerneation effects before committing them exactly once at the final displayed state
- First end to end what if scenario examples/bridge_closure_what_if.tau compares bridge response timelines; the fast clsoe_bridge timeline wins, writes closure-plan.txt, and demonstrates that losign inspection/monityoring actions never execute
- Browser verification - the scenario winner, action log, wave/lane visualisation, pyodide file inspection/download, and Step's deferred one time write were manually verified in the playground
- First advanced string builtin - words, splits text into whitespace separated words, ignoring repeated whitesapce and returning an empty list for empty input


Week 9:
- Positional ADT constructors - #Tag creates a zero-field value, while #Tag(x,y) creates an immutable positional tagged value with structural equality
- Pattern matching - match epxressions support constructor, variable, wildcard, and tuple patterns; constructor matching requires the exact tag and arity, arm bindings are local, and the first matching arm wins
- CEK machine support - constructors and match expressions run in both the naive evaluator and CEK machine, with oracle and time-travel regression coverage
- Tuples - empty(), singleton (value, ) and nmutli-field (value1, value2) tuples are immutable structural values; tuple patterns destructure them with exact arity
- Playground support- ADTs and tuples display using Tau syntax in run, scheduler payloads, and Step traces, while match, #, and @ recievve syntax highlighting
- Bridge scenario conversion - exampels/bridge_closure_what_if.tau now returns a #Success outcome carrying the winning effect plan, destructures it with a match, and preserves the original committed output
- Hidden metadata fix - updating above example highlighted an error (which a test in the test suite picked up). Fixed error, so speculative events are now preserved when a spec contest finishes on the right hand side of a let binding 
- Advanced string transformation builitns - replace (substitutes every occurence), chars(converts text to characters), chunks (splits fizxed sized pieces), repeat (repeats text), and slice (extracts a start/end section) have been implemented but are untested
- Advanced string search builtins - starts_with (checks to see if text starts with a prefix), ends_with (checks to see if text ends with a suffix), contains_str (checks to see if text contains a substring), aand index_of_str (returns the first zero-based substring position or none when absent) have been implemented, but are untested
- Advanced string classification and character builtins- capitalise (uppercases the first letter, lowercases the rest), title (capitalises the starting letter of each word), is_alpha (checks if a text is only letters), is_digit (checks if a text is only digits), is_space (checks if a text is only whitespace), ord (returns a character code), and chr (converts a code back to a character) have been implemented but are untested.


Week 10:
- Advanced string builtins are now fully tested across the naive evaluator, CEK machine, oracle comparisons, and deterministic time travel traces
- Advanced general maths builtins - round (rounds to the nearest integer), trunc (removes the fractional part of a float), sign (returns 1, -1 or 0 based on the sign of the input), factorial (evaluates the factorial of the input), is_nan (checks for not a number), and is_inf (Checks for infinite values) are implemented and tested
- Advanced exponential and logarithmic builtins - exp (raises e to a power), log (logarithm of a chosen base), log2 (logarithm specifcially of base 2), log10 (logarithm specfically of base 10), and ln (logarithm specifically of base e (also called natual log)) are implemented and tested
- Advanced trigonometric builtins - sin (sine function), cos (cosine function), tan (tangent function), sec (secant function), csc (cosecant function), cot (cotangent function), asin (arcsin function), acos (arccos function), atan (arctan function), asec (arcsec function), acsc (arccosec fuction), acot (arccot function), sinh (hyberbolic sine function), cosh (hyperbolic cosine function) and tanh (hyperbolic tangent function) have been implemented and tested
- Advanced integer and range maths builtins - gcd (finds the highest common factor between two numbers), lcm (finds the lowest common multiple of two numbers), and clamp (restricts a number inside bounds) are implemented and tested
- Advanced list position builtins - take (keeps the first n elements), drop (removes the first n elements), insert (adds a value at a given index), and remove_at (removes the element at the given index) are implemented and tested
- Advanced list search and ordering builtins - contains (checks whether a value exists), index_of (finds the position of the first matching item), sort (orders numbers or strings), and range (creates an scending numberic list of step 1 (works with floats and integers)) are implemented and tested
- Advanced list combination builtins - concat (flaattens lists by one level), zip (pairs two lists together), and enumerate (adds positions to values) are implemented and tested
- Advanced list functions builtins - any (checks whether at least one element matches), all (checks whether every element matches), find (returns the first match), flat_map (maps then flattens by one layer), and partition (splits matching from non-matching values) are implemented and tested
- Flagged error with MatchKont (same bug as with LetKont) now fixed - matching directly on a spec outcome now preserves contest reports and scheduler events in the successful branch insteaad of dropping the branch timeline metadata
- Initial implementation (non functioning as not complete) of advanced misc builtins