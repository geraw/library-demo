# Library test model (Provengo)

A Provengo behavioral model of the library REST service in `../sut/sut.py` (readers, books,
loans, holds). The business rules it encodes and the stories it generates are described in
[Lib_Rule.MD](Lib_Rule.MD).

## Layout

| Path | Role |
|---|---|
| `lib/utils.js` | Generic helpers: description builders, event accessors, list reads. Loaded first. |
| `data/` | Project data; a campaign may drop an endpoint override here. Loaded second. |
| `spec/js/interfaces.library.js` | The REST boundary: one request per action, EventSets, `extractEventData`, SUT-id mapping (RTV). |
| `spec/js/dal.js` | The Context model: entities, effects of successful events, queries. |
| `spec/js/lib_stories.js` | The stories: creates, deletes, reads and business-rule rejection checks. |
| `meta-spec/` | Scenario metadata and the G2 coverage-guided ensemble ranking. |
| `config/provengo.yml` | Provengo configuration. |

## Model construction and selection

The Library model is a reference example, not a fixed template for another API.
The OpenAPI contract describes operations and schemas; [Lib_Rule.MD](Lib_Rule.MD)
records the Library business semantics required to model their dependencies and
expected outcomes. The interface layer exposes REST actions, event classifiers
and logical-to-SUT identity mapping. The DAL represents the expected business
state through entities, effects and queries. Stories offer actions and checks
according to these queries and events. Interfaces and DAL share the semantic
event contract and may need to be designed together.

Sampling selects events from the behavioral model without executing HTTP requests.
G2 (`meta-spec/ensemble-code.js`) ranks candidate ensembles of generated traces
using snapshot states, temporal motifs and CTD coverage. It does not generate
traces or measure faults directly. Live execution separately checks the actual
SUT's HTTP responses and response contents. For a different API, derive the
business rules and identities from that API's verified contract, rather than
copying Library-specific rules or assuming the same coverage signals.

## Run

With `provengo` on the PATH and the service running on `localhost:23242` (`python ../sut/sut.py`):

```bash
provengo run .                 # one live scenario against the service
provengo run --dry .           # model only; stops at the first late-bound SUT id
provengo sample --size 10 .    # sample scenarios (no service needed)
provengo analyze -f pdf .      # draw the specification
provengo ensemble --size 5 .   # select a suite using the G2 ranking in meta-spec/ensemble-code.js
```

The experiment harness that runs this model guided through a scenario catalog, behind an
observer and against mutated services lives in `../ess-experiment/campaign-v013/`.
