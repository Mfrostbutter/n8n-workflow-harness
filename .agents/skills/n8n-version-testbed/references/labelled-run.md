# The labelled run

A version test is only as good as what it compares. "The execution ended in success" is not a result;
"every case ended in the state its label says" is.

## The three parts

1. **A labelled set.** Invented cases, each with the state it must end in (for a case workflow: final
   status, whether a message went out, which queue it landed in). Include the cases that must not be
   touched, the ones that must be handed back, and one that makes the model step fail.
2. **A stand-in** for every system the workflow writes to. It serves the cases, records every write,
   and can answer two questions after a run: which cases ended in the wrong state, and which were
   written more than once. It runs on the host; the container reaches it at
   `host.containers.internal` (Podman) or `host.docker.internal` (Docker).
3. **A runner** that resets the stand-in, starts the workflow on the testbed, waits for the execution
   to finish, reads the execution status over the API and the outcome from the stand-in, and prints
   one receipt line.

## Receipt line

One line per workflow per run, the same shape on every version, so two versions diff as text:

```
RECEIPT flow="<workflow name>" execution=<id> status=<success|error> cases=<handled>/<total> seconds=<n> wrong=<n> writtenTwice=<n> final={"<state>":<count>,...} ok
```

`ok` only when status is success, every case was handled, and wrong and writtenTwice are 0.

## Reading two versions

| Seen | Meaning |
|---|---|
| Same receipts on both | The build runs on both. Record version, date, counts |
| `error` on one, `success` on the other | A version effect. Read the failing node's input on the failing version |
| `success` on both, a wrong case on one | A behaviour change with no error. The expensive kind; find the node whose output differs |
| A different case fails on each run | Model variance, not the version. Run three times before saying so |

## What goes in the record

Version, date, image reference, which variant ran, the receipts, and the list of what the run did not
cover (the node types only the customer-bound files have, queue mode, their credentials).
