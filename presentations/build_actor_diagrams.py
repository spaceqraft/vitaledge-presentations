"""Renders the hop-by-hop vs direct-propagation sequence diagrams used by the deck."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

IMG = Path(__file__).parent / "img"
IMG.mkdir(exist_ok=True)
NAVY, TEAL, RED, GREY = "#122B4A", "#0E8A8A", "#B03A2E", "#888888"

LANES = ["Coordinator", "Owner(origin)\nP1", "Owner(hop 1 target)\nP2", "Owner(hop 2 target)\nP3"]
X = [1.0, 4.0, 7.0, 10.0]


def draw(path, title, msgs, barriers_note, bars=()):
    """msgs: (from, to, label, kind) with kind in sync|oneway|reply; bars: (y0, y1, label)."""
    n = len(msgs)
    fig, ax = plt.subplots(figsize=(13.3, 5.9))
    ax.set_xlim(-1.6, 11.8)
    ax.set_ylim(-n - 2.0, 1.4)
    ax.axis("off")
    for x, name in zip(X, LANES):
        ax.text(x, 0.9, name, ha="center", va="center", fontsize=12, fontweight="bold",
                color="white", bbox=dict(boxstyle="round,pad=0.4", fc=NAVY, ec=NAVY))
        ax.plot([x, x], [0.4, -n - 0.6], color=GREY, lw=1, ls=":")
    for i, (a, b, label, kind) in enumerate(msgs):
        y = -i - 0.5
        color = {"sync": NAVY, "reply": GREY, "oneway": TEAL}[kind]
        style = "--" if kind in ("reply", "oneway") else "-"
        ax.annotate("", xy=(X[b], y), xytext=(X[a], y),
                    arrowprops=dict(arrowstyle="->", color=color, lw=2.2, ls=style))
        mid = (X[a] + X[b]) / 2
        ax.text(mid, y + 0.17, label, ha="center", va="bottom", fontsize=10.5, color=color)
    for y0, y1, label in bars:
        ax.add_patch(plt.Rectangle((-1.5, -y1 - 0.9 + 0.4), 0.18, y1 - y0 + 1 - 0.1, color=RED, alpha=0.85))
        ax.text(-1.25, -(y0 + y1) / 2 - 0.5, label, rotation=90, va="center", ha="left", fontsize=9.5, color=RED)
    ax.text(5.4, -n - 1.4, barriers_note, ha="center", fontsize=13, fontweight="bold", color=RED)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


# Hop-by-hop: 2-hop with target filter, every phase returns to the coordinator.
hop = [
    (0, 1, "1 scan: origin lookup", "sync"), (1, 0, "origin id", "reply"),
    (0, 1, "2 hydrate:root", "sync"), (1, 0, "origin props", "reply"),
    (0, 1, "3 adjacency(frontier)", "sync"), (1, 0, "targets (deduped per partition)", "reply"),
    (0, 2, "4 hydrate:vertex", "sync"), (2, 0, "labels/props", "reply"),
    (0, 0, "coordinator bind + filter (local)", "sync"),
    (0, 2, "5 adjacency(frontier)", "sync"), (2, 0, "targets", "reply"),
    (0, 3, "6 hydrate:vertex", "sync"), (3, 0, "labels/props", "reply"),
    (0, 0, "coordinator bind + filter (local)", "sync"),
]
# self-messages render as zero-length; replace with a label-only row
hop = [(a, b, l, k) if a != b else (0, 1, l, "local") for a, b, l, k in hop]


def draw_hop():
    msgs = [(a, b, l, k) for a, b, l, k in hop if k != "local"]
    draw(IMG / "hop_by_hop.png",
         "Hop-by-hop: the coordinator is a barrier after every phase",
         msgs, "Measured today: 4 / 6 / 6 sequential barriers for 1-hop+filter, filtered 2-hop and 3-hop\nFrontier and hydrated entities pass through the coordinator")


def draw_direct():
    msgs = [
        (0, 1, "entry: snapshot, leases, chain key", "sync"), (1, 0, "ack", "reply"),
        (1, 2, "forward frontier (vertex IDs)", "oneway"),
        (1, 0, "report: consumed id, child ids, level", "oneway"),
        (2, 3, "forward frontier (owner(target) filters)", "oneway"),
        (2, 0, "report: consumed id, child ids", "oneway"),
        (3, 0, "report: consumed id, rows", "oneway"),
    ]
    draw(IMG / "direct_propagation.png",
         "Direct propagation (one-way return): owners forward; coordinator keeps a ledger",
         msgs, "Coordinator completes when every sent message id is consumed (termination ledger)\nCancel and deadline stay at the coordinator")


def draw_ledger():
    fig, ax = plt.subplots(figsize=(13.3, 5.9))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 5.9)
    ax.axis("off")
    ax.text(0.2, 5.6, "Coordinator ledger: worked example (same 2-hop query)", fontsize=13, fontweight="bold", color=NAVY)
    steps = [
        ("entry sent", "{m0}", "{ }", "not done"),
        ("P1 reports: consumed m0, child m1", "{m0, m1}", "{m0}", "not done"),
        ("P2 reports: consumed m1, child m2", "{m0, m1, m2}", "{m0, m1}", "not done"),
        ("P3 reports: consumed m2, no child", "{m0, m1, m2}", "{m0, m1, m2}", "COMPLETE"),
    ]
    ax.text(0.3, 5.05, "event", fontsize=10.5, fontweight="bold", color=GREY)
    ax.text(4.5, 5.05, "sent ids", fontsize=10.5, fontweight="bold", color=GREY)
    ax.text(6.8, 5.05, "consumed ids", fontsize=10.5, fontweight="bold", color=GREY)
    for i, (ev, sent, cons, state) in enumerate(steps):
        y = 4.2 - i * 1.05
        done = state == "COMPLETE"
        ax.add_patch(plt.Rectangle((0.2, y - 0.4), 9.6, 0.8, fc="#E6F4F1" if done else "#EEF1F6", ec=TEAL if done else NAVY, lw=1.5))
        ax.text(0.3, y, ev, va="center", fontsize=10.5, color=NAVY)
        ax.text(4.5, y, sent, va="center", fontsize=11, color=NAVY, family="monospace")
        ax.text(6.8, y, cons, va="center", fontsize=11, color=NAVY, family="monospace")
        ax.text(9.7, y, state, va="center", ha="right", fontsize=10.5, fontweight="bold", color=TEAL if done else RED)
    ax.text(0.2, 0.05, "Complete when sent == consumed. The count of ids, not arrival order, decides.", fontsize=11.5, fontweight="bold", color=NAVY)
    ax.text(10.1, 5.05, "Failure paths (injected, tested)", fontsize=11.5, fontweight="bold", color=RED)
    cases = [
        ("Lost forward / report", "ids never match; ends at the statement\ndeadline. Never completes falsely."),
        ("Failed forward (partition)", "sender tombstones the id with an error\ndelivery; statement fails, never wrong rows."),
        ("Duplicated / reordered reports", "ids are counted, not sequenced; rows\nstill equal the hop-by-hop oracle."),
        ("Crash (participant, coordinator)", "CancelChain broadcast / failed delivery\ncancels the chain on every survivor."),
    ]
    for i, (h, b) in enumerate(cases):
        y = 4.3 - i * 1.15
        ax.add_patch(plt.Rectangle((10.1, y - 0.5), 3.1, 1.0, fc="#FBEDEB", ec=RED, lw=1.2))
        ax.text(10.15, y + 0.28, h, fontsize=8.5, fontweight="bold", color=RED, va="center")
        ax.text(10.15, y - 0.12, b, fontsize=7.5, color=NAVY, va="center")
    fig.savefig(IMG / "termination_ledger.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def _box(ax, x, y, w, h, fc, ec, lw=1.6, r=0.12):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.02,rounding_size={r}", fc=fc, ec=ec, lw=lw))


def _result_table(ax, x, y):
    _box(ax, x, y, 3.0, 1.15, "white", NAVY, 1.2, 0.05)
    ax.text(x + 0.15, y + 0.93, "u.name", fontsize=9.5, fontweight="bold", color=GREY, family="monospace")
    for i, n in enumerate(["alice", "bob", "carol"]):
        ax.text(x + 0.15, y + 0.66 - i * 0.24, n, fontsize=9.5, color=NAVY, family="monospace")


def draw_same_query():
    fig, ax = plt.subplots(figsize=(13.3, 5.9))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 5.9)
    ax.axis("off")
    # Python client with Cypher
    _box(ax, 2.7, 4.35, 7.9, 1.45, "#F3F6FA", NAVY)
    ax.text(2.9, 5.55, "Python client", fontsize=11, fontweight="bold", color=NAVY)
    ax.text(2.9, 4.55, 'rows = client.execute(\n    "MATCH (u:User)-[:MEMBER_OF]->(g:Group {name: \'admins\'})\n     RETURN u.name ORDER BY u.name")',
            fontsize=9.5, color=TEAL, family="monospace", va="bottom")
    for x in (3.3, 10.0):
        ax.annotate("", xy=(x, 3.75), xytext=(x if x < 6 else x, 4.3), arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=2.2))
    ax.text(0.2, 4.0, "same Cypher", fontsize=10, color=GREY, style="italic")
    ax.text(12.0, 4.0, "same Cypher", fontsize=10, color=GREY, style="italic")

    # Left: single-node database
    _box(ax, 1.2, 2.2, 4.2, 1.55, "#EEF1F6", NAVY)
    _box(ax, 2.2, 2.45, 2.2, 1.05, NAVY, NAVY)
    ax.text(3.3, 2.98, "graph\nstore", color="white", ha="center", va="center", fontsize=11, fontweight="bold")
    ax.text(3.3, 1.95, "Single-node graph database", ha="center", fontsize=12, fontweight="bold", color=NAVY)
    ax.text(3.3, 1.65, "one machine, one copy", ha="center", fontsize=10, color=GREY)
    _result_table(ax, 1.8, 0.3)
    ax.text(5.0, 0.9, "same\nrows", fontsize=11, ha="center", color=TEAL, fontweight="bold")

    # Right: clustered database with a network partition
    _box(ax, 7.6, 2.2, 5.4, 1.55, "#E6F4F1", TEAL)
    centers = [8.7, 10.3, 11.9]
    for i, cx in enumerate(centers):
        _box(ax, cx - 0.55, 2.45, 1.1, 1.05, TEAL, TEAL)
        ax.text(cx, 2.98, f"node {i + 1}\nP{i + 1}", color="white", ha="center", va="center", fontsize=10, fontweight="bold")
    ax.plot([9.25, 9.75], [2.98, 2.98], color=NAVY, lw=2)
    ax.plot([10.85, 11.35], [2.98, 2.98], color=RED, lw=2, ls=(0, (2, 2)))
    ax.text(11.1, 3.85, "network partition", fontsize=9, color=RED, ha="center")
    ax.text(10.3, 1.95, "Clustered graph database", ha="center", fontsize=12, fontweight="bold", color=NAVY)
    ax.text(10.3, 1.65, "scales out  |  survives partitions  |  stays consistent", ha="center", fontsize=10, fontweight="bold", color=TEAL)
    _result_table(ax, 8.9, 0.3)
    ax.text(12.4, 0.9, "same\nrows", fontsize=11, ha="center", color=TEAL, fontweight="bold")
    fig.savefig(IMG / "same_query.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_ring():
    import math
    from matplotlib.patches import Wedge
    fig, ax = plt.subplots(figsize=(13.3, 5.9))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(-1.0, 5.9)
    ax.set_aspect("equal")
    ax.axis("off")
    cx, cy, R, r = 3.3, 2.95, 2.6, 1.7
    pal = ["#0E8A8A", "#122B4A", "#4C7FB0", "#0E8A8A", "#122B4A", "#4C7FB0"]
    for i in range(6):
        a0, a1 = 90 - (i + 1) * 60, 90 - i * 60
        ax.add_patch(Wedge((cx, cy), R, a0, a1, width=R - r, fc=pal[i], ec="white", lw=3))
        m = math.radians((a0 + a1) / 2)
        ax.text(cx + (R + r) / 2 * math.cos(m), cy + (R + r) / 2 * math.sin(m), f"P{i + 1}", color="white",
                ha="center", va="center", fontsize=13, fontweight="bold")
    ax.text(cx, cy + 0.15, "hash(vertex id)", ha="center", fontsize=12, fontweight="bold", color=NAVY)
    ax.text(cx, cy - 0.25, "picks the partition", ha="center", fontsize=11, color=GREY)
    # vertices placed on the ring
    for label, ang, col in [("u1", 120, NAVY), ("g1", 20, NAVY), ("u2", -100, NAVY)]:
        m = math.radians(ang)
        x, y = cx + (R + 0.45) * math.cos(m), cy + (R + 0.45) * math.sin(m)
        ax.add_patch(plt.Circle((x, y), 0.26, fc="white", ec=col, lw=2.2))
        ax.text(x, y, label, ha="center", va="center", fontsize=10.5, fontweight="bold", color=col)
    ax.text(cx, -0.8, "(u1)-[:MEMBER_OF]->(g1): the edge lives with u1 (outbound) and g1 (inbound)",
            ha="center", fontsize=10, color=NAVY)
    # placement table: leader + replicas per partition
    ax.text(8.0, 5.45, "Each partition is replicated x3", fontsize=13, fontweight="bold", color=NAVY)
    ax.text(8.0, 5.1, "leader  +  two replicas on other nodes", fontsize=10.5, color=GREY)
    nodes = ["node 1", "node 2", "node 3"]
    for j, n in enumerate(nodes):
        ax.text(8.9 + j * 1.45, 4.6, n, ha="center", fontsize=11, fontweight="bold", color=NAVY)
    for i in range(6):
        y = 4.1 - i * 0.62
        ax.text(8.0, y, f"P{i + 1}", va="center", fontsize=11.5, fontweight="bold", color=pal[i])
        leader = i % 3
        for j in range(3):
            lead = j == leader
            ax.add_patch(plt.Rectangle((8.9 + j * 1.45 - 0.55, y - 0.2), 1.1, 0.4,
                                       fc=TEAL if lead else "#E6F4F1", ec=TEAL, lw=1.2))
            ax.text(8.9 + j * 1.45, y, "leader" if lead else "replica", ha="center", va="center", fontsize=9.5,
                    color="white" if lead else NAVY, fontweight="bold" if lead else "normal")
    ax.text(8.0, 0.35, "Leader lost? A replica is promoted; the partition keeps serving.", fontsize=10.5,
            color=TEAL, fontweight="bold")
    fig.savefig(IMG / "ring_replication.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_columnar():
    fig, ax = plt.subplots(figsize=(13.3, 5.9))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 5.9)
    ax.axis("off")
    _box(ax, 0.2, 4.7, 12.9, 1.0, "#F3F6FA", NAVY)
    ax.text(0.4, 5.45, "Cypher", fontsize=10.5, fontweight="bold", color=NAVY)
    ax.text(0.4, 4.9, "MATCH (m:Movie) WHERE m.year = 1999 RETURN m.title", fontsize=14, color=TEAL, family="monospace")
    # step 1 index
    ax.text(0.3, 4.3, "1  Secondary index lookup", fontsize=12, fontweight="bold", color=NAVY)
    _box(ax, 0.3, 2.9, 3.6, 1.25, "#E6F4F1", TEAL)
    ax.text(0.5, 3.85, "index (Movie.year)", fontsize=10, color=GREY)
    ax.text(0.5, 3.5, "1999  ->  m17, m42, m77", fontsize=12, color=NAVY, family="monospace", fontweight="bold")
    ax.text(0.5, 3.1, "IDs only, no properties", fontsize=10, color=TEAL)
    ax.text(0.3, 2.62, "entries placed by hash of (index, value)", fontsize=9.5, color=GREY)
    ax.annotate("", xy=(4.5, 3.5), xytext=(3.95, 3.5), arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=2.2))
    # step 2 columns
    ax.text(4.6, 4.3, "2  Read only the property the query returns", fontsize=12, fontweight="bold", color=NAVY)
    props = [("title", True), ("year", False), ("plot", False), ("poster", False), ("ratings", False), ("... 20 more", False)]
    for k, (name, used) in enumerate(props):
        x = 4.6 + k * 1.42
        _box(ax, x, 3.05, 1.3, 1.0, TEAL if used else "#EEF1F6", TEAL if used else "#BBBBBB", 1.5 if used else 1.0, 0.06)
        ax.text(x + 0.65, 3.62, name, ha="center", va="center", fontsize=9.5, color="white" if used else GREY,
                fontweight="bold" if used else "normal")
        ax.text(x + 0.65, 3.27, "read" if used else "not read", ha="center", fontsize=9, color="white" if used else GREY)
    ax.text(4.6, 2.75, "m42 stored as separate property entries on its owner partition (columnar), not one wide row",
            fontsize=9.5, color=GREY)
    # contrast row
    ax.plot([0.3, 13.0], [2.3, 2.3], color="#DDDDDD", lw=1)
    _box(ax, 0.3, 0.45, 6.0, 1.6, "#FBEDEB", RED)
    ax.text(0.5, 1.7, "Whole-entity hydration (fallback only)", fontsize=11.5, fontweight="bold", color=RED)
    ax.text(0.5, 1.3, "fetch every property of every match,", fontsize=10.5, color=NAVY)
    ax.text(0.5, 0.95, "then use one. Bytes move that the query never needed.", fontsize=10.5, color=NAVY)
    _box(ax, 6.9, 0.45, 6.1, 1.6, "#E6F4F1", TEAL)
    ax.text(7.1, 1.7, "IDs first, properties later", fontsize=11.5, fontweight="bold", color=TEAL)
    ax.text(7.1, 1.3, "index narrows to IDs; projection names the", fontsize=10.5, color=NAVY)
    ax.text(7.1, 0.95, "columns; only those cross the network.", fontsize=10.5, color=NAVY)
    fig.savefig(IMG / "columnar_reads.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_lifecycle():
    H = 7.6
    fig, ax = plt.subplots(figsize=(13.3, H))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, H)
    ax.axis("off")
    # 1. a branching pattern: two users meet at a shared group, then fan out to resources
    _box(ax, 0.2, 6.45, 12.9, 1.05, "#F3F6FA", NAVY)
    ax.text(0.4, 7.0, "MATCH (a:User {name:'alice'})-[:MEMBER_OF]->(g:Group)<-[:MEMBER_OF]-(b:User {name:'bob'}),\n"
            "      (g)-[:CAN_ACCESS]->(r:Resource)\nRETURN r.name",
            fontsize=10.5, color=TEAL, family="monospace", va="center", linespacing=1.4)
    ax.text(13.0, 6.55, "client request", fontsize=9, color=GREY, ha="right")
    # 2. stages
    stages = [("received", NAVY), ("parse\n+ AST", TEAL), ("logical\nplan", TEAL), ("physical\nplan", TEAL),
              ("execute", RED), ("results", RED), ("response", NAVY)]
    w, gap, x0, y = 1.62, 0.2, 0.2, 5.3
    for i, (name, col) in enumerate(stages):
        x = x0 + i * (w + gap)
        _box(ax, x, y, w, 0.75, col, col, 1.2, 0.08)
        ax.text(x + w / 2, y + 0.375, name, color="white", ha="center", va="center", fontsize=10.5, fontweight="bold")
        if i < len(stages) - 1:
            ax.annotate("", xy=(x + w + gap, y + 0.375), xytext=(x + w, y + 0.375),
                        arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=1.6))
    px0, px1 = x0 + 1 * (w + gap), x0 + 4 * (w + gap) - gap
    ax.plot([px0, px1], [5.17, 5.17], color=TEAL, lw=3)
    ax.text((px0 + px1) / 2, 5.08, "Planning: short, synchronous, single node", ha="center", va="top", fontsize=10, color=TEAL, fontweight="bold")
    ex0, ex1 = x0 + 4 * (w + gap), x0 + 6 * (w + gap) - gap
    ax.plot([ex0, ex1], [5.17, 5.17], color=RED, lw=3)
    ax.text((ex0 + ex1) / 2, 5.08, "Execution: distributed,\nparallel, cancellable", ha="center", va="top", fontsize=10, color=RED, fontweight="bold")
    # 3. logical vs physical plan trees (root at top; rows flow up toward the root)
    ys = [3.75, 3.0, 2.25, 1.5, 0.75]

    def tree(ox, title, nodes, fc, ec, fs, hot=None):
        ax.text(ox + 3.05, 4.4, title, ha="center", fontsize=12.5, fontweight="bold", color=TEAL)
        pos = {}
        for key, (lvl, cx, wd, text) in nodes.items():
            pos[key] = (ox + cx, ys[lvl], wd)
            hl = key == hot
            _box(ax, ox + cx - wd / 2, ys[lvl] - 0.23, wd, 0.46, "#FBE9E7" if hl else fc, RED if hl else ec, 1.6 if hl else 1.2, 0.05)
            ax.text(ox + cx, ys[lvl], text, ha="center", va="center", fontsize=fs, color=NAVY, family="monospace")
        for child, parent in [("seekA", "expA"), ("seekB", "expB"), ("expA", "join"), ("expB", "join"), ("join", "hop"), ("hop", "root")]:
            cx, cy, _ = pos[child]
            px, py, _ = pos[parent]
            ax.annotate("", xy=(px, py - 0.23), xytext=(cx, cy + 0.23),
                        arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.2, shrinkA=0, shrinkB=0))

    tree(0.2, "Logical plan: what", {
        "root": (0, 3.05, 4.4, "Project  r.name"),
        "hop": (1, 3.05, 4.4, "Expand (g)-[:CAN_ACCESS]->(r)"),
        "join": (2, 3.05, 4.4, "Join  on g"),
        "expA": (3, 1.35, 2.7, "Expand (a)-[:MEMBER_OF]->(g)"),
        "expB": (3, 4.75, 2.7, "Expand (b)-[:MEMBER_OF]->(g)"),
        "seekA": (4, 1.35, 2.7, "Seek a {name='alice'}"),
        "seekB": (4, 4.75, 2.7, "Seek b {name='bob'}"),
    }, "#E6F4F1", TEAL, 8.5, hot="join")
    tree(6.9, "Physical plan: where and how", {
        "root": (0, 3.05, 5.6, "Gather + project  @coordinator"),
        "hop": (1, 3.05, 5.6, "Expand @owner(g), hydrate @owner(r)"),
        "join": (2, 3.05, 5.6, "Join on g  (2 inputs: sync where?)"),
        "expA": (3, 1.35, 2.7, "Expand @owner(a)"),
        "expB": (3, 4.75, 2.7, "Expand @owner(b)"),
        "seekA": (4, 1.35, 2.7, "Seek @owner(h(idx,alice))"),
        "seekB": (4, 4.75, 2.7, "Seek @owner(h(idx,bob))"),
    }, "#FDF3E7", RED, 8.5, hot="join")
    ax.annotate("", xy=(6.8, 2.25), xytext=(6.3, 2.25), arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=2.2))
    ax.text(6.55, 0.15, "A node with two children is a synchronization point. Who waits for both inputs: the coordinator, or an owner?",
            ha="center", fontsize=11.5, fontweight="bold", color=RED)
    ax.text(6.55, 2.7, "rows\nflow up", fontsize=9, color=GREY, style="italic", ha="center")
    fig.savefig(IMG / "lifecycle.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_fixed():
    GREEN = "#2E7D32"
    fig, ax = plt.subplots(figsize=(13.3, 6.1))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 6.1)
    ax.axis("off")

    def bullets(x, y, lines, color=NAVY, fs=10.5, step=0.5):
        for i, t in enumerate(lines):
            ax.text(x, y - i * step, t, fontsize=fs, color=color, va="top", linespacing=1.25)

    # column 1: the temptation
    ax.text(2.2, 5.85, "Why we are tempted to change it", ha="center", fontsize=12.5, fontweight="bold", color=NAVY)
    ax.text(0.25, 5.45, "Today: vertex-local adjacency", fontsize=10.5, fontweight="bold", color=TEAL)
    _box(ax, 0.25, 3.5, 1.75, 1.6, "#E6F4F1", TEAL, 1.5, 0.05)
    ax.text(1.12, 4.95, "P1", ha="center", fontsize=9, color=GREY)
    ax.text(1.12, 4.55, "S\nS -> T edge\n(adjacency)", ha="center", va="center", fontsize=9.5, color=NAVY)
    _box(ax, 2.5, 3.5, 1.75, 1.6, "#E6F4F1", TEAL, 1.5, 0.05)
    ax.text(3.37, 4.95, "P2", ha="center", fontsize=9, color=GREY)
    ax.text(3.37, 4.55, "T\nlabels,\nproperties", ha="center", va="center", fontsize=9.5, color=NAVY)
    ax.annotate("", xy=(2.5, 4.1), xytext=(2.0, 4.1), arrowprops=dict(arrowstyle="-|>", color=RED, lw=2, ls="--"))
    ax.text(2.25, 3.35, "extra leg to read T", ha="center", fontsize=9.5, color=RED, fontweight="bold")
    ax.text(0.25, 2.75, "Tempting: put T next to S", fontsize=10.5, fontweight="bold", color=RED)
    _box(ax, 0.25, 0.75, 4.0, 1.7, "#FDF3E7", RED, 1.5, 0.05)
    ax.text(2.25, 2.25, "P1", ha="center", fontsize=9, color=GREY)
    ax.text(2.25, 1.55, "S, S -> T edge, T (+ copy of T's properties)\nplace by community / neighbourhood,\nor denormalize onto the edge",
            ha="center", va="center", fontsize=9.5, color=NAVY)
    ax.text(2.25, 0.4, "hop answered on one partition", ha="center", fontsize=10, color=RED, fontweight="bold")

    # column 2: good vs bad
    ax.text(6.75, 5.85, "What we would gain, and pay", ha="center", fontsize=12.5, fontweight="bold", color=NAVY)
    _box(ax, 4.7, 3.55, 4.1, 1.95, "#EAF5EA", GREEN, 1.5, 0.05)
    ax.text(4.85, 5.35, "Good", fontsize=11.5, fontweight="bold", color=GREEN, va="top")
    bullets(4.85, 4.95, ["+ hydrate barrier disappears", "+ fewer legs per hop", "+ less frontier state moved"], fs=10.5, step=0.4)
    _box(ax, 4.7, 0.3, 4.1, 3.05, "#FBE9E7", RED, 1.5, 0.05)
    ax.text(4.85, 3.2, "Bad", fontsize=11.5, fontweight="bold", color=RED, va="top")
    bullets(4.85, 2.8, ["- owner no longer computable from the id:\n   a directory, i.e. a lookup over the network",
                        "- one property update fans out to every copy:\n   write amplification, consistency",
                        "- communities and supernodes: skew, and\n   rebalancing moves data",
                        "- query-shaped storage (ruled out)"], fs=9.5, step=0.65)

    # column 3: verdict
    ax.text(11.0, 5.85, "Why we hold the invariant", ha="center", fontsize=12.5, fontweight="bold", color=NAVY)
    _box(ax, 9.2, 2.95, 3.9, 2.55, "#E6F4F1", TEAL, 1.5, 0.05)
    bullets(9.35, 5.35, ["owner = hash(vertex id): any node\ncomputes it, zero lookups",
                         "outbound adjacency already on\nowner(source): one adjacency\nbarrier per hop",
                         "what is left (target filter) is attacked\nin execution, not storage"], fs=10, step=0.8)
    ax.text(9.2, 2.7, "Network cost dominates local cost", fontsize=11, fontweight="bold", color=NAVY)
    ax.text(9.2, 2.4, "per barrier, spike, one box:", fontsize=9, color=GREY)
    ax.add_patch(plt.Rectangle((9.2, 1.75), 0.3, 0.4, color=TEAL))
    ax.text(9.65, 1.95, "local work 0.3-0.5 ms", va="center", fontsize=9.5, color=NAVY)
    ax.add_patch(plt.Rectangle((9.2, 1.1), 3.6, 0.4, color=RED))
    ax.text(9.3, 1.3, "one RTT (5 ms emulated)", va="center", fontsize=9.5, color="white", fontweight="bold")
    ax.text(9.2, 0.7, "spend CPU to save a leg, never the reverse", fontsize=9.5, color=RED, fontweight="bold")
    ax.text(9.2, 0.35, "one-box emulated RTT; real networks unmeasured", fontsize=8.5, color=GREY, style="italic")
    fig.savefig(IMG / "fixed_inputs.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_limits():
    fig, ax = plt.subplots(figsize=(13.3, 6.1))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 6.1)
    ax.axis("off")
    ax.text(6.65, 5.85, "Yes, conceptually. But three limits.", ha="center", fontsize=15, fontweight="bold", color=NAVY)
    xs = [0.25, 4.75, 9.25]
    heads = ["1. Gain depends on shape", "2. Graph, not actors", "3. Semantic barriers stay"]
    for x, h in zip(xs, heads):
        _box(ax, x, 0.4, 3.8, 4.9, "#F3F6FA", NAVY, 1.2, 0.05)
        ax.text(x + 1.9, 5.0, h, ha="center", fontsize=11, fontweight="bold", color=TEAL)
    # panel 1: measured gain bars
    x = xs[0]
    for i, (lab, v) in enumerate([("2-hop", 0.90), ("3-hop", 1.08), ("4-hop", 1.44)]):
        bx = x + 0.55 + i * 1.1
        ax.add_patch(plt.Rectangle((bx, 1.7), 0.8, v * 1.7, color=TEAL if v >= 1 else RED))
        ax.text(bx + 0.4, max(1.78 + v * 1.7, 3.5), f"{v:.2f}x", ha="center", fontsize=10.5, fontweight="bold", color=NAVY)
        ax.text(bx + 0.4, 1.45, lab, ha="center", fontsize=10, color=NAVY)
    ax.plot([x + 0.4, x + 3.5], [1.7, 1.7], color=GREY, lw=1)
    ax.plot([x + 0.4, x + 3.5], [3.4, 3.4], color=GREY, lw=1, ls="--")
    ax.text(x + 3.5, 3.45, "1.0x", ha="right", fontsize=8, color=GREY)
    ax.text(x + 1.9, 4.6, "measured speedup vs hop-by-hop", ha="center", fontsize=9.5, color=NAVY)
    ax.text(x + 1.9, 0.95, "2-hop slower, 3-hop barely faster;\n1-hop: no barrier to remove", ha="center", fontsize=9.5, color=NAVY)
    ax.text(x + 1.9, 0.5, "one box, 5 ms emulated RTT", ha="center", fontsize=8.5, color=GREY, style="italic")
    # panel 2: nesting
    x = xs[1]
    _box(ax, x + 0.2, 2.2, 3.4, 2.5, "#E6F4F1", TEAL, 1.8, 0.08)
    ax.text(x + 1.9, 4.5, "runtime graph of\ncommunicating entities", ha="center", va="top", fontsize=10.5, fontweight="bold", color=TEAL)
    _box(ax, x + 0.4, 2.4, 1.4, 1.2, "#FDF3E7", RED, 1.4, 0.05)
    ax.text(x + 1.1, 3.0, "actors", ha="center", va="center", fontsize=10.5, color=NAVY)
    _box(ax, x + 2.0, 2.4, 1.4, 1.2, "#FDF3E7", RED, 1.4, 0.05)
    ax.text(x + 2.7, 3.0, "gRPC\nbidi streams", ha="center", va="center", fontsize=10.5, color=NAVY)
    ax.text(x + 1.9, 1.85, "what pays: a per-query dataflow\ngraph, direct owner-to-owner\nstreams, batching, backpressure,\ncompletion + cancel at the\ncoordinator", ha="center", va="top", fontsize=9.5, color=NAVY)
    # panel 3: level barriers
    x = xs[2]
    for lv in range(3):
        cx = x + 0.7 + lv * 1.2
        for k, dy in enumerate([0.0, 0.55, 1.1, 1.65]):
            ax.add_patch(plt.Circle((cx, 2.2 + dy), 0.13, color=NAVY if lv != 1 or k != 2 else TEAL))
        ax.text(cx, 1.85, f"level {lv + 1}", ha="center", fontsize=9.5, color=NAVY)
        if lv < 2:
            ax.add_patch(plt.Rectangle((cx + 0.5, 2.0), 0.08, 2.1, color=RED))
    ax.text(x + 1.9, 4.45, "ALL SHORTEST: each level must finish", ha="center", fontsize=9.5, color=NAVY)
    ax.text(x + 1.9, 1.35, "required barriers stay (red);\nonly artifact barriers go", ha="center", fontsize=9.5, color=RED, fontweight="bold")
    ax.text(x + 1.9, 0.75, "removing barriers cannot change\nwhat the query means", ha="center", fontsize=9.5, color=NAVY)
    fig.savefig(IMG / "limits.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_planes():
    fig, ax = plt.subplots(figsize=(13.3, 6.1))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 6.1)
    ax.axis("off")
    # control plane
    _box(ax, 1.9, 3.55, 11.2, 2.0, "#EEF2F7", NAVY, 1.8, 0.06)
    ax.text(2.1, 5.3, "Control plane: coordinator, request/response RPC", fontsize=12.5, fontweight="bold", color=NAVY, va="top")
    for i, t in enumerate(["plan", "snapshot\n+ leases", "deadline", "cancel", "ledger:\nsent=consumed", "final result"]):
        _box(ax, 2.1 + i * 1.82, 3.7, 1.65, 0.9, NAVY, NAVY, 1.2, 0.06)
        ax.text(2.1 + i * 1.82 + 0.825, 4.15, t, color="white", ha="center", va="center", fontsize=9.5, fontweight="bold")
    # data plane
    _box(ax, 1.9, 0.5, 11.2, 2.7, "#E6F4F1", TEAL, 1.8, 0.06)
    ax.text(4.6, 3.0, "Data plane: owners exchange frontier IDs (dataflow)", fontsize=12.5, fontweight="bold", color=TEAL, va="top")
    px = [3.2, 6.1, 9.0, 11.9]
    for i, x in enumerate(px):
        _box(ax, x - 0.9, 0.75, 1.8, 0.8, TEAL, TEAL, 1.2, 0.06)
        ax.text(x, 1.15, f"owner P{i + 1}", color="white", ha="center", va="center", fontsize=10, fontweight="bold")
        if i < 3:
            ax.annotate("", xy=(px[i + 1] - 0.95, 1.15), xytext=(x + 0.95, 1.15), arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=2, ls="--"))
    ax.text(7.5, 2.0, "frontier IDs, batched, with backpressure; no hydrated entities, no paths", ha="center", fontsize=10.5, color=NAVY)
    # control arrows
    for x in (3.2, 11.9):
        ax.annotate("", xy=(x, 1.55), xytext=(x, 3.55), arrowprops=dict(arrowstyle="<|-|>", color=RED, lw=1.6))
    ax.text(3.35, 2.55, "start", fontsize=9.5, color=RED)
    ax.text(10.4, 2.55, "reports: consumed ids", fontsize=9.5, color=RED)
    # left tags
    ax.text(0.15, 4.55, "Planning:\na call\nhierarchy", fontsize=10.5, fontweight="bold", color=NAVY, va="center")
    ax.text(0.15, 1.85, "Execution:\na runtime\ngraph", fontsize=10.5, fontweight="bold", color=TEAL, va="center")
    ax.text(7.5, 0.12, "Do not force one model on both. Gain comes from the dataflow, not from the word 'actor'.",
            ha="center", fontsize=11, fontweight="bold", color=RED)
    fig.savefig(IMG / "planes.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_revision():
    fig, ax = plt.subplots(figsize=(13.3, 6.1))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 6.1)
    ax.axis("off")

    def chain(y, nodes, arrows, color):
        xs = [0.5 + i * 1.15 for i in range(len(nodes))]
        for x, n in zip(xs, nodes):
            _box(ax, x - 0.35, y - 0.25, 0.7, 0.5, color, color, 1.2, 0.05)
            ax.text(x, y, n, color="white", ha="center", va="center", fontsize=10, fontweight="bold")
        for i in range(len(nodes) - 1):
            ax.annotate("", xy=(xs[i + 1] - 0.37, y), xytext=(xs[i] + 0.37, y), arrowprops=dict(arrowstyle="-|>", color=color, lw=1.8))

    # left: naive model
    ax.text(0.25, 5.8, "Naive mental model: \"actors save a hop\"", fontsize=12.5, fontweight="bold", color=NAVY)
    ax.text(0.25, 5.2, "coordinator-centric", fontsize=10, color=GREY)
    chain(4.7, ["C", "P1", "C", "P2", "C"], True, NAVY)
    ax.text(0.25, 3.95, "4 legs", fontsize=10.5, fontweight="bold", color=NAVY)
    ax.text(0.25, 3.35, "actors (naive)", fontsize=10, color=GREY)
    chain(2.85, ["C", "P1", "P2", "C"], True, RED)
    ax.text(0.25, 2.1, "3 legs: one fewer", fontsize=10.5, fontweight="bold", color=RED)
    _box(ax, 0.25, 0.4, 5.3, 1.2, "#FBE9E7", RED, 1.5, 0.05)
    ax.text(0.4, 1.4, "Tested against the work: this understates it,", fontsize=10.5, fontweight="bold", color=RED, va="top")
    ax.text(0.4, 1.05, "and counts the wrong thing. The cost is not the leg;\nit is the wait after it.", fontsize=10, color=NAVY, va="top")
    ax.plot([5.85, 5.85], [0.4, 5.8], color=GREY, lw=1, ls=":")

    # right: dataflow understanding
    ax.text(6.15, 5.8, "What the work showed: count barriers, not hops", fontsize=12.5, fontweight="bold", color=TEAL)
    ax.text(6.15, 5.3, "REQUIRED by semantics: keep", fontsize=10, fontweight="bold", color=RED)
    req = ["one snapshot per query", "completion before aggregates", "shortest-path levels", "clause boundaries with mutation", "limits, cancel, deadline"]
    for i, t in enumerate(req):
        _box(ax, 6.15, 4.75 - i * 0.55, 3.2, 0.42, "#FBE9E7", RED, 1.4, 0.05)
        ax.text(6.3, 4.96 - i * 0.55, t, va="center", fontsize=9.5, color=NAVY)
    ax.text(9.65, 5.3, "ARTIFACT of coordinator: removable", fontsize=10, fontweight="bold", color=TEAL)
    art = ["barrier per pattern element", "per-depth barrier for reachability", "hydration fan-out before bind", "dedup after transmission", "whole frontier held in memory"]
    for i, t in enumerate(art):
        _box(ax, 9.65, 4.75 - i * 0.55, 3.45, 0.42, "#E6F4F1", TEAL, 1.4, 0.05)
        ax.text(9.8, 4.96 - i * 0.55, t, va="center", fontsize=9.5, color=NAVY)
    ax.text(6.15, 1.8, "default stays the barrier; each removal is justified per operator", fontsize=10, color=NAVY, style="italic")
    _box(ax, 6.15, 0.4, 6.95, 1.1, "#F3F6FA", NAVY, 1.5, 0.05)
    ax.text(6.3, 1.32, "Better question: which barriers does Cypher require?", fontsize=11, fontweight="bold", color=NAVY, va="top")
    ax.text(6.3, 0.95, "monotone work (reachability, distinct targets) needs no per-level\ncoordination (CALM); trail uniqueness is a property of one path", fontsize=9.5, color=NAVY, va="top")
    fig.savefig(IMG / "revision.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_demo1():
    fig, ax = plt.subplots(figsize=(13.3, 6.1))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 6.1)
    ax.axis("off")
    heads = [(0.2, "1. Load from CSV"), (4.6, "2. Execute queries"), (9.0, "3. Review results")]
    for x, h in heads:
        _box(ax, x, 0.35, 4.1, 5.0, "#F3F6FA", NAVY, 1.2, 0.05)
        ax.text(x + 2.05, 5.6, h, ha="center", fontsize=13, fontweight="bold", color=TEAL)
    for x in (4.35, 8.75):
        ax.annotate("", xy=(x + 0.2, 2.85), xytext=(x - 0.1, 2.85), arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=2.5))

    # panel 1
    for i, name in enumerate(["movies.csv", "ratings.csv"]):
        _box(ax, 0.45 + i * 1.9, 4.2, 1.7, 0.7, "white", NAVY, 1.4, 0.05)
        ax.text(1.3 + i * 1.9, 4.55, name, ha="center", va="center", fontsize=10.5, color=NAVY, family="monospace")
        ax.annotate("", xy=(2.25, 3.75), xytext=(1.3 + i * 1.9, 4.2), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.3))
    _box(ax, 0.45, 3.05, 3.6, 0.65, TEAL, TEAL, 1.2, 0.06)
    ax.text(2.25, 3.375, "Python loader + vegclient", ha="center", va="center", fontsize=10.5, color="white", fontweight="bold")
    _box(ax, 0.45, 0.6, 3.6, 2.15, "#E6F4F1", TEAL, 1.2, 0.05)
    ax.text(0.6, 2.6, "UNWIND $ratings AS r\nMATCH (u:User {user_id: r.user_id}),\n      (m:Movie {movie_id: r.movie_id})\nCREATE (u)-[:RATED {rating: r.rating}]\n       ->(m)",
            fontsize=8.2, color=NAVY, family="monospace", va="top", linespacing=1.4)
    ax.text(0.6, 1.05, "parameters in batches; the same\nCypher a single node would take", fontsize=9, color=NAVY, va="top", style="italic")

    # panel 2: recommendation shape
    pts = {"u": (5.2, 4.3, "target\nuser", NAVY), "m1": (6.4, 4.8, "shared\nmovie", TEAL), "m2": (6.4, 3.7, "shared\nmovie", TEAL),
           "p": (7.6, 4.3, "peer\nuser", NAVY), "c": (8.3, 3.2, "candidate\nmovie", RED)}
    edges = [("u", "m1"), ("u", "m2"), ("p", "m1"), ("p", "m2"), ("p", "c")]
    for a, c in edges:
        (x1, y1, *_), (x2, y2, *_) = pts[a], pts[c]
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.5, shrinkA=22, shrinkB=22))
    for x, y, t, col in pts.values():
        ax.add_patch(plt.Circle((x, y), 0.42, color=col))
        ax.text(x, y, t, ha="center", va="center", fontsize=7.5, color="white", fontweight="bold")
    ax.text(6.65, 2.95, "all edges are :RATED", ha="center", fontsize=9, color=GREY, style="italic")
    bullets = ["peers: similar ratings, 3+ shared movies", "candidates: peers' 4.0+ movies the", "target has not seen",
               "rank: similarity-weighted, LIMIT n"]
    for i, t in enumerate(bullets):
        ax.text(4.8, 2.55 - i * 0.38, t, fontsize=9.5, color=NAVY, va="top")
    ax.text(4.8, 0.75, "multi-hop: the shape this talk optimizes", fontsize=9.5, fontweight="bold", color=RED, va="top")

    # panel 3: results table
    rows = [("movie_id", "title", "score")] + [("...", "...", "...")] * 3
    for i, r in enumerate(rows):
        yy = 4.55 - i * 0.55
        _box(ax, 9.2, yy - 0.22, 3.7, 0.46, NAVY if i == 0 else "white", NAVY, 1.2, 0.03)
        for x, t in zip((9.3, 10.5, 12.0), r):
            ax.text(x, yy, t, va="center", fontsize=9.5, color="white" if i == 0 else NAVY, family="monospace", fontweight="bold" if i == 0 else "normal")
    ax.text(9.2, 2.45, "ORDER BY score DESC", fontsize=9.5, color=NAVY, family="monospace")
    for i, t in enumerate(["rows arrive in Python: same API, same", "shape as the single-node case", "", "optional: rerun on 1 vs 3 nodes", "and compare the top-n"]):
        ax.text(9.2, 2.05 - i * 0.28, t, fontsize=9.5, color=NAVY, va="top")
    ax.text(11.05, 0.45, "illustrative rows; the demo shows real output", ha="center", fontsize=8.5, color=GREY, style="italic")
    fig.savefig(IMG / "demo_movies.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_barriers_rtt():
    fig, ax = plt.subplots(figsize=(13.3, 6.1))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 6.1)
    ax.axis("off")
    # timeline: the 3-hop query as 9 sequential barriers, each about one round trip
    ax.text(0.2, 5.85, "3-hop query: 6 sequential barriers, each waits about one round trip", fontsize=12.5, fontweight="bold", color=NAVY)
    chips = [("scan", NAVY), ("scan", NAVY), ("adj", RED), ("adj", RED), ("adj", RED), ("hyd\nend vtx", TEAL)]
    cw = 1.95
    for i, (t, col) in enumerate(chips):
        x = 0.35 + i * (cw + 0.1)
        _box(ax, x, 4.35, cw, 0.8, col, col, 1.2, 0.05)
        ax.text(x + cw / 2, 4.75, t, color="white", ha="center", va="center", fontsize=10, fontweight="bold")
    ax.annotate("", xy=(12.5, 4.1), xytext=(0.35, 4.1), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.5))
    ax.text(6.4, 3.8, "time at the coordinator: 2.1 ms at RTT 0, 23.3 ms at RTT 5 ms", ha="center", fontsize=11, fontweight="bold", color=RED)
    ax.text(0.35, 3.45, "scan, hydrate and adjacency are fan-outs; the coordinator waits for all of them, then binds, then starts the next. Order is schematic.", fontsize=9, color=GREY)
    # chart: wall time, RTT 0 vs RTT 5, with barrier counts
    qs = [("1-hop\n+ filter", 4, 1.4, 15.0), ("2-hop", 5, 1.6, 17.6), ("3-hop", 6, 2.1, 23.3), ("*1..4\ncount distinct", 6, 9.6, 32.9), ("ALL\nSHORTEST", 8, 17.2, 64.7)]
    base, sc = 0.75, 0.026
    ax.text(0.35, 3.05, "wall time (ms)", fontsize=10.5, fontweight="bold", color=NAVY)
    for i, (lab, nb, w0, w5) in enumerate(qs):
        x = 0.7 + i * 1.75
        ax.add_patch(plt.Rectangle((x, base), 0.6, w0 * sc, color=TEAL))
        ax.add_patch(plt.Rectangle((x + 0.65, base), 0.6, w5 * sc, color=RED))
        ax.text(x + 0.3, base + w0 * sc + 0.05, f"{w0:g}", ha="center", fontsize=9, color=NAVY)
        ax.text(x + 0.95, base + w5 * sc + 0.05, f"{w5:g}", ha="center", fontsize=9, color=NAVY, fontweight="bold")
        ax.text(x + 0.62, base - 0.1, lab, ha="center", va="top", fontsize=9, color=NAVY)
        ax.text(x + 0.62, base + 0.02 + max(w5 * sc, 0) + 0.3, f"{nb} barriers", ha="center", fontsize=9.5, fontweight="bold", color=NAVY)
    ax.plot([0.5, 9.4], [base, base], color=GREY, lw=1)
    ax.add_patch(plt.Rectangle((9.8, 2.55), 0.25, 0.2, color=TEAL))
    ax.text(10.15, 2.65, "RTT 0 ms", va="center", fontsize=9.5, color=NAVY)
    ax.add_patch(plt.Rectangle((9.8, 2.2), 0.25, 0.2, color=RED))
    ax.text(10.15, 2.3, "RTT 5 ms", va="center", fontsize=9.5, color=NAVY)
    ax.text(9.8, 1.8, "at 5 ms, wall time\nrises with barrier count;\nfixed hops are nearly flat\nat 0 ms", fontsize=9.5, color=NAVY, va="top")
    ax.text(9.8, 0.95, "*1..4 and ALL SHORTEST:\nlocal work at RTT 0 is\n8-15 ms, so not purely\nbarrier-bound", fontsize=9, color=GREY, va="top", style="italic")
    ax.text(0.35, 0.05, "3 nodes, 3 partitions, RF 3, one process; RTT emulated by a delaying TCP proxy. Barrier counts are the same on 1 and 3 nodes. 2,000 airports, ~12,000 routes.",
            fontsize=8.5, color=GREY, style="italic")
    fig.savefig(IMG / "barriers_rtt.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_locality():
    fig, ax = plt.subplots(figsize=(13.3, 6.1))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 6.1)
    ax.axis("off")
    ax.text(0.2, 5.85, "What is already co-located decides what a hop costs", fontsize=12.5, fontweight="bold", color=NAVY)
    # P1 / P2
    _box(ax, 0.2, 3.1, 3.2, 2.4, "#E6F4F1", TEAL, 1.6, 0.05)
    ax.text(1.8, 5.3, "owner(source)", ha="center", fontsize=10.5, fontweight="bold", color=TEAL)
    ax.text(1.8, 4.2, "source vertex + properties\noutbound edges + edge properties\n-> one request: enumerate,\nedge predicates, dedup", ha="center", va="center", fontsize=9.5, color=NAVY)
    _box(ax, 4.0, 3.1, 2.6, 2.4, "#FDF3E7", RED, 1.6, 0.05)
    ax.text(5.3, 5.3, "owner(target)", ha="center", fontsize=10.5, fontweight="bold", color=RED)
    ax.text(5.3, 4.2, "target labels\ntarget properties\n\nthe only reason a hop\nneeds a second partition", ha="center", va="center", fontsize=9.5, color=NAVY)
    ax.annotate("", xy=(4.0, 4.2), xytext=(3.4, 4.2), arrowprops=dict(arrowstyle="-|>", color=RED, lw=2, ls="--"))
    # two hop shapes
    _box(ax, 7.0, 4.25, 6.1, 1.25, "#EAF5EA", "#2E7D32", 1.5, 0.05)
    ax.text(7.15, 5.35, "Hop uses source, edge, edge type only", fontsize=10.5, fontweight="bold", color="#2E7D32", va="top")
    ax.text(7.15, 4.95, "answered on owner(source); no target-side access.\nDirect propagation adds little.", fontsize=9.5, color=NAVY, va="top")
    _box(ax, 7.0, 3.0, 6.1, 1.0, "#FBE9E7", RED, 1.5, 0.05)
    ax.text(7.15, 3.85, "Hop needs target label/property data", fontsize=10.5, fontweight="bold", color=RED, va="top")
    ax.text(7.15, 3.5, "hydrate barrier. Direct propagation helps most here,\nand when the frontier grows.", fontsize=9.5, color=NAVY, va="top")
    # shrinking claim
    ax.text(0.2, 2.55, "The claim shrank as the baseline got honest (3-hop)", fontsize=12.5, fontweight="bold", color=NAVY)
    bars = [("model vs today's executor", 2.2, GREY), ("after cheap gRPC fixes (reasoned)", 1.75, TEAL), ("spike, measured at 5 ms RTT", 1.08, RED)]
    for i, (lab, v, col) in enumerate(bars):
        y = 1.85 - i * 0.6
        ax.add_patch(plt.Rectangle((4.4, y - 0.18), (v - 1.0) * 3.0, 0.4, color=col))
        ax.text(4.3, y, lab, ha="right", va="center", fontsize=10, color=NAVY)
        ax.text(4.4 + (v - 1.0) * 3.0 + 0.1, y, f"{v:g}x", va="center", fontsize=10.5, fontweight="bold", color=NAVY)
    ax.plot([4.4, 4.4], [0.45, 2.2], color=GREY, lw=1)
    ax.text(4.4, 0.25, "1.0x = no gain (1-hop: nothing)", ha="left", fontsize=9, color=GREY)
    _box(ax, 8.9, 0.6, 4.2, 1.7, "#F3F6FA", NAVY, 1.4, 0.05)
    ax.text(9.05, 2.15, "Dropped without direct propagation:", fontsize=10, fontweight="bold", color=NAVY, va="top")
    ax.text(9.05, 1.75, "- hydrate:root rides in the adjacency\n  request\n- second root scan issued with the first\nreasoned, not built (Remaining Work)", fontsize=9.5, color=NAVY, va="top")
    ax.text(8.9, 0.35, "state gains against the improved baseline", fontsize=9.5, color=RED, fontweight="bold")
    fig.savefig(IMG / "locality.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_invariants():
    fig, ax = plt.subplots(figsize=(13.3, 6.1))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 6.1)
    ax.axis("off")
    cols = [(0.2, 3.1, "The invariant", NAVY), (3.75, 4.0, "Why we were tempted", RED), (8.35, 4.9, "What it forced instead", TEAL)]
    for x, w, h, col in cols:
        ax.text(x, 5.8, h, fontsize=12.5, fontweight="bold", color=col)
    rows = [
        ("Eliminate work before\noptimizing work", "make hydration and the\ncoordinator bind faster",
         "ask why the frontier passes through the\ncoordinator: required barriers vs artifacts"),
        ("Frontier dedup before\ncommunication", "forward every edge; dedup\nafter it arrives",
         "forward vertex IDs, not paths or entities;\nowner(target) filters and dedups locally"),
        ("Network cost dominates\nlocal cost", "skip termination bookkeeping:\nsimpler to wait at the coordinator",
         "accept the sent = consumed ledger and more\ncoordinator messages to save legs"),
        ("Benchmark governance", "gain came in far below the model's:\nreshape storage, or stretch the claim",
         "keep storage graph-shaped; re-baseline;\nthe claim shrank, 2.2x modelled, 1.08x measured"),
    ]
    for i, (inv, temp, forced) in enumerate(rows):
        y = 4.55 - i * 1.22
        _box(ax, 0.2, y - 0.5, 3.3, 1.0, NAVY, NAVY, 1.2, 0.05)
        ax.text(1.85, y, inv, color="white", ha="center", va="center", fontsize=11, fontweight="bold")
        _box(ax, 3.75, y - 0.5, 4.1, 1.0, "#FBE9E7", RED, 1.4, 0.05)
        ax.text(3.9, y, temp, va="center", fontsize=10.5, color=NAVY)
        _box(ax, 8.2, y - 0.5, 4.9, 1.0, "#E6F4F1", TEAL, 1.4, 0.05)
        ax.text(8.35, y, forced, va="center", fontsize=10.5, color=NAVY)
        ax.annotate("", xy=(3.72, y), xytext=(3.5, y), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.5))
        ax.annotate("", xy=(8.17, y), xytext=(7.88, y), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.5))
    ax.text(6.65, -0.1, "Each invariant closed off the easy answer and pointed at the better one.", ha="center", fontsize=11.5, fontweight="bold", color=RED)
    fig.savefig(IMG / "invariants_held.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_invariants_next():
    fig, ax = plt.subplots(figsize=(13.3, 6.1))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 6.1)
    ax.axis("off")
    ax.text(6.65, 5.85, "Candidate invariants for discussion: not adopted", ha="center", fontsize=13, fontweight="bold", color=RED)
    lanes = [
        (0.2, "Clustered database", NAVY, [
            ("Placement is computed, not looked up", "no directory on the query path"),
            ("Query state is bounded", "frontier + in-flight msgs, backpressure"),
            ("Fast path has a slow-path oracle", "checked under injected faults"),
            ("Causal order, not wall-clock", "stated design intent; formalize it")]),
        (4.6, "Both", TEAL, [
            ("Every barrier cites a semantic reason", "artifacts need a reason to exist"),
            ("Cost is visible in the plan", "EXPLAIN shows legs and barriers")]),
        (9.0, "Graph database", RED, [
            ("Cost scales with candidate set", "not graph size: Top-K for traversals"),
            ("Aggregates maintained, not traversed", "extend to variable-length")]),
    ]
    for x, head, col, cards in lanes:
        w = 4.1
        ax.text(x + w / 2, 5.35, head, ha="center", fontsize=12.5, fontweight="bold", color=col)
        for i, (t, sub) in enumerate(cards):
            y = 4.4 - i * 1.15
            _box(ax, x, y - 0.5, w, 1.0, "white", col, 1.8, 0.05)
            ax.text(x + 0.15, y + 0.2, t, fontsize=10, fontweight="bold", color=NAVY, va="center")
            ax.text(x + 0.15, y - 0.2, sub, fontsize=9, color=GREY, va="center")
    ax.text(6.65, 0.1, "Each one is evidence-backed by this work or an existing design decision; adopting any is a design decision, not a result.",
            ha="center", fontsize=9.5, color=GREY, style="italic")
    fig.savefig(IMG / "invariants_next.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_compare_impl():
    fig, ax = plt.subplots(figsize=(13.3, 6.1))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 6.1)
    ax.axis("off")

    def panel(x0, title, sub, col, fill, dashed):
        _box(ax, x0, 2.15, 6.35, 3.3, fill, col, 1.8, 0.05)
        if dashed:
            ax.patches[-1].set_linestyle("--")
        ax.text(x0 + 3.17, 5.9, title, ha="center", fontsize=12.5, fontweight="bold", color=col)
        ax.text(x0 + 3.17, 5.62, sub, ha="center", fontsize=9, color=GREY, style="italic")

    def owner(x, y, name, col, mailbox):
        _box(ax, x - 0.65, y - 0.35, 1.3, 0.7, col, col, 1.2, 0.05)
        ax.text(x, y, name, color="white", ha="center", va="center", fontsize=10, fontweight="bold")
        if mailbox:
            for k in range(3):
                ax.add_patch(plt.Rectangle((x - 0.45 + k * 0.32, y - 0.62), 0.26, 0.17, fc="white", ec=col, lw=1))

    # left: presumed actors
    panel(0.2, "Presumed: actor-based (not built)", "assumptions to verify, not findings", RED, "#FDF3E7", True)
    _box(ax, 1.75, 4.3, 3.3, 0.7, NAVY, NAVY, 1.2, 0.05)
    ax.text(3.4, 4.65, "query actor (coordinator)", color="white", ha="center", va="center", fontsize=10, fontweight="bold")
    for x, n in zip((1.4, 3.4, 5.4), ("P1 actor", "P2 actor", "P3 actor")):
        owner(x, 3.15, n, RED, True)
    for x in (1.4, 5.4):
        ax.annotate("", xy=(x, 3.5), xytext=(x + (0.6 if x < 3 else -0.6), 4.3), arrowprops=dict(arrowstyle="<|-|>", color=GREY, lw=1.4))
    for a, c in ((1.4, 3.4), (3.4, 5.4)):
        ax.annotate("", xy=(c - 0.67, 3.15), xytext=(a + 0.67, 3.15), arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.8))
    ax.text(3.4, 2.3, "runtime supplies: mailboxes, supervision, remote transport", ha="center", fontsize=9, color=RED, fontweight="bold")

    # right: the spike
    panel(6.75, "Spike: gRPC peer forwarding + ledger (built)", "feature-flagged: VEG_CHAIN_EXPANSION, VEG_CHAIN_ONEWAY", TEAL, "#E6F4F1", False)
    _box(ax, 8.3, 4.3, 3.3, 0.7, NAVY, NAVY, 1.2, 0.05)
    ax.text(9.95, 4.78, "coordinator", color="white", ha="center", va="center", fontsize=10, fontweight="bold")
    ax.text(9.95, 4.5, "ledger: sent = consumed", color="white", ha="center", va="center", fontsize=8.5)
    for x, n in zip((7.95, 9.95, 11.95), ("P1 owner", "P2 owner", "P3 owner")):
        owner(x, 3.15, n, TEAL, False)
    for x in (7.95, 11.95):
        ax.annotate("", xy=(x, 3.5), xytext=(x + (0.6 if x < 9 else -0.6), 4.3), arrowprops=dict(arrowstyle="<|-", color=GREY, lw=1.4, ls="--"))
    for a, c in ((7.95, 9.95), (9.95, 11.95)):
        ax.annotate("", xy=(c - 0.67, 3.15), xytext=(a + 0.67, 3.15), arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=1.8))
    ax.text(9.95, 2.6, "dashed: reports of consumed ids", ha="center", fontsize=8.5, color=GREY)
    ax.text(9.95, 2.3, "runtime supplies: existing gRPC, peer dialer, leases", ha="center", fontsize=9, color=TEAL, fontweight="bold")

    # bottom: same / needed / differs
    cards = [(0.2, "Same in both", NAVY, "owners forward vertex IDs directly;\ncoordinator keeps snapshot, cancel, deadline\nand the final result"),
             (4.65, "Needed in both (reasoned)", RED, "termination detection: someone must know\nthe dataflow is quiet. Ledger, tombstones,\ndeadline, CancelChain. Actors do not\ngive it for free"),
             (9.1, "What differs", TEAL, "who supplies mailboxes, supervision,\nand transport. The spike got the benefit\nwithout a framework; the framework\nquestion is deferred")]
    for x, h, col, t in cards:
        _box(ax, x, 0.2, 4.0, 1.75, "white", col, 1.8, 0.05)
        ax.text(x + 0.15, 1.8, h, fontsize=11, fontweight="bold", color=col, va="top")
        ax.text(x + 0.15, 1.4, t, fontsize=9.3, color=NAVY, va="top", linespacing=1.4)
    fig.savefig(IMG / "compare_impl.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_delta(with_prop):
    fig, ax = plt.subplots(figsize=(13.3, 6.1))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 6.1)
    ax.axis("off")
    ax.text(0.3, 5.85, "Sequential round trips (slope of wall time vs RTT)", fontsize=12, fontweight="bold", color=NAVY)
    ax.text(6.9, 5.85, "Wall time at 20 ms RTT, 3 nodes, degree 20 (ms)", fontsize=12, fontweight="bold", color=NAVY)
    ax.plot([6.65, 6.65], [1.5, 5.8], color=GREY, lw=1, ls=":")
    # left: RTT slopes
    base_y, k = 1.9, 0.55
    shapes = [("2-hop", 3.3, 3.5, 3.7, "0.90x"), ("3-hop", 4.3, 4.0, 3.9, "1.08x"), ("4-hop", 4.7, 4.5, 3.3, "1.44x")]
    ax.plot([0.4, 6.3], [base_y, base_y], color=GREY, lw=1)
    for i, (lab, bl, mo, sp, gain) in enumerate(shapes):
        gx = 0.7 + i * 1.95
        if not with_prop:
            ax.add_patch(plt.Rectangle((gx + 0.3, base_y), 0.9, bl * k, color=RED))
            ax.text(gx + 0.75, base_y + bl * k + 0.08, f"{bl:g}", ha="center", fontsize=10.5, fontweight="bold", color=NAVY)
        else:
            ax.add_patch(plt.Rectangle((gx, base_y), 0.5, bl * k, fc="#D9D9D9", ec=GREY))
            ax.add_patch(plt.Rectangle((gx + 0.55, base_y), 0.5, mo * k, fc="white", ec=TEAL, lw=1.6, ls="--"))
            ax.add_patch(plt.Rectangle((gx + 1.1, base_y), 0.5, sp * k, color=TEAL))
            for dx, v, col in ((0.25, bl, GREY), (0.8, mo, TEAL), (1.35, sp, TEAL)):
                ax.text(gx + dx, base_y + v * k + 0.06, f"{v:g}", ha="center", fontsize=9, color=NAVY)
            ax.text(gx + 0.8, base_y + max(bl, mo, sp) * k + 0.3, gain, ha="center", fontsize=11, fontweight="bold", color=TEAL)
        ax.text(gx + 0.8, base_y - 0.12, lab, ha="center", va="top", fontsize=10, color=NAVY)
    if with_prop:
        ax.add_patch(plt.Rectangle((0.5, 5.45), 0.25, 0.17, fc="#D9D9D9", ec=GREY))
        ax.text(0.85, 5.53, "hop-by-hop", va="center", fontsize=9, color=NAVY)
        ax.add_patch(plt.Rectangle((2.0, 5.45), 0.25, 0.17, fc="white", ec=TEAL, ls="--"))
        ax.text(2.35, 5.53, "model", va="center", fontsize=9, color=NAVY)
        ax.add_patch(plt.Rectangle((3.1, 5.45), 0.25, 0.17, color=TEAL))
        ax.text(3.45, 5.53, "spike (measured)", va="center", fontsize=9, color=NAVY)
        ax.text(5.05, 5.53, "gain at 5 ms", fontsize=9, color=TEAL, va="center", fontweight="bold")
    # right: wall at 20 ms
    rows = [("2hop", 75, 80), ("3hop", 110, 98), ("3hop all ends", 118, 77), ("4hop all ends", 590, 177)]
    sc = 3.3 / 590
    for i, (lab, hb, ow) in enumerate(rows):
        y = 4.7 - i * 0.85
        ax.text(8.55, y - 0.02, lab, ha="right", va="center", fontsize=10, color=NAVY)
        if not with_prop:
            ax.add_patch(plt.Rectangle((8.7, y - 0.17), hb * sc, 0.34, color=RED))
            ax.text(8.7 + hb * sc + 0.1, y, f"{hb}", va="center", fontsize=10, fontweight="bold", color=NAVY)
        else:
            ax.add_patch(plt.Rectangle((8.7, y - 0.03), hb * sc, 0.26, fc="#D9D9D9", ec=GREY))
            ax.add_patch(plt.Rectangle((8.7, y - 0.31), ow * sc, 0.26, color=TEAL))
            ax.text(8.7 + hb * sc + 0.1, y + 0.1, f"{hb}", va="center", fontsize=9, color=NAVY)
            ax.text(8.7 + ow * sc + 0.1, y - 0.18, f"{ow}", va="center", fontsize=9.5, fontweight="bold", color=TEAL)
    if with_prop:
        ax.text(8.7, 1.62, "grey hop-by-hop, teal one-way return", fontsize=9, color=GREY)
        ax.text(10.5, 4.45, "2-hop: no help,\nentry cost > one barrier saved", fontsize=9, color=RED, va="top", style="italic")
    # bottom strips
    if not with_prop:
        _box(ax, 0.3, 0.2, 12.8, 1.1, "#FBE9E7", RED, 1.5, 0.05)
        ax.text(0.45, 1.15, "Flags off: coordinator is a barrier after every phase", fontsize=11, fontweight="bold", color=RED, va="top")
        ax.text(0.45, 0.8, "3-hop: 6 barriers, and wall time tracks RTT (slope 4.3 RTTs). Measured against the pre-spike tree, one box.\n"
                "Demo: VEG_BARRIER_BREAKDOWN=1 go test ./cmd/vitaledge -run TestBarrierBreakdown -v -count=1   (VEG_BARRIER_RTTS_US=0,500,2000,5000)",
                fontsize=9.3, color=NAVY, va="top", linespacing=1.5)
    else:
        _box(ax, 0.3, 0.2, 12.8, 1.1, "#E6F4F1", TEAL, 1.5, 0.05)
        ax.text(0.45, 1.15, "Flags on: VEG_CHAIN_EXPANSION / VEG_CHAIN_ONEWAY. Rows identical to hop-by-hop; 4-hop gains most", fontsize=11, fontweight="bold", color=TEAL, va="top")
        ax.text(0.45, 0.8, "Costs: 41 coordinator messages vs 1 RPC (4-hop, degree 20) | acks 45-67% of reports up to 12 nodes | ledger ~3% of wall on one box\n"
                "Owner-side dedup cuts bytes and reads, not messages | cap 65,536 ids per chain; beyond it fixed-length fails, reach falls back",
                fontsize=9.3, color=NAVY, va="top", linespacing=1.5)
    ax.text(13.1, 1.4, "one box, emulated RTT", ha="right", fontsize=8.5, color=GREY, style="italic")
    fig.savefig(IMG / ("delta_with.png" if with_prop else "delta_without.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_paths():
    fig, ax = plt.subplots(figsize=(13.3, 6.1))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 6.1)
    ax.axis("off")
    ax.text(0.3, 5.85, "Query", fontsize=12, fontweight="bold", color=NAVY)
    ax.text(5.5, 5.85, "Frontier levels and barriers", fontsize=12, fontweight="bold", color=NAVY)
    ax.text(10.1, 5.85, "Is a barrier required?", fontsize=12, fontweight="bold", color=NAVY)
    rows = [
        ("Named path, fixed length", "p = (a)-[:R]->()-[:R]->(b)\nRETURN p", "none", TEAL,
         "NO: built from adjacency at the\ncoordinator; paths never move.\nOutput-bound: only 11-24% faster"),
        ("Unbounded reach", "(a)-[:R*1..]->(b)\nRETURN DISTINCT b", "none", TEAL,
         "NO: reachability is monotone (CALM).\nOne visited set, vertex-level dedup;\nowners run on without level syncs"),
        ("shortestPath", "shortestPath(\n  (a)-[:R*]->(b))", "all", RED,
         "YES, semantic: a distance is final\nonly when every shorter arrival is in.\nStays hop-by-hop on purpose"),
    ]
    rng = [0.5, 0.5, 0.5]
    for i, (name, q, bar, col, verdict) in enumerate(rows):
        y0 = 4.2 - i * 1.5
        _box(ax, 0.2, y0 - 0.5, 12.9, 1.4, "#FAFAFA", "#CCCCCC", 1, 0.05)
        ax.text(0.4, y0 + 0.82, name, fontsize=11, fontweight="bold", color=col, va="top")
        ax.text(0.4, y0 + 0.4, q, fontsize=9.5, family="monospace", color=NAVY, va="top", linespacing=1.4)
        xs = [4.7, 6.3, 7.9, 9.5]
        for lv, x in enumerate(xs):
            n = [1, 2, 3, 3][lv] if i != 1 else [1, 2, 3, 2][lv]
            for k in range(n):
                yy = y0 + 0.15 + (k - (n - 1) / 2) * 0.27
                ax.add_patch(plt.Circle((x, yy), 0.1, color=NAVY if lv == 0 else col, alpha=1 if lv == 0 else 0.8))
                if lv > 0:
                    for k0 in range(max(1, [1, 2, 3, 3][lv - 1] if i != 1 else [1, 2, 3, 2][lv - 1])):
                        pn = [1, 2, 3, 3][lv - 1] if i != 1 else [1, 2, 3, 2][lv - 1]
                        py = y0 + 0.15 + (k0 - (pn - 1) / 2) * 0.27
                        if abs(k0 - k) <= 1:
                            ax.plot([xs[lv - 1] + 0.13, x - 0.13], [py, yy], color="#AAAAAA", lw=0.8, zorder=0)
            ax.text(x, y0 - 0.33, f"L{lv}", ha="center", fontsize=9, color=GREY)
        if bar == "all":
            for x in (5.5, 7.1, 8.7):
                ax.plot([x, x], [y0 - 0.4, y0 + 0.65], color=RED, lw=3)
            ax.text(7.1, y0 + 0.72, "level barrier (coordinator quiescence)", ha="center", fontsize=8.5, color=RED, fontweight="bold")
        else:
            ax.annotate("", xy=(10.0, y0 + 0.15), xytext=(4.5, y0 + 0.15), arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.5, ls="--", alpha=0.6), zorder=0)
            ax.text(7.3, y0 + 0.72, "flows on, no per-level sync; termination ledger closes once", ha="center", fontsize=8.5, color=TEAL, fontweight="bold")
        ax.text(10.1, y0 + 0.2, verdict, fontsize=9.8, color=NAVY, va="center", linespacing=1.45)
    ax.text(0.3, 0.05, "Required barriers are semantic. A count of barriers is not a count of waste. Not covered: *0.., LIMIT early termination, non-equality predicates, incoming-edge properties.", fontsize=8.8, color=GREY)
    fig.savefig(IMG / "paths.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def _fig():
    fig, ax = plt.subplots(figsize=(13.3, 6.1))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(0, 6.1)
    ax.axis("off")
    return fig, ax


def _arrow(ax, p, q, col=NAVY, lw=1.6, ls="-"):
    ax.annotate("", xy=q, xytext=p, arrowprops=dict(arrowstyle="->", color=col, lw=lw, ls=ls))


def draw_faults():
    fig, ax = _fig()
    ax.text(0.3, 5.85, "Faults at RPC boundaries (3 nodes, real gRPC)", fontsize=12, fontweight="bold", color=NAVY)
    for x, y, lab in ((1.3, 3.6, "Coordinator"), (5.0, 4.5, "Peer A"), (5.0, 2.3, "Peer B")):
        _box(ax, x - 0.9, y - 0.4, 1.8, 0.8, "#E8EEF5", NAVY, 1.5, 0.05)
        ax.text(x, y, lab, ha="center", va="center", fontsize=11, fontweight="bold", color=NAVY)
    _arrow(ax, (2.2, 3.85), (4.1, 4.4))
    _arrow(ax, (2.2, 3.35), (4.1, 2.4))
    _arrow(ax, (5.0, 4.1), (5.0, 2.7))
    _arrow(ax, (4.1, 4.2), (2.2, 3.7), TEAL, 1.3, "--")
    ax.text(3.0, 4.55, "chain.message", fontsize=9.5, color=RED, fontweight="bold", rotation=15)
    ax.text(5.15, 3.4, "chain.forward", fontsize=9.5, color=RED, fontweight="bold")
    ax.text(0.5, 2.95, "chain.deliver\n(reports back)", va="top", fontsize=9.5, color=RED, fontweight="bold")
    ax.text(0.4, 2.15, "Faults: error (partition), silent drop (loss),\nduplicate report, delay + reorder (0-150 ms),\ncrash (conns closed, no notice), restart, promotion", fontsize=9.5, color=NAVY, va="top", linespacing=1.5)
    # invariant banner
    _box(ax, 0.3, 0.2, 6.5, 0.8, "#E6F4F1", TEAL, 1.5, 0.05)
    ax.text(3.55, 0.6, "Invariant: the statement FAILS, or returns EXACTLY\nthe hop-by-hop oracle rows. Never different rows.", ha="center", va="center", fontsize=10, fontweight="bold", color=TEAL, linespacing=1.4)
    # right table-like outcomes
    ax.text(7.3, 5.85, "What happened", fontsize=12, fontweight="bold", color=NAVY)
    rows = [
        ("Participant crash mid-chain", "fails ~1 s, Unavailable; survivors cancel", RED),
        ("Silent drop of forward/report", "ends at the 3 s deadline, not early", RED),
        ("Duplicated reports", "succeeds, rows = oracle", TEAL),
        ("Delay + reordering", "all succeed, rows = oracle", TEAL),
        ("Crash, stays down, promotion", "in-flight fails; ~7 s later rows = oracle", TEAL),
    ]
    for i, (a, o, c) in enumerate(rows):
        y = 5.2 - i * 0.62
        ax.add_patch(plt.Circle((7.45, y), 0.09, color=c))
        ax.text(7.7, y + 0.1, a, fontsize=10, fontweight="bold", color=NAVY, va="center")
        ax.text(7.7, y - 0.17, o, fontsize=9.3, color=GREY, va="center")
    ax.text(7.3, 2.1, "Crash window under load (promotion not yet done)", fontsize=10.5, fontweight="bold", color=NAVY)
    for i, (n, lab, c) in enumerate(((4284, "statements run", NAVY), (4281, "failed", RED), (3, "oracle rows", TEAL), (0, "wrong / hung", TEAL))):
        x = 7.3 + i * 1.5
        _box(ax, x, 1.0, 1.35, 0.9, "white", c, 1.5, 0.05)
        ax.text(x + 0.675, 1.55, f"{n:,}", ha="center", va="center", fontsize=15, fontweight="bold", color=c)
        ax.text(x + 0.675, 1.2, lab, ha="center", va="center", fontsize=7.8, color=NAVY)
    ax.text(7.3, 0.55, "Models message-level loss and partition, not TCP.\nNot covered: slow-but-alive node + promotion.", ha="left", va="center", fontsize=8.3, color=GREY, style="italic")
    fig.savefig(IMG / "faults.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_found():
    fig, ax = _fig()
    ax.text(0.3, 5.85, "Four defects found: two in the product, two in the tests", fontsize=12, fontweight="bold", color=NAVY)
    cards = [
        ("PRODUCT", RED, "Lost cancel", "A cancel landing at the\nrequest deadline was lost:\nstate had already expired.",
         "Cancelled state now\noutlives its first expiry."),
        ("PRODUCT", RED, "panic: pebble closed", "Chain forwards outlived\nClose and touched a\nclosed store.",
         "Close stops, cancels, and\nwaits for forwards."),
        ("TEST", GREY, "Test judged too early", "Oracle checked for cancel\nbefore a slow node had\nfinished.",
         "Oracle waits for cancel or\n5 s of quiet."),
        ("TEST", GREY, "Flapping-link flake", "Failure budget leaked from\none statement into the\nfollow-up.",
         "Link now heals explicitly."),
    ]
    for i, (kind, c, title, cause, fix) in enumerate(cards):
        x = 0.3 + i * 3.2
        _box(ax, x, 1.7, 3.0, 3.85, "#FAFAFA", c, 2, 0.05)
        ax.add_patch(plt.Rectangle((x, 5.15), 3.0, 0.4, color=c))
        ax.text(x + 0.15, 5.35, kind, fontsize=10, fontweight="bold", color="white", va="center")
        ax.text(x + 0.15, 4.85, title, fontsize=11.5, fontweight="bold", color=NAVY, va="center")
        ax.text(x + 0.15, 4.4, "Symptom / cause", fontsize=8.8, color=GREY, va="center")
        ax.text(x + 0.15, 3.75, cause, fontsize=9.6, color=NAVY, va="center", linespacing=1.4)
        ax.plot([x + 0.15, x + 2.85], [3.1, 3.1], color="#CCCCCC", lw=1)
        ax.text(x + 0.15, 2.85, "Fix", fontsize=8.8, color=GREY, va="center")
        ax.text(x + 0.15, 2.3, fix, fontsize=9.6, color=TEAL, fontweight="bold", va="center", linespacing=1.4)
    _box(ax, 0.3, 0.3, 12.7, 1.1, "#E6F4F1", TEAL, 1.5, 0.05)
    ax.text(0.5, 1.15, "Three of the four surfaced under stress, not design review:", fontsize=11, fontweight="bold", color=TEAL, va="top")
    ax.text(0.5, 0.8, "CPU starvation on two cores | the race detector | 240 crash runs.   The cause of the original cold failure is inferred, not shown.", fontsize=10, color=NAVY, va="top")
    fig.savefig(IMG / "found.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_demo3():
    fig, ax = _fig()
    ax.text(0.3, 5.85, "The oracle is the spec; the model is the test", fontsize=12, fontweight="bold", color=NAVY)
    _box(ax, 0.3, 3.3, 2.4, 1.6, "#E8EEF5", NAVY, 1.5, 0.05)
    ax.text(1.5, 4.55, "Generator", ha="center", fontsize=11, fontweight="bold", color=NAVY)
    ax.text(1.5, 3.95, "pgregory.net/rapid\ndraws random operation\nsequences", ha="center", va="center", fontsize=9.3, color=NAVY, linespacing=1.4)
    _box(ax, 3.6, 4.15, 3.3, 0.95, "#FFF4E5", NAVY, 1.5, 0.05)
    ax.text(5.25, 4.62, "System under test", ha="center", fontsize=10.5, fontweight="bold", color=NAVY)
    ax.text(5.25, 4.3, "causal protocol / chain executor", ha="center", fontsize=8.8, color=NAVY)
    _box(ax, 3.6, 3.1, 3.3, 0.95, "#E6F4F1", TEAL, 1.5, 0.05)
    ax.text(5.25, 3.57, "Model / oracle", ha="center", fontsize=10.5, fontweight="bold", color=TEAL)
    ax.text(5.25, 3.25, "causalProtocolModel / hop-by-hop", ha="center", fontsize=8.8, color=NAVY)
    _arrow(ax, (2.7, 4.4), (3.6, 4.6))
    _arrow(ax, (2.7, 3.8), (3.6, 3.6))
    _box(ax, 7.6, 3.55, 2.0, 1.1, "white", NAVY, 1.5, 0.05)
    ax.text(8.6, 4.1, "Outcomes\nequal?", ha="center", va="center", fontsize=11, fontweight="bold", color=NAVY)
    _arrow(ax, (6.9, 4.6), (7.6, 4.3))
    _arrow(ax, (6.9, 3.6), (7.6, 3.9))
    ax.text(10.35, 4.85, "yes: next sequence", fontsize=10, color=TEAL, fontweight="bold")
    _arrow(ax, (9.6, 4.35), (10.3, 4.8), TEAL)
    _arrow(ax, (9.6, 3.85), (10.3, 3.3), RED)
    _box(ax, 10.3, 2.4, 2.7, 1.1, "#FBE9E7", RED, 1.5, 0.05)
    ax.text(11.65, 3.15, "Counterexample", ha="center", fontsize=10.5, fontweight="bold", color=RED)
    ax.text(11.65, 2.75, "shrinks to the minimal\noperation sequence", ha="center", va="center", fontsize=9.3, color=NAVY, linespacing=1.4)
    # two lanes of what is checked
    _box(ax, 0.3, 0.3, 6.2, 1.9, "#FAFAFA", "#CCCCCC", 1, 0.05)
    ax.text(0.5, 1.95, "Causal protocol", fontsize=10.5, fontweight="bold", color=NAVY, va="center")
    ax.text(0.5, 1.2, "Model predicts each read's value.\nrapid draws operations\n(TestCausalProtocolProperties).", fontsize=9.3, color=NAVY, va="center", linespacing=1.4)
    _box(ax, 6.8, 0.3, 6.2, 1.9, "#FAFAFA", "#CCCCCC", 1, 0.05)
    ax.text(7.0, 1.95, "Chain executor", fontsize=10.5, fontweight="bold", color=NAVY, va="center")
    ax.text(7.0, 1.2, "Result must equal hop-by-hop on 3 nodes\n(TestChainExpansionMatchesHopByHop).\nNot covered by the causal model.", fontsize=9.3, color=NAVY, va="center", linespacing=1.4)
    fig.savefig(IMG / "demo3.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_recommend():
    fig, ax = _fig()
    cols = [(0.3, "1  KEEP gRPC", GREY), (4.6, "2  MAKE EXPLICIT", NAVY), (8.9, "3  REMOVE BARRIERS", TEAL)]
    for x, t, c in cols:
        ax.add_patch(plt.Rectangle((x, 5.3), 4.1, 0.5, color=c))
        ax.text(x + 0.15, 5.55, t, fontsize=11, fontweight="bold", color="white", va="center")
        _box(ax, x, 1.9, 4.1, 3.4, "#FAFAFA", c, 1.5, 0.05)
    for i, t in enumerate(["Client API", "Planning hand-off", "Control plane", "Mutations", "Replication", "Snapshot leases"]):
        _box(ax, 0.55, 4.6 - i * 0.5, 3.6, 0.38, "#EDEDED", GREY, 1, 0.03)
        ax.text(0.7, 4.79 - i * 0.5, t, fontsize=10, color=NAVY, va="center")
    ax.text(0.4, 1.72, "No change", fontsize=9.5, color=GREY, style="italic")
    _box(ax, 4.85, 2.2, 3.6, 2.9, "#E8EEF5", NAVY, 2, 0.05)
    ax.text(6.65, 4.9, "Per-query execution entity", ha="center", fontsize=10.5, fontweight="bold", color=NAVY)
    for i, t in enumerate(["snapshot + leases", "causal clock handle", "frontier state", "outstanding work", "limits + cancellation"]):
        ax.text(5.1, 4.45 - i * 0.43, "- " + t, fontsize=10, color=NAVY, va="center")
    ax.text(4.7, 1.72, "The real gain; needs no actor framework", fontsize=9.3, color=NAVY, style="italic")
    ax.text(9.1, 5.0, "REMOVE (monotone)", fontsize=10, fontweight="bold", color=TEAL)
    for i, t in enumerate(["existence", "reachability", "distinct targets", "fixed multi-hop"]):
        ax.text(9.2, 4.65 - i * 0.32, "\u2713 " + t, fontsize=10, color=TEAL, va="center")
    ax.text(9.1, 3.25, "KEEP (semantic)", fontsize=10, fontweight="bold", color=RED)
    for i, t in enumerate(["shortest-path levels", "clause boundaries"]):
        ax.text(9.2, 2.9 - i * 0.32, "\u25a0 " + t, fontsize=10, color=RED, va="center")
    ax.text(8.95, 1.72, "An experiment, not an argument", fontsize=9.3, color=TEAL, style="italic")
    _box(ax, 0.3, 0.9, 12.7, 0.75, "#FFF4E5", "#C77700", 1.5, 0.05)
    ax.text(0.5, 1.27, "4  REVISIT ACTORS only if:", fontsize=11, fontweight="bold", color="#8A5200", va="center")
    ax.text(3.7, 1.27, "(a) a real, non-Compose deployment shows a win   or   (b) long-running workflows are required", fontsize=9.8, color=NAVY, va="center")
    ax.text(6.65, 0.4, "Not \"actors lost\": the spike got most of the benefit from plain gRPC streams. Actors are now a question about glue.", ha="center", fontsize=10, color=NAVY, fontweight="bold")
    fig.savefig(IMG / "recommend.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_learnings():
    fig, ax = _fig()
    ax.text(0.3, 5.85, "Five transferable lessons", fontsize=12, fontweight="bold", color=NAVY)
    w = 2.45
    heads = ["Question the framing", "Baseline first", "Termination first", "Oracle + faults", "Constraints help"]
    for i, h in enumerate(heads):
        x = 0.3 + i * (w + 0.12)
        _box(ax, x, 0.5, w, 5.0, "#FAFAFA", NAVY, 1.5, 0.05)
        ax.add_patch(plt.Rectangle((x, 5.0), w, 0.5, color=NAVY))
        ax.text(x + w / 2, 5.25, h, ha="center", va="center", fontsize=10, fontweight="bold", color="white")
    x = 0.3
    ax.text(x + w / 2, 4.4, "Which framework?", ha="center", fontsize=11, color=GREY)
    ax.plot([x + 0.35, x + w - 0.35], [4.4, 4.4], color=RED, lw=2)
    ax.text(x + w / 2, 3.7, "\u2193", ha="center", fontsize=18, color=NAVY)
    ax.text(x + w / 2, 2.6, "Which barriers does\nsemantics require?", ha="center", va="center", fontsize=11, fontweight="bold", color=TEAL, linespacing=1.4)
    x = 0.3 + (w + 0.12)
    ax.add_patch(plt.Rectangle((x + 0.4, 1.0), 0.6, 2.2 * 2.2 / 2.2 * 1.0 + 0.0, fc="white", ec=TEAL, ls="--", lw=1.6))
    ax.add_patch(plt.Rectangle((x + 1.3, 1.0), 0.6, 1.08, color=TEAL))
    ax.text(x + 0.7, 3.4, "2.2x", ha="center", fontsize=11, fontweight="bold", color=NAVY)
    ax.text(x + 1.6, 2.28, "1.08x", ha="center", fontsize=11, fontweight="bold", color=TEAL)
    ax.text(x + 0.7, 0.75, "model", ha="center", fontsize=9, color=GREY)
    ax.text(x + 1.6, 0.75, "measured", ha="center", fontsize=9, color=GREY)
    ax.text(x + w / 2, 4.55, "3-hop gain", ha="center", fontsize=9.5, color=NAVY)
    x = 0.3 + 2 * (w + 0.12)
    ax.text(x + w / 2, 4.3, "+1 sent", ha="center", fontsize=12, color=NAVY)
    ax.text(x + w / 2, 3.7, "-1 acked", ha="center", fontsize=12, color=NAVY)
    ax.plot([x + 0.5, x + w - 0.5], [3.4, 3.4], color=NAVY, lw=1.5)
    ax.text(x + w / 2, 2.9, "= 0  \u2192  done", ha="center", fontsize=13, fontweight="bold", color=TEAL)
    ax.text(x + w / 2, 1.7, "No ledger, no\ncompletion: design it\nbefore the transport", ha="center", va="center", fontsize=10, color=NAVY, linespacing=1.4)
    x = 0.3 + 3 * (w + 0.12)
    ax.text(x + w / 2, 4.2, "chain rows", ha="center", fontsize=11, color=NAVY)
    ax.text(x + w / 2, 3.65, "=  or  FAIL", ha="center", fontsize=14, fontweight="bold", color=TEAL)
    ax.text(x + w / 2, 3.1, "hop-by-hop rows", ha="center", fontsize=11, color=NAVY)
    ax.text(x + w / 2, 1.9, "Catches what design\nreview does not:\n4 defects found", ha="center", va="center", fontsize=10, color=NAVY, linespacing=1.4)
    x = 0.3 + 4 * (w + 0.12)
    for i, t in enumerate(["locality", "vertex IDs only", "one box \u2260 a network"]):
        _box(ax, x + 0.2, 4.1 - i * 0.6, w - 0.4, 0.45, "#E8EEF5", NAVY, 1, 0.03)
        ax.text(x + w / 2, 4.32 - i * 0.6, t, ha="center", va="center", fontsize=10, color=NAVY)
    ax.text(x + w / 2, 1.8, "Prevent confident,\nwrong answers", ha="center", va="center", fontsize=10, color=NAVY, linespacing=1.4)
    fig.savefig(IMG / "learnings.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_remaining():
    fig, ax = _fig()
    _box(ax, 0.3, 5.25, 12.7, 0.6, "#FBE9E7", RED, 2, 0.05)
    ax.text(6.65, 5.55, "Overall status: proposal NOT complete; conclusions provisional", ha="center", va="center", fontsize=13, fontweight="bold", color=RED)
    cols = [
        ("NOT VALIDATED", RED, [
            ("Real multi-host network", "one box only; repeat on real hosts"),
            ("Scale and shape", "> 20k vertices, skew, many coordinators"),
            ("Actor topology gates", "none built; needs 1- and 3-node gates"),
        ]),
        ("NOT BUILT", "#C77700", [
            ("Count-mode coalescing", "build and measure, or rule out"),
            ("HTTP/2 window knob", "1 MB hard-coded; recheck on real network"),
            ("Cross-hop adjacency dedup", ""),
            ("Hop-by-hop barrier fixes", "fuse hydrate, prefetch 2nd root; behind a flag"),
            ("Path shapes: *0.., LIMIT, ...", "build or rule out"),
        ]),
        ("NOT ANALYSED", NAVY, [
            ("Per-operator barrier ruling", "OPTIONAL MATCH, UNION, WITH, MERGE"),
            ("Result determinism, msg volume", "which results must be ordered"),
            ("Hollywood actor assessment", "deferred sub-assessment"),
        ]),
    ]
    for i, (h, c, items) in enumerate(cols):
        x = 0.3 + i * 4.3
        ax.add_patch(plt.Rectangle((x, 4.6), 4.1, 0.45, color=c))
        ax.text(x + 0.15, 4.82, h, fontsize=11, fontweight="bold", color="white", va="center")
        _box(ax, x, 0.35, 4.1, 4.25, "#FAFAFA", c, 1.5, 0.05)
        for j, (t, d) in enumerate(items):
            y = 4.2 - j * 0.78
            ax.add_patch(plt.Circle((x + 0.25, y), 0.09, fc="white", ec=c, lw=2))
            ax.text(x + 0.45, y + 0.05, t, fontsize=10, fontweight="bold", color=NAVY, va="center")
            if d:
                ax.text(x + 0.45, y - 0.26, d, fontsize=8.6, color=GREY, va="center")
    ax.text(0.3, 0.12, "Each open item has: what was not done, why deferred, and what closes it (see the analysis, Remaining Work).", fontsize=9, color=GREY, style="italic")
    fig.savefig(IMG / "remaining.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_qa():
    fig, ax = _fig()
    ax.text(0.5, 4.9, "Questions?", fontsize=44, fontweight="bold", color=NAVY)
    ax.text(0.5, 3.4, "github.com/spaceqraft/vitaledge", fontsize=13, color=NAVY)
    ax.text(0.5, 2.9, "docs/proposals/ActorConsideration.md\ndocs/proposals/ActorConsideration_Analysis.md", fontsize=10.5, color=GREY, va="top", linespacing=1.5)
    ax.text(7.0, 5.6, "Likely questions, and where the answer lives", fontsize=12, fontweight="bold", color=NAVY)
    qs = [("Why not Hollywood now?", "Deferred sub-assessment; the spike needed no actor library"),
          ("Why not remove the coordinator?", "It stays for control plane and semantic barriers"),
          ("What about real network numbers?", "Open: every number is one box with emulated RTT"),
          ("Is termination safe under loss?", "Ledger plus fault injection: fail, or equal the oracle (Part 4)")]
    for i, (q, a) in enumerate(qs):
        y = 4.55 - i * 1.15
        _box(ax, 7.0, y - 0.45, 6.0, 0.95, "#FAFAFA", NAVY, 1.5, 0.05)
        ax.text(7.2, y + 0.2, q, fontsize=11, fontweight="bold", color=NAVY, va="center")
        ax.text(7.2, y - 0.15, a, fontsize=9, color=GREY, va="center")
    fig.savefig(IMG / "qa.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


draw_hop()
draw_direct()
draw_ledger()
draw_same_query()
draw_ring()
draw_columnar()
draw_lifecycle()
draw_fixed()
draw_limits()
draw_planes()
draw_revision()
draw_demo1()
draw_barriers_rtt()
draw_locality()
draw_invariants()
draw_invariants_next()
draw_compare_impl()
draw_delta(False)
draw_delta(True)
draw_paths()
draw_faults()
draw_found()
draw_demo3()
draw_recommend()
draw_learnings()
draw_remaining()
draw_qa()
print("wrote", IMG)
