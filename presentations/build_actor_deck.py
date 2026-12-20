"""Builds ActorConsideration.pptx (and .odp via LibreOffice) from slide data.

Source material: docs/proposals/ActorConsideration.md and
docs/proposals/ActorConsideration_Analysis.md. Run:

    python3 -m venv /tmp/deckenv && /tmp/deckenv/bin/pip install python-pptx
    /tmp/deckenv/bin/python docs/presentations/build_actor_deck.py
"""

import subprocess
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

OUT = Path(__file__).parent
NAVY, TEAL, GREY, RED = RGBColor(0x12, 0x2B, 0x4A), RGBColor(0x0E, 0x8A, 0x8A), RGBColor(0x55, 0x55, 0x55), RGBColor(0xB0, 0x3A, 0x2E)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def _text(slide, x, y, w, h, paras, size=20, color=NAVY, bold=False, mono=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = para.add_run()
        r.text = p
        r.font.size, r.font.bold, r.font.color.rgb = Pt(size), bold, color
        r.font.name = "DejaVu Sans Mono" if mono else "DejaVu Sans"
        para.space_after = Pt(8)
    return box


def slide(title, bullets=None, notes="", section=None, code=None, table=None, size=22, image=None, side_image=None, width=12.1):
    s = prs.slides.add_slide(BLANK)
    bar = s.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(1.1))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()
    _text(s, 0.5, 0.18, 12.3, 0.8, [title], size=30 if len(title) < 48 else 22, color=RGBColor(255, 255, 255), bold=True)
    if section:
        _text(s, 0.5, 7.0, 6, 0.4, [section], size=11, color=GREY)
    y = 1.4
    if bullets:
        h = 5.4 if not (code or table) else 2.6
        _text(s, 0.6, y, width, h, ["•  " + b for b in bullets], size=size)
        y += h
    if code:
        _text(s, 0.6, y, 12.1, 7.0 - y, code, size=16, color=TEAL, mono=True)
    if table:
        rows, cols = len(table), len(table[0])
        t = s.shapes.add_table(rows, cols, Inches(0.6), Inches(y if bullets else 1.5), Inches(12.1), Inches(0.5 * rows)).table
        for r, row in enumerate(table):
            for c, val in enumerate(row):
                cell = t.cell(r, c)
                cell.text = str(val)
                for p in cell.text_frame.paragraphs:
                    for run in p.runs:
                        run.font.size = Pt(16)
                        run.font.bold = r == 0
    if side_image:
        s.shapes.add_picture(str(side_image), Inches(9.6), Inches(1.6), width=Inches(3.2))
    if image:
        from PIL import Image
        iw, ih = Image.open(image).size
        pw = min(12.3, 6.1 * iw / ih)
        s.shapes.add_picture(str(image), Inches((13.333 - pw) / 2), Inches(1.25), width=Inches(pw))
    s.notes_slide.notes_text_frame.text = notes
    return s


def divider(title, sub, notes):
    s = prs.slides.add_slide(BLANK)
    bg = s.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()
    _text(s, 0.8, 2.2, 11.5, 1.6, [title], size=40, color=RGBColor(255, 255, 255), bold=True)
    _text(s, 0.8, 4.4, 11.5, 1.5, [sub], size=24, color=RGBColor(0x9F, 0xD8, 0xD8))
    s.notes_slide.notes_text_frame.text = notes


def demo(n, title, shows, steps, notes):
    slide(f"DEMO {n}: {title}", [f"Shows: {shows}"] + steps, notes, section=f"Live demo {n}", size=22)


# ---------------------------------------------------------------- Intro (not timed)
divider(
    "Actors, RPC, or Dataflow?",
    "Choosing an execution model for a distributed graph database: a proposal, a spike, and what we measured",
    "INTRO (part of the 10 minutes of intro/Q&A). Introduce yourself; state the audience contract: people who "
    "model and build distributed systems. Promise: three short demos, numbers with their caveats, and an honest "
    "list of what is NOT done. Mention up front that the proposal is not complete; the closing section lists it.",
)
# ---------------------------------------------------------------- Part 0
ASCII = "(v:Vital)ﮩ٨ـﮩﮩ٨ـ[e:Edge]ﮩ٨ـﮩﮩ٨ـ()"
s0 = slide(
    "Part 0: What is VitalEdge?",
    image=OUT / "img" / "same_query.png",
    notes="PART 0, part of the 10 minutes of intro (about 2 minutes). Show, do not tell. Do not name either system on "
    "this slide. Left: a single-node graph database, one machine and one copy. Right: a clustered graph database "
    "that scales out, survives network partitions and stays consistent. The Python client sends the same Cypher "
    "to each and gets the same rows; the only difference is what happens when you need more than one machine or "
    "the network breaks. Then reveal: the right-hand system is VitalEdge, github.com/spaceqraft/vitaledge, and "
    "this talk is about how a query executes across its partitions. The query and rows are illustrative. The "
    "ASCII art is a property-graph pattern: a (v:Vital) vertex joined to an (e:Edge) vertex, a nod to the name.",
)
s0.shapes.add_picture(str(OUT / "img" / "spaceqraft.png"), Inches(12.2), Inches(0.12), width=Inches(0.86))
_text(s0, 0.6, 6.75, 8.5, 0.5, [ASCII], size=18, color=TEAL, mono=True)
_text(s0, 8.6, 6.8, 4.4, 0.4, ["github.com/spaceqraft/vitaledge"], size=14, color=GREY)
slide(
    "Placement: consistent hash and replication",
    image=OUT / "img" / "ring_replication.png",
    notes="Show, do not tell. A vertex id is hashed onto a ring and lands in one partition; its properties and its "
    "adjacency live there. Outbound adjacency is placed by the source vertex's id and inbound adjacency by the target's, "
    "so for (u1)-[:MEMBER_OF]->(g1) the edge is stored with u1 (outbound) and with g1 (inbound). An edge is never "
    "placed by hashing its own id. Each partition is replicated: a leader plus replicas on other nodes; if a leader is "
    "lost a replica is promoted (fault-injection tests exercised crash, restart and promotion). The table is "
    "schematic: six partitions and a round-robin leader layout are illustrative, not a real topology. The causal "
    "clock, when it arrives, is per partition, so the partition is the unit of ordering as well as placement.",
    section="Part 0",
)
slide(
    "Reads: indexes for IDs, columns for properties",
    image=OUT / "img" / "columnar_reads.png",
    notes="Show, do not tell. The query is a property-value lookup that returns one property. Step 1: an explicit "
    "secondary index on Movie.year yields vertex IDs only; index entries are placed by hash of (index, value), not by "
    "vertex id. Step 2: the read names the columns it needs (here title), so only that property is read from each "
    "owner partition; the other properties are not touched. Whole-entity hydration is a fallback, not the default "
    "(GRAPH_ORIENTATION Invariant 5: IDs first, properties later). Why this drives the design: graph queries are "
    "typically sparse projections plus index lookups, so a columnar layout avoids reading and moving bytes the "
    "query never needed, which matters most when frontiers cross the network. Property names and counts are "
    "illustrative.",
    section="Part 0",
)
# ---------------------------------------------------------------- Part 1
divider("Part 1: The question", "What is the physical plan at runtime?", "Section 1, about 8 minutes including demo 1.")
slide(
    "Context: Command -> Planning -> Execution",
    image=OUT / "img" / "lifecycle.png",
    notes="Show, do not tell. A client submits a Cypher command. The pattern is deliberately branching: alice and bob "
    "both MEMBER_OF a shared group g, then g fans out to resources via CAN_ACCESS. A single linear path would hide the "
    "difference between the alternatives in this proposal; a branch exposes it. Planning is parse, AST, logical plan, "
    "physical plan: short, synchronous, single node. Execution is index lookups, traversals, filtering, aggregation, "
    "fan-out and result collection: distributed, parallel, cancellable, possibly long-running. Plans are trees drawn "
    "root-first, as EXPLAIN does: the root (Project) is at the top, leaves (the index seeks) at the bottom, and rows flow "
    "up toward the root. The logical plan says what; the physical plan says where and how, each node placed on the "
    "partition that owns its data. Point at the Join: a node with two children has two predecessors that must both "
    "complete before it can run. That is a synchronization point, and the alternatives differ in where it lives and how "
    "many unnecessary ones exist: hop-by-hop syncs every stage at the coordinator; the question is which syncs are "
    "required and which are artifacts of the call structure. Caveat: the trees are schematic, not real EXPLAIN output, "
    "and the spike measured linear chains, not joins like this one; do not claim measured results for the branching case. "
    "Today the coordinator plans, then fans out over gRPC request/response. The alternative evaluated: a query-scoped "
    "actor (Hollywood in Go) owning execution with peers talking directly. Planning and execution are different "
    "activities and need not share a model. Question to leave with the audience: is execution a call hierarchy, or a "
    "graph of communicating entities?",
    section="Part 1",
)
slide(
    "Hop-by-hop: the coordinator is a barrier after every phase",
    image=OUT / "img" / "hop_by_hop.png",
    notes="Today's executor, illustrative 2-hop query with a target filter. Solid arrows are requests, dashed grey are "
    "responses. Every phase (scan, hydrate, adjacency) is a full fan-out the coordinator waits on, then it binds and "
    "filters locally before the next hop; the bind steps are omitted for space. Measured today: 4/6/6 barriers for "
    "1-hop+filter, filtered 2-hop and 3-hop, identical on 1 and 3 nodes, so structural. Hydration exists because target labels and properties "
    "live on owner(target), not owner(source). The frontier and hydrated entities all pass through the coordinator.",
    section="Part 1",
)
slide(
    "Direct propagation: owners forward, the coordinator keeps a ledger",
    image=OUT / "img" / "direct_propagation.png",
    notes="Spike design (VEG_CHAIN_ONEWAY=1), same query. The coordinator sends one entry carrying snapshot, leases "
    "and a chain key. Each owner reads its level, forwards vertex IDs (not entities) to child owners without waiting, "
    "and sends the coordinator a report: consumed message id, child ids, level, counts. The coordinator completes when "
    "every sent id is consumed. Owner(target) filters locally, so rejected targets never travel. Cancel, deadline, "
    "snapshot and the final result stay at the coordinator (design decision Q3). Costs: more coordinator messages "
    "(up to 41 vs 1 RPC for 4 hops at degree 20) and a termination protocol. Does not help 1-2 hops. Gain is "
    "0.90x (2-hop, slower) to 1.44x (4-hop) measured at 5 ms emulated RTT on one box. Diagram is schematic, not a trace.",
    section="Part 1",
)
slide(
    "Fixed inputs: why vertex-local adjacency stays",
    image=OUT / "img" / "fixed_inputs.png",
    notes="Show, do not tell. Left: today an edge lives with its source vertex (owner(edge) = owner(source)); the target's "
    "labels and properties live on owner(target), so a hop that needs target data costs an extra leg. That is the "
    "temptation: place neighbours together (community partitioning) or copy target properties onto the edge, and the "
    "hop is answered on one partition. Middle: the gain is real, the price is higher. Placement stops being a pure "
    "function of the id, so finding an owner needs a directory lookup, which is itself a network leg. Updates fan out "
    "to every copy, giving write amplification and cross-partition consistency work. Communities and supernodes skew "
    "load and rebalancing moves data. And it is query-shaped storage, which the project's graph-orientation rules "
    "prohibit as a benchmark fix. Right: we hold the invariant because the cost is already low (one adjacency barrier "
    "per hop) and what remains, the target filter, can be attacked in execution (owner(target) filters locally) "
    "without touching storage. Network cost dominates local cost: a barrier is about one RTT plus 0.3-0.5 ms of local "
    "work, so CPU is spent to save legs. Caveat: the 5 ms RTT is emulated on one box; the bar is illustrative of the "
    "ratio, not a real-network measurement. Other fixed inputs, stated verbally: consistent-hash placement; actors per "
    "partition or operator, never per vertex; coordinator role is intentional (design decision Q3); move vertex IDs, "
    "not hydrated entities or paths. Two candidates were rejected outright: actor-per-vertex and actors exchanging "
    "hydrated entities. Constraints, not benchmarks, drive architecture here.",
    section="Part 1",
)
slide(
    "The answer: yes, conceptually, with three limits",
    image=OUT / "img" / "limits.png",
    notes="This is the thesis slide, part one. Central question: is a physical plan more naturally a runtime graph of "
    "communicating entities than a call hierarchy? Conceptually yes. Three limits. (1) The gain is shape-dependent: "
    "measured speedups of 0.90x, 1.08x and 1.44x for 2, 3 and 4 hops at 5 ms emulated RTT on one box, well under the "
    "original model's prediction, and 1-hop has no barrier to remove. Point and one-hop queries gain least. (2) A runtime graph does "
    "not require actors. What delivers the benefit is an explicit per-query dataflow graph, direct owner-to-owner "
    "frontier streams with batching and backpressure, and a completion and cancellation protocol rooted at the "
    "coordinator. Actors are one way to express that; gRPC bidirectional streams are another. (3) Semantic barriers "
    "remain, for example level boundaries in ALL SHORTEST. Only artifact barriers can go. Caveat: one box, emulated RTT; "
    "real multi-host validation is open work.",
    section="Part 1",
)
slide(
    "So: dataflow for the data plane, RPC for the control plane",
    image=OUT / "img" / "planes.png",
    notes="Thesis slide, part two: the classification. The coordinator stays the control plane (design decision Q3): "
    "plan, snapshot and leases, deadline, cancel, the termination ledger and the final result, over request/response "
    "RPC. The data plane is owners exchanging vertex-ID frontiers directly, batched with backpressure; no hydrated "
    "entities and no whole paths cross the network. Owners report consumed message ids back to the coordinator, which "
    "completes when sent equals consumed. Planning is a call hierarchy and execution is a runtime graph; they are "
    "different activities and need not share one model. Leave the audience with: the benefit comes from the dataflow, "
    "not from the word actor.",
    section="Part 1",
)
slide(
    "Revision: count barriers, not hops",
    image=OUT / "img" / "revision.png",
    notes="A learning worth stating: the initial framing was wrong. Left: the naive mental model. Replace gRPC "
    "request/response with actors and you save one network leg per hop, 4 legs becomes 3. That was the first draft. "
    "The owner challenged it, and the measurements agreed: it counts the wrong thing. Right: what the work showed. "
    "Today each pattern element costs an adjacency fan-out, a hydration fan-out and a coordinator bind, with the whole "
    "frontier held at the coordinator. What costs time is the barrier after each leg, not the leg. Some barriers are "
    "required by Cypher semantics and stay: one snapshot per query, completion before aggregates or ORDER BY, "
    "level completion for shortest-path, clause boundaries with mutation, and limits, cancel and deadline. The rest "
    "are artifacts of coordinator-centric execution and are candidates for removal, each justified per operator; the "
    "default stays the barrier. The useful question became: which barriers does Cypher semantics actually require? "
    "Monotone computations (reachability, distinct targets) need no per-level coordination (CALM). Trail uniqueness "
    "is a function of one path, so it can run at the receiving owner.",
    section="Part 1",
)
slide(
    "Demo: Movie Recommendations",
    image=OUT / "img" / "demo_movies.png",
    notes="DEMO (about 4 min). Three beats: load, query, review. REHEARSE and pin the exact commands before the talk; I "
    "did not run them while building this deck. Keep a pre-loaded cluster and recorded output as a fallback. "
    "(1) Load from CSV: movies.csv and ratings.csv through the Python loader and vegclient (VegClient.execute) using "
    "Cypher parameters, in batches; assets: benchmarks/harness/movie_loader.py, movie_fixture.py, "
    "benchmarks/movie-recommendations/queries/ingest_*.cypher, fixtures/ratings-1000. (2) Execute queries: "
    "queries/peer_candidates.cypher, the full recommendation formula for one target user: find peers with similar "
    "ratings on shared movies, take what they rated highly that the target has not seen, rank by similarity-weighted "
    "score. Call out the shape: user, rated, movie, rated-by, peer, rated, candidate. It is multi-hop, the workload "
    "class where barrier cost shows up and the rest of the talk is about. (3) Review results: rows come back to Python "
    "in the same shape as against a single node; if time allows run against 1 node and 3 nodes and show the top-n "
    "match. The table on the slide is a placeholder; the demo shows real output. Message to land: the same Cypher "
    "works from Python, not a Go-only ecosystem.",
    section="Live demo 1",
)

# ---------------------------------------------------------------- Part 2
divider("Part 2: Measure before changing", "Where does the coordinator's time go today?", "Section 2, about 10 minutes.")
slide(
    "Finding: latency = barriers x round trip",
    image=OUT / "img" / "barriers_rtt.png",
    notes="Method, in one breath: an additive trace under Engine.Profile records scan, adjacency, hydrate, aggregate and "
    "bind spans with start, duration and bytes. Harness: TestBarrierBreakdown on 3 nodes, 3 partitions, RF 3, real gRPC "
    "in one process; RTT emulated by a delaying TCP proxy (spin-wait, because time.Sleep rounds to about 1 ms). Data: "
    "2,000 airports, about 12,000 routes (uniform sources, Zipf destinations). Noise was 10-20 percent run to run. "
    "Stress that nothing here measures an actor design: none existed; this is the baseline every later claim is "
    "compared with. Top: the 3-hop query is six fan-outs the coordinator waits on in sequence, so at 5 ms RTT it "
    "takes 23.3 ms versus 2.1 ms at RTT 0 (re-measured on the pre-spike tree; the earlier campaign saw 9 barriers, 39.4 ms). The chip order is schematic. Bottom: wall time at RTT 0 and 5 ms for each "
    "query with its barrier count (4, 5, 6, 6, 8); at 5 ms wall time rises with barrier count, at 0 ms fixed-hop queries are nearly flat. "
    "Barrier counts are identical on 1 and 3 nodes, so they are structural. Each hop costs one adjacency "
    "barrier (source partition, co-located); target hydration is now fused so a 3-hop anonymous query has 3 adjacency, "
    "2 scan and 1 end-vertex hydrate barriers. Attribution: at 5 ms the time outside traced fan-outs is 0.2-0.5 ms for fixed hops, so wall time is the barriers; coordinator "
    "compute is visible only for 4-hop all-ends (5.4 ms) and *1..4 (7.4 ms). An earlier cut of this harness took the trace from the fastest run but wall "
    "from the mean over origins, which looked like two RTTs unaccounted for; that was an accounting error, now fixed, and the one-way chain is now a traced span. One box, emulated RTT.",
    section="Part 2",
)
slide(
    "Locality already removes hops, and bounds the gain",
    image=OUT / "img" / "locality.png",
    notes="Learning: an honest baseline shrank the claim. Top: what is co-located today. A vertex's outbound adjacency, "
    "edge properties and the source vertex's properties are on owner(source), so one request enumerates edges, applies "
    "edge predicates and dedups with no extra hop; that is why there is one adjacency barrier per hop. The target's "
    "labels and properties live on owner(target): the only reason a hop needs a second partition. A hop that uses only "
    "the source, edge and edge type needs no target-side access, so direct propagation adds little; it helps most "
    "when a hop needs target-owned data and the frontier grows. Bottom: for 3-hop the model said about 2.2x against "
    "today's executor; after cheap gRPC-level fixes (reasoned, not built) the attributable gain is about 1.75x, "
    "and nothing for 1-hop; the spike measured 1.08x at 5 ms emulated RTT on one box. Two barriers (hydrate:root and the "
    "independent second root scan) can be dropped without any direct propagation; those are listed in Remaining Work "
    "item 7 and are not built. State gains against that improved baseline.",
    section="Part 2",
)
slide(
    "Invariants as an engineering tool: what they forced",
    image=OUT / "img" / "invariants_held.png",
    notes="Show how invariants steered the work; each row is a temptation we had and the better answer the invariant "
    "forced. (1) Eliminate work before optimizing work: the temptation was to make hydration and the coordinator bind "
    "faster; the invariant made us ask why the frontier goes through the coordinator at all, which led to separating "
    "required from artifact barriers. (2) Frontier dedup before communication: forwarding every edge is simpler; the "
    "invariant pushed us to forward vertex IDs, not paths or hydrated entities, with owner(target) filtering and "
    "deduplicating before the next transmission. (3) Network cost dominates local cost: waiting at the coordinator is "
    "simpler than a termination protocol; the invariant says accept the sent-equals-consumed ledger and extra "
    "coordinator messages (up to 41 versus 1 RPC for 4 hops at degree 20) to save legs. (4) Benchmark governance: when "
    "the measured gain came in far below the model's, the tempting moves were query-shaped storage or a stretched "
    "claim; the rule says a benchmark is evidence of an implementation deficiency, never grounds to abandon the "
    "architecture, so we re-baselined and the claim shrank. Note the repository rule that Docker Compose multi-node "
    "numbers are not valid for network-dependent decisions; that is why every number carries a one-box caveat.",
    section="Part 2",
)
slide(
    "What further invariants would help?",
    image=OUT / "img" / "invariants_next.png",
    notes="Candidates for discussion only; none is adopted, and adopting any is a design decision rather than a result of "
    "this work. Clustered database: placement is computed from the id, never looked up (already implied by consistent "
    "hashing; make it explicit); query state is bounded, with backpressure on the frontier and in-flight messages (a "
    "memory bound is explicitly deferred today); every fast path has a slow-path oracle checked under injected faults "
    "(the spike used the hop-by-hop path as its oracle); causal order, not wall-clock, for cluster correctness (a "
    "stated design intent). Both: every barrier cites its semantic reason, the main learning of this work; and cost is "
    "visible in the plan, so EXPLAIN shows network legs and barriers per query. Graph database: cost scales with the "
    "candidate set, not graph size (the Top-K invariant generalized to traversals); aggregates are maintained "
    "rather than traversed (already an invariant, extend to variable-length). Invite the audience to propose "
    "invariants from their own systems.",
    section="Part 2",
)

# ---------------------------------------------------------------- Part 3
divider("Part 3: The spike", "Direct propagation without an actor framework", "Section 3, about 14 minutes including demo 2.")
slide(
    "Spike: the benefit without an actor framework",
    image=OUT / "img" / "compare_impl.png",
    notes="Show, do not tell. Left: the presumed actor design, drawn from the proposal; it was not built, and every "
    "statement about Hollywood (remote transport, mailbox bounds, supervision, testability) is an assumption to verify, "
    "not a finding. The framework question is deferred by the owner. Right: what we built, a gRPC-level spike behind "
    "flags. Stage 1 is a peer dialer and lease propagation with no behaviour change. VEG_CHAIN_EXPANSION=1: owners "
    "forward the frontier to child owners (tree return). VEG_CHAIN_ONEWAY=1: forward without waiting, one report per "
    "message to the coordinator. Off by default; single-node stays on the hop-by-hop path. Bottom: both designs have "
    "owners forward vertex IDs directly while the coordinator keeps snapshot, cancellation, deadline and the final "
    "result (design decision Q3). Both need termination detection, which is the price of removing barriers. Today "
    "the coordinator gets termination for free by being the barrier; direct propagation replaces that with deficit "
    "counting over message ids: the coordinator holds a per-operation ledger and completes when every sent id is "
    "consumed. Each participant reports consumed id, child ids, level, leases and counts, then acks immediately. A "
    "failed forward is tombstoned by the sender with an error delivery; a lost delivery waits to the statement "
    "deadline and never completes falsely; CancelChain is broadcast only when abandoning a chain. That actors do not "
    "provide termination detection for free is reasoned, not measured. Safety: a ledger counting ids does not depend "
    "on arrival order, so delay and reordering are harmless. Next slide walks the ledger.",
    section="Part 3",
)
slide(
    "Termination ledger: how the coordinator knows it is done",
    image=OUT / "img" / "termination_ledger.png",
    notes="Walk the worked example top to bottom. The coordinator records every message id it learns was sent and every "
    "id a participant reports consumed; each report adds its child ids to sent and its own id to consumed. Completion "
    "is sent == consumed, which is quiescence of the dataflow, the one universal barrier. Because the ledger counts "
    "ids, arrival order and duplicates do not matter. Right side: each failure path was fault-injected (partition, "
    "silent loss, duplication, delay and reordering, crashes) and the invariant is that a statement either fails or "
    "returns exactly the hop-by-hop oracle's rows. A lost message can only delay to the deadline, never complete "
    "falsely. Cost: coordinator messages grow (acks are 45-67% of reports up to 12 nodes); coalescing is deferred. "
    "Schematic, not a trace; message ids are simplified to m0..m2.",
    section="Part 3",
)
slide(
    "Demo: without direct propagation",
    image=OUT / "img" / "delta_without.png",
    notes="DEMO 2, part A (about 2-3 min). Same query, flags off. Command from the analysis: "
    "VEG_BARRIER_BREAKDOWN=1 go test ./cmd/vitaledge -run TestBarrierBreakdown -v -count=1, with "
    "VEG_BARRIER_RTTS_US=0,500,2000,5000. About 1 minute per run; recorded fallbacks are in docs/presentations/fallbacks/ (demo2_*.txt, one run prints "
    "baseline, +chain and +oneway). The command was run; REHEARSE the delivery. Left: sequential round trips, the slope of wall "
    "time against emulated RTT between 0.5 and 5 ms, which counts sequential round trips and excludes local compute: "
    "3.3, 4.3 and 4.7 for 2, 3 and 4 hops (measured against the pre-spike tree). Right: hop-by-hop wall time at 20 ms RTT, 3 nodes, degree 20: 75, 110, 118 "
    "and 590 ms; the last is the 4-hop all-ends shape. Read the slope of wall against RTT, not a single number. "
    "3-hop is 6 barriers (the original campaign saw 9 and slopes 7.2/9.2/9.8; the baseline was re-measured on the commit before the spike). One box; relative comparison "
    "within a run only.",
    section="Live demo 2",
)
slide(
    "Demo: with direct propagation",
    image=OUT / "img" / "delta_with.png",
    notes="DEMO 2, part B (about 2-3 min). Same query, VEG_CHAIN_EXPANSION=1 and VEG_CHAIN_ONEWAY=1. Left: spike slope "
    "3.7, 3.9 and 3.3 RTTs (one-way) against the baseline 3.3, 4.3, 4.7 for 2, 3 and 4 hops, which is 0.90x, 1.08x and 1.44x "
    "measured at 5 ms. The model predicted 3.5, 4.0 and 4.5: the spike meets the model for 3 hops and beats it for 4; the "
    "gain is small because the baseline already dropped from 9 to 6 barriers, and 2-hop is slower. The original campaign "
    "(request/response chain) saw 1.16x-1.39x against a 7.2/9.2/9.8 baseline. The model ignored termination traffic, batching delay and the P x P cost. Learning: reason, then "
    "measure, then update the claim. Right: one-way return at 20 ms RTT, degree 20: 80, 98, 77 and 177 ms against "
    "hop-by-hop 75, 110, 118 and 590. One-way beats hop-by-hop on every 3+ hop shape, 3.3x on the 4-hop all-ends "
    "shape; at 2 hops it does not help because entry cost plus local work exceeds the single barrier saved. The tree-"
    "chain variant (83, 117, 96, 253 ms) is omitted from the chart. Costs: 41 coordinator messages versus 1 RPC for "
    "4 hops at degree 20; the P x P message-count risk was predicted in the analysis and then observed (acks are "
    "45-67 percent of reports up to 12 nodes and 96 partitions); coalescing is deferred until real-network data exists, "
    "because the ledger is about 3 percent of wall on one box. Owner-side dedup (a node expands a vertex once per hop "
    "per chain, bounded and TTL'd) cuts bytes and reads but not messages. Message cap is 65,536 ids per chain; beyond "
    "it fixed-length fails and reach falls back to hop-by-hop. One box, emulated RTT.",
    section="Live demo 2",
)
slide(
    "Path-bearing queries: which barriers are semantic?",
    image=OUT / "img" / "paths.png",
    notes="Use this slide to show the semantic-barrier argument held up in practice. Row 1: a named path needs per-path "
    "state, but paths do not have to move; participants return the distinct adjacency each hop read and the coordinator "
    "enumerates paths, as hop-by-hop does. Measured at 3 nodes, degree 20, single run: 3-hop named path 129/115/98 ms "
    "(hop-by-hop/tree/one-way) at 20 ms RTT, about 11-24 percent at 3 hops and 8-16 percent at 4 hops, because "
    "enumerating about 160k rows at the coordinator dominates. Output-bound work does not benefit. Row 2: reach. "
    "Reachability is monotone, more facts never retract earlier ones, so no coordination is needed (the CALM result); "
    "one visited set, vertex-level dedup. This holds when the minimum length is 1 or less; with a larger minimum the "
    "visited set must be keyed by depth. Row 3: shortestPath and allShortestPaths. A distance is final only when every "
    "shorter arrival has been seen; async propagation can deliver a longer route first, so either level barriers or "
    "relaxation with re-propagation, which is extra work. Eliminate work before optimizing work, so it stays "
    "hop-by-hop. This is a place where the coordinator barrier is the correct design (ALL SHORTEST stays at 8 barriers). "
    "The frontier drawings are schematic. Not covered: *0.., LIMIT early termination, non-equality predicates, "
    "incoming-edge properties. One box, emulated RTT.",
    section="Part 3",
)

# ---------------------------------------------------------------- Part 4
divider("Part 4: Correctness", "Faults, oracles, and models", "Section 4, about 10 minutes including demo 3.")
slide(
    "Fault injection: fail, or equal the oracle",
    image=OUT / "img" / "faults.png",
    notes="Harness: cmd/vitaledge/chain_crash_test.go, a real 3-node cluster in one process over real gRPC, with fault "
    "points chain.message, chain.forward and chain.deliver. Invariant for every scenario: a statement either fails or "
    "returns exactly the hop-by-hop oracle's rows, never different rows. Participant crash: fails in about 1 s with "
    "Unavailable, survivors cancel, nothing stays registered. Silent drop: ends at the 3 s deadline, which shows "
    "completion rather than an early error stopped it. Duplicated reports and delay plus reordering (0-150 ms): all "
    "succeed with oracle rows; the ledger counts ids and does not depend on order. Crash, stay down, promotion: the "
    "in-flight statement fails and about 7 s later chains return oracle rows from the new topology. Crash-window run: "
    "4,284 fixed statements, 4,281 failed, 3 returned oracle rows, none returned different rows, none hung. Faults are "
    "injected at RPC boundaries in one process, so they model message-level loss and partition, not TCP behaviour. "
    "Not covered: a slow-but-alive node combined with promotion, and real network behaviour. The topology drawing is "
    "schematic.",
    section="Part 4",
)
slide(
    "What testing found",
    image=OUT / "img" / "found.png",
    notes="Teach slide: four defects, two in the product and two in the tests. Lost cancel: per-chain state expired at the "
    "request deadline, so a cancel landing at the deadline was lost; cancelled state now outlives its first expiry. "
    "panic: pebble closed: chain forwards outlived Close; Close now stops, cancels and waits for forwards. Two test "
    "defects: an oracle judging a late node too early (it now waits for cancel or 5 s quiet) and a flapping-link flake "
    "where the failure budget leaked into the follow-up statement. Three of the four were found by stress (CPU "
    "starvation on two cores, the race detector, 240 crash runs) rather than design review. Be honest that the cause of "
    "the original cold failure is inferred, not shown. The grouping into product versus test follows the analysis "
    "text; check it against your own recollection before presenting.",
    section="Part 4",
)
slide(
    "DEMO 3: Property-based tests and model evaluation",
    image=OUT / "img" / "demo3.png",
    notes=
    "DEMO 3 (about 4 min). Tests live in cmd/vitaledge (chain tests, chain_crash_test.go) and "
    "internal/distribution/causal_protocol_property_test.go (rapid; causalProtocolModel). Run with "
    "go test ./internal/distribution -run TestCausalProtocolProperties -count=1 -v and "
    "go test ./cmd/vitaledge -run TestChainExpansionMatchesHopByHop -race. REHEARSE; commands not run. Ideal: a "
    "deliberately injected bug that rapid shrinks live. Do not claim the causal-protocol model covers the chain "
    "executor; the chain executor is checked against the hop-by-hop oracle. The loop diagram is schematic.",
    section="Live demo 3",
)

# ---------------------------------------------------------------- Part 5
divider("Part 5: Conclusions", "Recommendation, learnings, and what is not done", "Section 5, about 5 minutes.")
slide(
    "Recommendation: hybrid, staged",
    image=OUT / "img" / "recommend.png",
    notes="Not 'actors lost'. The spike delivered most of the available benefit with plain gRPC streams. 1: keep gRPC "
    "for client API, planning hand-off, control plane, mutations, replication and snapshot leases; no change. 2: make "
    "the per-query execution entity explicit (snapshot, leases, causal clock handle, frontier, outstanding work, "
    "cancellation, limits); this is the genuine architectural gain and needs no actor framework. 3: treat barrier "
    "removal as the actor-relevant question: start with monotone operators (existence, reachability, distinct "
    "targets, fixed multi-hop with owner filtering) and keep barriers for shortest-path levels and clause boundaries; "
    "an experiment, not an argument. 4: revisit actors for execution only if a real non-Compose deployment shows a "
    "win, or long-running workflows become a requirement. Actors are now a question about glue (supervision, "
    "mailboxes, location transparency), a framework sub-assessment deferred until after the spike decision.",
    section="Part 5",
)
slide(
    "Learnings",
    image=OUT / "img" / "learnings.png",
    notes="Land the transferable lessons for people building distributed systems. (1) 'Which barriers does semantics "
    "require?' beat 'which framework?'. (2) Baseline first: measurement shrank a 2.2x model to 1.08x (3-hop) to 1.44x (4-hop) measured, and the baseline itself had dropped from 9 to 6 barriers. "
    "(3) Dataflow needs a termination protocol; design it before the transport (the +1/-1 ledger is schematic). (4) An "
    "oracle plus fault injection catches what design review does not. (5) Constraints (locality, vertex IDs only, one "
    "box is not a network) prevent confident wrong answers. The bars on card 2 are for the 3-hop shape: model about "
    "2.2x, spike 1.08x. Invite Q&A afterwards.",
    section="Part 5",
)
slide(
    "Remaining Work (proposal not complete)",
    image=OUT / "img" / "remaining.png",
    notes="Required slide. Overall status: proposal not complete; conclusions provisional. Do not present any phase as "
    "finished. Not validated: all measurements are one box; scale beyond about 20k vertices / 400k routes, skew and "
    "multiple coordinators under load; no actor topology built or gated (single-node and 3-node). Not built: count-mode "
    "coalescing (acks are 45-67 percent of reports; deferred until real-network data), HTTP/2 window knob, cross-hop "
    "adjacency dedup, hop-by-hop barrier reductions (fuse hydrate:root, prefetch the independent second root "
    "lookup), and path shapes (*0.., LIMIT early termination, non-equality predicates, incoming-hop edge properties). Not "
    "analysed: per-operator barrier ruling (OPTIONAL MATCH, UNION, WITH, MERGE), result determinism and message "
    "volume, and the Hollywood assessment. For each item the analysis records what was not done, why deferred, and "
    "what closes it. This slide condenses the list; the analysis has the full wording.",
    section="Remaining Work",
)
sqa = slide(
    "Q&A",
    image=OUT / "img" / "qa.png",
    notes="Q&A, part of the 10 minute intro/Q&A budget. Likely questions: why not Hollywood now; why not remove the "
    "coordinator; what about real network numbers; how is termination safe under loss. The ASCII art may render "
    "differently depending on the font installed; check it in Impress.",
)
_text(sqa, 1.0, 2.95, 5.5, 0.5, [ASCII], size=16, color=TEAL, mono=True)

pptx = OUT / "ActorConsideration.pptx"
prs.save(pptx)
subprocess.run(["soffice", "--headless", "--convert-to", "odp", "--outdir", str(OUT), str(pptx)], check=True)
print("wrote", pptx, "and ActorConsideration.odp")
