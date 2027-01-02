"""Build the website from the saved results: docs/index.html (3D) and docs/simple.html (plain).

The 3D part is written in site/*.js. After changing it, run `npm install` once and then
`npm run build` inside site/, which makes docs/scene.js.

    python make_site.py                  rebuild the page
    python make_site.py --new-example    also recompute the example at the top (a few seconds)
"""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from checkup.model import histories
from checkup.planner import full_screen
from checkup.report import read
from qrouter.report import by_case, load

HERE = Path(__file__).parent
DOCS = HERE / "docs"
REPO = "https://github.com/pardhucode9-cmyk/noise-aware-qubit-router"
PAGES = ("index.html", "simple.html")
EXAMPLE = ("qft4 on brisbane", 3)  # the largest gain among the 270 real-chip cases


def compute_example():
    from qrouter.circuits import make_circuit
    from qrouter.compare import compare
    from qrouter.ibm_chips import patch

    setting, case = EXAMPLE
    row = next(r for r in load(HERE / "results-real" / "results.csv") if (r["setting"], r["case"]) == (setting, case))
    chip, qubits = patch(row["machine"], row["chip_qubits"], int(row["chip_seed"]))
    circuit = make_circuit(row["family"], row["circuit_qubits"], int(row["circuit_seed"]))
    out = {"qubits": qubits, "errors": [[a, b, e] for (a, b), e in sorted(chip.errors.items())], "routes": {}}
    for routed, m in compare(circuit, chip, 10, seed=case):
        use = Counter()
        for item in routed.circuit.data:
            if len(item.qubits) == 2:
                pair = tuple(sorted(routed.circuit.find_bit(q).index for q in item.qubits))
                use[pair] += 3 if item.operation.name == "swap" else 1
        out["routes"][routed.router] = {"swaps": m["swaps"], "fidelity": m["fidelity"],
                                        "cnots": [[a, b, n] for (a, b), n in sorted(use.items())]}
    return out


def walk(example):
    """Qubits of the example in order along the line they form."""
    near = {}
    for a, b, _ in example["errors"]:
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    order = [next(q for q in sorted(near, reverse=True) if len(near[q]) == 1)]
    while len(order) < len(near):
        order.append(next(q for q in near[order[-1]] if q not in order))
    return order


def route_svg(example, router, color, small=False):
    """The line of qubits. The small version is for phones: shorter steps, numbers without words."""
    order = walk(example)
    errors = {(a, b): e for a, b, e in example["errors"]}
    use = {(a, b): n for a, b, n in example["routes"][router]["cnots"]}
    step, x0, y = (62, 18, 46) if small else (116, 34, 46)
    parts = []
    for i, (a, b) in enumerate(zip(order, order[1:])):
        pair = (min(a, b), max(a, b))
        n, e, x = use.get(pair, 0), errors[pair], x0 + i * step
        bad = " bad" if e > 0.05 else ""
        if n:
            parts.append(f'<line x1="{x}" x2="{x + step}" y1="{y}" y2="{y}" stroke="var({color})" stroke-width="{2 + 1.4 * n:.1f}"/>')
        else:
            parts.append(f'<line class="idle" x1="{x}" x2="{x + step}" y1="{y}" y2="{y}"/>')
        parts.append(f'<text class="use" x="{x + step / 2}" y="{y - 17}">{(n or "") if small else f"{n} CNOTs" if n else "unused"}</text>')
        parts.append(f'<text class="err{bad}" x="{x + step / 2}" y="{y + 32}">{100 * e:.1f}%{"" if small else " error"}</text>')
    for i, q in enumerate(order):
        parts.append(f'<circle cx="{x0 + i * step}" cy="{y}" r="15"/><text class="q" x="{x0 + i * step}" y="{y + 4}">{example["qubits"][q]}</text>')
    label = "; ".join(f"connection {example['qubits'][a]}-{example['qubits'][b]}: {n} CNOTs" for (a, b), n in use.items())
    return f'<svg class="{"phone" if small else "wide"}" viewBox="0 0 {2 * x0 + 5 * step} 88" role="img" aria-label="{label}">{"".join(parts)}</svg>'


def gains(rows, only=None):
    return [c["cpsat-noise"]["fidelity"] - c["cpsat-swaps"]["fidelity"]
            for s, cases in by_case(rows).items() for c in cases if only is None or c["greedy"]["mode"] == only]


def histogram(values, top):
    """Bars 0.02 wide. The bar at 0 holds every case that changed by less than 0.01."""
    bins = Counter(round(v / 0.02) for v in values)
    first, last, w, h, left = -3, 24, 16, 190, 34
    parts = []
    for tick in range(0, top + 1, 50):
        y = h - h * tick / top
        parts.append(f'<line class="grid" x1="{left}" x2="{left + (last - first + 1) * w}" y1="{y + 8}" y2="{y + 8}"/>'
                     f'<text class="tick" x="{left - 6}" y="{y + 12}" text-anchor="end">{tick}</text>')
    for b in range(first, last + 1):
        n, x = bins.get(b, 0), left + (b - first) * w
        if n:
            tall = max(1.5, h * n / top)
            name = "less than 0.01 either way" if b == 0 else f"about {0.02 * b:+.2f}"
            parts.append(f'<rect class="bar" x="{x + 1}" y="{h + 8 - tall:.1f}" width="{w - 2}" height="{tall:.1f}" rx="2"/>'
                         f'<rect class="hit" tabindex="0" x="{x}" y="8" width="{w}" height="{h}" data-tip="{n} case{"s" * (n != 1)}: change {name}"/>')
        if b % 5 == 0:
            parts.append(f'<text class="tick" x="{x + w / 2}" y="{h + 26}" text-anchor="middle">{"0" if b == 0 else f"{0.02 * b:+.1f}"}</text>')
    assert sum(bins[b] for b in range(first, last + 1)) == len(values)
    return f'<svg viewBox="0 0 {left + (last - first + 1) * w + 4} {h + 34}">{"".join(parts)}</svg>'


def build():
    example = json.loads((DOCS / "example.json").read_text(encoding="utf-8"))
    fewest, aware = (example["routes"][r] for r in ("cpsat-swaps", "cpsat-noise"))
    bad = max(example["errors"], key=lambda x: x[2])
    on_bad = {r: {(a, b): n for a, b, n in example["routes"][r]["cnots"]}.get((bad[0], bad[1]), 0) for r in ("cpsat-swaps", "cpsat-noise")}

    made_rows, real_rows = load(HERE / "results" / "results.csv"), load(HERE / "results-real" / "results.csv")
    made, real = gains(made_rows, "whole"), gains(real_rows)
    flat = lambda v: sum(abs(x) < 0.01 for x in v)
    proven = [c for cases in by_case(made_rows).values() for c in cases if c["greedy"]["mode"] == "whole"
              and c["cpsat-swaps"]["global_optimal"] and c["cpsat-noise"]["status"] == "OPTIMAL"]
    won = sum(c["cpsat-noise"]["fidelity"] - c["cpsat-swaps"]["fidelity"] > 0.001 for c in proven)
    same = sum(c["cpsat-noise"]["swaps"] == c["cpsat-swaps"]["swaps"] for c in proven)
    real_cases = [c for cases in by_case(real_rows).values() for c in cases]
    gain = lambda c: c["cpsat-noise"]["fidelity"] - c["cpsat-swaps"]["fidelity"]
    worst = [gain(c) for c in real_cases if float(c["greedy"]["highest_error"]) > 0.05]
    fine = [gain(c) for c in real_cases if float(c["greedy"]["highest_error"]) <= 0.05]
    mean = lambda v: sum(v) / len(v)

    routing = read(HERE / "results-checkup" / "routing.csv")
    bars = [("Nothing, just the fewest SWAPs", "fewest SWAPs", "--blue"), ("Old error data", "old data only", "--quiet"),
            ("A check-up of 160 test runs", "check-up, 160 shots, with reference batch", "--orange"),
            ("The exact error rates", "perfect knowledge", "--quiet")]
    checkup = "".join(
        f'<div class="row"><span>{name}</span><span class="track"><i style="width:{100 * v:.1f}%;background:var({c})"></i></span><b>{v:.2f}</b></div>'
        for name, key, c in bars for v in [mean([float(r[key]) for r in routing])])

    top = 250
    facts = {
        "REPO": REPO, "FEWEST": f"{fewest['fidelity']:.2f}", "AWARE": f"{aware['fidelity']:.2f}", "SWAPS": fewest["swaps"],
        "ON_BAD": on_bad["cpsat-swaps"], "WORST": f"{100 * bad[2]:.1f}", "PROVEN": len(proven), "WON": won,
        "MADE": len(made), "FLAT_MADE": flat(made), "REAL": len(real), "FLAT_REAL": flat(real), "WITH_BAD": len(worst),
        "GAIN_BAD": f"{mean(worst):+.3f}", "GAIN_FINE": f"{mean(fine):+.3f}", "ROUTING": len(routing),
        "HIST_MADE": histogram(made, top), "HIST_REAL": histogram(real, top),
        "CHECKUP": checkup.replace("var(--quiet)", "#5d6a7c").replace("var(--orange)", "var(--gold)"),
    }
    assert fewest["swaps"] == aware["swaps"] and not on_bad["cpsat-noise"]  # the page says so
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Noise-aware qubit router</title>
<meta name="description" content="Does using the fewest SWAPs give the most reliable quantum circuit? A simulation study with Qiskit and CP-SAT.">
<meta property="og:title" content="Noise-aware qubit router">
<meta property="og:description" content="Does using the fewest SWAPs give the most reliable quantum circuit?">
<meta property="og:image" content="https://pardhucode9-cmyk.github.io/noise-aware-qubit-router/preview.png">
<meta name="twitter:card" content="summary_large_image">
<style>
:root{{color-scheme:light dark;--bg:#fff;--ink:#16191d;--soft:#5b636e;--line:#dfe3e8;--panel:#f3f6f9;--blue:#257de0;--orange:#f47230;--quiet:#9aa4b0;--bad:#c42b2b}}
@media(prefers-color-scheme:dark){{:root{{--bg:#14171b;--ink:#eceff3;--soft:#a3acb7;--line:#2e343c;--panel:#1c2026;--blue:#338ced;--orange:#e76624;--quiet:#717b88;--bad:#ff7b72}}}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}}
main,header,footer{{max-width:1000px;margin:0 auto;padding:0 24px}}
header{{padding-top:64px}}
h1{{font-size:clamp(2rem,5.2vw,3.3rem);line-height:1.08;letter-spacing:-.025em;font-weight:680;margin:0 0 20px;max-width:17ch;text-wrap:balance}}
h2{{font-size:1.55rem;line-height:1.2;letter-spacing:-.015em;margin:0 0 12px;text-wrap:balance}}
h3{{font-size:1rem;margin:0 0 2px}}
p{{margin:0 0 16px;max-width:66ch}}
.lead{{font-size:1.16rem;color:var(--soft)}}
a{{color:inherit;text-decoration-color:var(--blue);text-decoration-thickness:2px;text-underline-offset:4px}}
a:hover{{color:var(--blue)}}
:focus-visible{{outline:3px solid var(--blue);outline-offset:2px}}
section{{padding:64px 0 0}}
svg{{display:block;width:100%;height:auto;overflow:visible}}
.soft{{color:var(--soft)}} .small{{font-size:.9rem}}
.routes{{background:var(--panel);border-radius:14px;padding:28px 28px 20px;margin-top:36px}}
.route{{display:grid;grid-template-columns:1fr 132px;gap:28px;align-items:center;padding:10px 0}}
.route h3{{grid-column:1/-1;margin:0}}
.route h3 span{{font-weight:400;color:var(--soft)}}
.score b{{display:block;font-size:2.5rem;line-height:1;letter-spacing:-.03em;font-variant-numeric:tabular-nums}}
.score{{font-size:.88rem;color:var(--soft)}} .score b{{color:var(--ink)}}
.phone,.keys{{display:none}}
.routes circle{{fill:var(--bg);stroke:var(--ink);stroke-width:1.5}}
.routes text{{font-size:12.5px;text-anchor:middle;fill:var(--soft)}} .routes .q{{fill:var(--ink);font-size:12px}} .routes .use{{fill:var(--ink)}}
.routes .bad{{fill:var(--bad);font-weight:700}} .idle{{stroke:var(--quiet);stroke-width:1.5;stroke-dasharray:3 5}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:40px;margin-top:28px}}
.grid{{stroke:var(--line)}} .tick{{font-size:11.5px;fill:var(--soft)}} .bar{{fill:var(--orange)}} .hit{{fill:transparent;outline-offset:-2px}}
.hit:hover{{fill:var(--ink);fill-opacity:.07}}
.row{{display:grid;grid-template-columns:250px 1fr 48px;gap:16px;align-items:center;padding:7px 0}}
.row b{{font-variant-numeric:tabular-nums}} .track{{display:block}} .track i{{display:block;height:18px;border-radius:0 4px 4px 0}}
ul{{margin:0;padding-left:20px;max-width:66ch}} li{{margin:6px 0}}
footer{{padding-top:64px;padding-bottom:72px}} .links{{display:flex;flex-wrap:wrap;gap:12px 28px;font-weight:600;margin-bottom:20px}}
#tip{{position:fixed;pointer-events:none;background:var(--ink);color:var(--bg);font-size:.85rem;padding:5px 10px;border-radius:6px;opacity:0;max-width:260px}}
@media(max-width:720px){{.wide{{display:none}}.phone{{display:block}}.keys{{display:inline}}header{{padding-top:40px}}section{{padding-top:48px}}.routes{{padding:20px 16px}}.route{{grid-template-columns:minmax(0,1fr);gap:12px}}.two{{grid-template-columns:minmax(0,1fr)}}.row{{grid-template-columns:1fr 44px;gap:2px 12px}}.row .track{{grid-row:2}}.row b{{grid-row:2}}.row span:first-child{{grid-column:1/-1}}}}
</style>
</head>
<body>
<header>
<h1>The fewest SWAPs isn't always the safest route</h1>
<p class="lead">On many quantum chips, only connected qubits can run a gate together. Compilers add SWAPs to bring qubits next to each other, and usually try to add as few as possible. This project asks whether that also gives the most reliable result.</p>
<div class="links"><a href="{REPO}">See the code on GitHub</a><a href="./">Open the 3D version</a></div>
</header>
<main>
<div class="routes">
<div class="route"><h3>Fewest SWAPs <span>uses {fewest['swaps']} SWAPs</span></h3><div>{route_svg(example, "cpsat-swaps", "--blue")}{route_svg(example, "cpsat-swaps", "--blue", small=True)}</div><div class="score"><b>{fewest['fidelity']:.2f}</b>fidelity</div></div>
<div class="route"><h3>Noise-aware <span>also uses {aware['swaps']} SWAPs</span></h3><div>{route_svg(example, "cpsat-noise", "--orange")}{route_svg(example, "cpsat-noise", "--orange", small=True)}</div><div class="score"><b>{aware['fidelity']:.2f}</b>fidelity</div></div>
<p class="small soft">The same program on the same six qubits of IBM's Brisbane chip, using IBM's measured error rates. Thicker lines carry more CNOT gates, and each SWAP counts as three. <span class="keys">The number above a line is its CNOTs, and the number below is its error rate. </span>One route sends {on_bad['cpsat-swaps']} CNOTs over a bad connection. The other {"avoids it" if not on_bad['cpsat-noise'] else f"sends {on_bad['cpsat-noise']}"}. This case has the largest gain in the study, so it is not typical. Fidelity is simulated, and 1 is perfect.</p>
</div>

<section>
<h2>Counting SWAPs is not enough</h2>
<p>Many routes tie for the fewest SWAPs, and they are not equally good. The noise-aware router picks the route whose gates are most likely to all succeed. On made-up chips, among {len(proven)} cases where both answers were proven optimal, it gave the better result in {won}. In {100 * same / len(proven):.0f}% of them it used the same number of SWAPs.</p>
</section>

<section>
<h2>Then real error rates changed the picture</h2>
<p>The made-up chips spread errors evenly. On real IBM chips most connections are similar and a few are terrible. There, {flat(real)} of {len(real)} cases changed by less than 0.01. The gain came mostly from the {len(worst)} cases that included a connection above 5% error: {mean(worst):+.3f} on average, against {mean(fine):+.3f} for the rest. That 5% line was chosen after seeing the results.</p>
<div class="two">
<div><h3>Made-up error rates</h3><p class="small soft">{len(made)} cases, {flat(made)} changed by less than 0.01</p>{histogram(made, top)}</div>
<div><h3>Real IBM error rates</h3><p class="small soft">{len(real)} cases, {flat(real)} changed by less than 0.01</p>{histogram(real, top)}</div>
</div>
<p class="small soft">Across: change in fidelity when switching from fewest SWAPs to noise-aware. Up: number of cases.</p>
</section>

<section>
<h2>So how do you find the bad connections?</h2>
<p>Error rates change over time, so old data can mislead. A prototype check-up tests every connection on a 127 or 156-qubit chip in four parallel batches, plus one batch that checks the measurements. In simulation, 160 test runs gave the router most of the benefit of knowing the exact error rates.</p>
<h3>Mean fidelity, by what the router knows</h3>
<div style="margin-top:10px">{checkup}</div>
<p class="small soft" style="margin-top:12px">{len(routing)} cases using IBM data from nine chips, each case chosen to include a bad connection.</p>
</section>

<section>
<h2>How the results were checked</h2>
<ul>
<li>Every routed circuit is compared with the original as a full matrix, so a router cannot quietly change the program.</li>
<li>The solver's best answers match a separate brute-force search on all 24 test cases.</li>
<li>Four routers run on identical cases, including Qiskit's SABRE. SABRE is hundreds of times faster, and it beat the noise-aware router on one group of larger circuits.</li>
<li>The numbers on this page are generated from the saved results.</li>
</ul>
</section>

<section>
<h2>What this does not show</h2>
<ul>
<li>Nothing has run on a real quantum computer yet. The code for that is ready and has been rehearsed offline.</li>
<li>Programs have 4 to 7 qubits, and only their CNOT gates have errors. Waiting errors and crosstalk are left out.</li>
<li>Noise-aware routing is a known research area. This is a study of it, not a new method.</li>
</ul>
</section>
</main>
<footer>
<div class="links"><a href="{REPO}">Code and full results</a><a href="{REPO}/blob/main/EXPLAIN.md">Explained in simple words</a><a href="{REPO}/blob/main/checkup/README.md">The chip check-up</a></div>
<p class="small soft">By pardhu, December 2026. Built with Python, Qiskit and OR-Tools CP-SAT.</p>
</footer>
<div id="tip" role="status"></div>
<script>
const tip=document.getElementById('tip');
document.querySelectorAll('.hit').forEach(el=>{{
  const show=()=>{{const r=el.getBoundingClientRect();tip.textContent=el.dataset.tip;tip.style.opacity=1;
    tip.style.left=Math.max(8,Math.min(innerWidth-tip.offsetWidth-8,r.left+r.width/2-tip.offsetWidth/2))+'px';tip.style.top=Math.max(8,r.top-38)+'px'}};
  const hide=()=>tip.style.opacity=0;
  el.addEventListener('pointerenter',show);el.addEventListener('focus',show);el.addEventListener('pointerleave',hide);el.addEventListener('blur',hide);
}});
addEventListener('scroll',()=>tip.style.opacity=0,{{passive:true}});
</script>
</body>
</html>
"""
    return fill(facts, example), page


def brisbane():
    """Real layout, bad connections and test batches of the chip shown in 3D."""
    chip = next(h for h in histories() if h.machine == "brisbane")
    places = []
    for row in range(13):  # long rows of qubits, joined by short rows of four
        long = range(14) if row == 0 else range(1, 15) if row == 12 else range(15)
        places += [[c, row] for c in (long if row % 2 == 0 else (0, 4, 8, 12) if row % 4 == 1 else (2, 6, 10, 14))]
    assert all(abs(places[a][0] - places[b][0]) + abs(places[a][1] - places[b][1]) == 1 for a, b in chip.links)
    return chip, {"pos": places, "links": chip.links, "bad": [i for i, x in enumerate(chip.bad) if x],
                  "batches": full_screen(chip.links)}


def fill(facts, example):
    chip, data = brisbane()
    script = (DOCS / "scene.js").read_bytes()
    facts |= {"LINKS": len(chip.links), "BAD": len(data["bad"]), "THRESHOLD": f"{100 * chip.threshold:.1f}",
              "BATCHES": {4: "four"}[len(data["batches"])], "VERSION": hashlib.sha256(script).hexdigest()[:10],
              "DATA": json.dumps(data | {"example": example}, separators=(",", ":"))}
    page = (HERE / "site" / "template.html").read_text(encoding="utf-8")
    for name, value in facts.items():
        page = page.replace("{{" + name + "}}", str(value))
    assert "{{" not in page, "a placeholder was not filled"
    return page


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--new-example", action="store_true")
    if parser.parse_args().new_example:
        (DOCS / "example.json").write_text(json.dumps(compute_example(), indent=1), encoding="utf-8")
    for name, page in zip(PAGES, build()):
        (DOCS / name).write_text(page, encoding="utf-8", newline="\n")
        print(f"Wrote {DOCS / name}")


if __name__ == "__main__":
    main()
