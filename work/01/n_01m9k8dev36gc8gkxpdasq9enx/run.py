"""Compare distinct agreements and their signed payments using only the mounted evidence."""

import csv
import hashlib
import itertools
import json
from collections import defaultdict
from datetime import date
from decimal import Decimal as D
from math import comb
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from xml.sax.saxutils import escape

OUT = Path("/out")
START = "2017-07-01"
M = 1_000_000
PRIME = "Prime Contractor"
PARENT = "n_01m9k5j4rjj41mh42rx2gkxqx0"


def inputs():
    lock = json.loads(Path("inputs.lock").read_text())
    manifest = json.loads(Path("/inputs/manifest.json").read_text())
    expected = {v["canonicalId"]: v for v in lock}
    with Path("sources.tsv").open() as f:
        roles = {v["origin"]: v for v in csv.DictReader(f, delimiter="\t")}
    assert len(expected) == len(manifest) == len(roles)
    out = {}
    for item in manifest:
        url = item["canonicalId"]
        digest = item["sha256"]
        assert expected[url]["sha256"] == roles[url]["sha256"] == digest
        raw = (Path("/inputs") / digest).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest
        rows = json.loads(raw)
        if item["archiveId"] == "r2":
            assert url == digest and item["sourceNodeId"] == PARENT
        else:
            args = parse_qs(urlsplit(url).query)
            if "$limit" in args:
                assert len(rows) < int(args["$limit"][0])
        out[roles[url]["role"]] = rows
    return out


def by(rows, field):
    result = defaultdict(list)
    for row in rows:
        result[row.get(field)].append(row)
    return result


def nonblank(rows, field):
    return {row[field] for row in rows if row.get(field)}


def sumd(rows, field):
    return sum((D(row[field]) for row in rows), D(0))


def money(x):
    return format(x, ".2f") if x == x.quantize(D(".01")) else format(x.normalize(), "f")


def csvfile(name, rows):
    with (OUT / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def band_summary(rows, field):
    vals = [r[field] for r in rows if r[field] is not None]
    return {
        "below": sum(9 * M <= v < 10 * M for v in vals),
        "above_including_endpoints": sum(10 * M <= v <= 11 * M for v in vals),
        "exactly_9m": vals.count(9 * M),
        "exactly_10m": vals.count(10 * M),
        "exactly_11m": vals.count(11 * M),
        "within_100k_below": sum(9_900_000 <= v < 10 * M for v in vals),
        "within_100k_above": sum(10 * M <= v < 10_100_000 for v in vals),
        "within_10k_below": sum(9_990_000 <= v < 10 * M for v in vals),
        "within_10k_above": sum(10 * M <= v < 10_010_000 for v in vals),
    }


def city(data):
    labels = {r["supplier_key"]: r["prime_contractor"] for r in data["names"]}
    groups = by(data["universe"], "contract_no")
    paid = {}
    queried = []
    with Path("sources.tsv").open() as f:
        for item in csv.DictReader(f, delimiter="\t"):
            if item["role"].startswith("paid_batch"):
                where = parse_qs(urlsplit(item["origin"]).query)["$where"][0]
                ids = where.split(" in (")[1][:-1].replace("'", "").split(",")
                queried.extend(ids)
                for r in data[item["role"]]:
                    i = r["contract_number"]
                    assert i in ids and i not in paid
                    paid[i] = D(r["paid"])
    assert len(queried) == len(groups) and set(queried) == set(groups)
    team_lookup = {r["contract_no"]: D(r["team_award"]) for r in data["totalband"]}
    prime_lookup = {r["contract_no"]: D(r["agreed_amt"]) for r in data["primeband"]}
    records = []
    for i, g in sorted(groups.items()):
        rows = int(g[0]["team_rows"])
        team = D(g[0]["team_award"])
        assert all(D(s["team_award"]) == team and int(s["team_rows"]) == rows for s in g)
        if 9 * M <= team <= 11 * M:
            assert rows == len(g) and sumd(g, "agreed_amt") == team == team_lookup[i]
        prime = [r for r in g if r.get("project_team_constituent") == PRIME]
        # Only one in-band prime allocation per agreement in this snapshot.
        selected = [r for r in prime if 9 * M <= D(r["agreed_amt"]) <= 11 * M]
        assert len(selected) <= 1
        allocation = D(selected[0]["agreed_amt"]) if selected else None
        assert allocation == prime_lookup.get(i)

        depts, starts = nonblank(g, "department_code"), nonblank(g, "term_start_date")
        assert len(depts) == len(starts) == 1
        keyset = {r["supplier_key"] for r in (prime or g) if r.get("department_code")}
        assert len(keyset) == 1
        key = keyset.pop()
        records.append(
            {
                "id": i,
                "dept": depts.pop(),
                "supplier_key": key,
                "vendor": labels.get(key, ""),
                "start": starts.pop()[:10],
                "end": max(nonblank(g, "term_end_date"), default="")[:10],
                "team": team,
                "prime_band_allocation": allocation,
                "team_rows": rows,
                "paid": paid.get(i),
            }
        )
    assert {r["id"] for r in records if 9 * M <= r["team"] <= 11 * M} == set(team_lookup)
    modern = [r for r in records if r["start"] >= START]
    lower = [r for r in modern if 9 * M <= r["team"] < 10 * M]
    modern_prime = [
        r
        for r in modern
        if r["prime_band_allocation"] is not None and r["prime_band_allocation"] < 10 * M
    ]
    denominators = {r.get("dept", "(blank)"): int(r["contracts"]) for r in data["denom"]}
    departments = []
    clusters = defaultdict(list)
    for r in lower:
        clusters[r["dept"], r["supplier_key"]].append(r)
    for dept, total in sorted(denominators.items()):
        population = [r for r in modern if r["dept"] == dept]
        repeated = [g for (d, k), g in clusters.items() if dept == d and len(g) >= 2]
        bands = band_summary(population, "team")
        departments.append(
            {
                "department": dept,
                "register_contracts": total,
                "below": bands["below"],
                "above": bands["above_including_endpoints"],
                "repeat_suppliers": len(repeated),
                "contracts_in_repeat_groups": sum(map(len, repeated)),
            }
        )
    pairs = []
    for (dept, key), g in clusters.items():
        if len(g) < 2:
            continue
        observed = [r["paid"] for r in g if r["paid"] is not None]
        pairs.append(
            {
                "department": dept,
                "vendor": labels.get(key, ""),
                "ids": [r["id"] for r in g],
                "contracts": len(g),
                "within_10k": sum(r["team"] >= 9_990_000 for r in g),
                "paid": money(sum(observed, D(0))),
                "unmatched": len(g) - len(observed),
            }
        )
    pairs.sort(key=lambda r: (-r["contracts"], -D(r["paid"]), r["ids"]))
    placebo = {r["millions"]: int(r["contracts"]) for r in data["placebos"]}
    b = band_summary(modern, "team")
    assert (
        b["below"] == placebo["9"] and b["above_including_endpoints"] - b["exactly_11m"] == placebo["10"]
    )
    occupied = [r for r in departments if r["below"] + r["above"]]
    more = sum(r["below"] > r["above"] for r in occupied)
    fewer = sum(r["below"] < r["above"] for r in occupied)
    n = more + fewer
    # A descriptive sign-test reference, conditional on exchangeable department signs.
    sign_test = {
        "more_below": more,
        "more_above": fewer,
        "tied": len(occupied) - n,
        "null": "Each non-tied department independently favors either side with probability one half.",
        "two_sided_numerator": min(2**n, 2 * sum(comb(n, k) for k in range(min(more, fewer) + 1))),
        "two_sided_denominator": 2**n,
    }
    assert max(r["team"] for r in lower) <= 9_999_999
    csvfile("city_contracts.csv", records)
    return {
        "bands": b,
        "department_sign_test": sign_test,
        "all_terms": band_summary(records, "team"),
        "prime_modern": band_summary(modern, "prime_band_allocation"),
        "prime_all_terms": band_summary(records, "prime_band_allocation"),
        "single_team": band_summary([r for r in modern if r["team_rows"] == 1], "team"),
        "outside_library": band_summary([r for r in modern if r["dept"] != "LIB"], "team"),
        "placebo_half_open_by_lower_millions": placebo,
        "register_contracts": sum(denominators.values()),
        "departments": departments,
        "repeated_pairs": pairs,
        "repeated_pairs_paid_above_10m": sum(D(r["paid"]) > 10 * M for r in pairs),
        "below_without_linked_vouchers": sum(r["paid"] is None for r in lower),
        "prime_below_paid_above": [r["id"] for r in modern_prime if (r["paid"] or 0) > 10 * M],
        "team_below_paid_above": [r["id"] for r in lower if (r["paid"] or 0) > 10 * M],
    }, records


def library(data, records):
    peers = data["linkedpeers"]
    linked = {r["contract_no"]: r for r in peers}
    assert len(linked) == len(peers) and all(r["project_team_constituent"] == PRIME for r in peers)
    direct = {r["contract_no"] for r in data["peer"]}
    assert direct == {i for i, r in linked.items() if r["department_code"] == "LIB"}
    libpays = {r["contract_number"]: D(r["paid"]) for r in data["peerpay"] if r.get("contract_number")}
    assert set(linked) == direct | set(libpays)
    assert all(
        libpays.get(r["contract_number"]) == D(r["paid"])
        for r in data["peerpay"]
        if r.get("contract_number")
    )
    summary = []
    for i, r in sorted(linked.items()):
        summary.append(
            {
                "id": i,
                "awarding_department": r["department_code"],
                "vendor": r["prime_contractor"],
                "title": r["contract_title"],
                "start": r["term_start_date"][:10],
                "end": r["term_end_date"][:10],
                "award": r["agreed_amt"],
                "library_vouchers": money(libpays[i]) if i in libpays else None,
                "register_paid": r["pmt_amt"],
                "authority": r.get("purchasing_authority"),
            }
        )
    in_band = {r["contract_no"] for r in data["liball"] if 9 * M <= D(r["agreed_amt"]) < 10 * M}
    assert in_band == {
        r["id"] for r in summary if r["awarding_department"] == "LIB" and 9 * M <= D(r["award"]) < 10 * M
    }
    city_records = {r["id"]: r for r in records}
    for r in summary:
        if r["id"] in city_records:
            observed = city_records[r["id"]]
            assert observed["vendor"] == r["vendor"] and observed["team"] == D(r["award"])
            if observed["dept"] == "LIB" and r["library_vouchers"] is not None:
                assert observed["paid"] == D(r["library_vouchers"])
    parent = data["parent"]
    for license in parent["licenses"]:
        i = license["contract_no"]
        assert D(linked[i]["agreed_amt"]) == D(license["award"]) and libpays[i] == D(license["net_paid"])
    assert sum(libpays[r["contract_no"]] for r in parent["licenses"]) == D(parent["totals"]["net_paid"])
    assert any("9.118(b)" in r["contractdescription"] for r in parent["approval_context_examples"])
    mids = sorted(
        (r for r in summary if r["vendor"] == "MIDWEST TAPE LLC" and r["awarding_department"] == "LIB"),
        key=lambda r: r["start"],
    )
    po_by_id = by(data["midpos"], "contract_number")
    voucher_by_id = by(data["midlines"], "contract_number")
    for r in mids:
        i = r["id"]
        lines = voucher_by_id[i]
        pos = po_by_id[i]
        assert all(s["vendor"] == r["vendor"] and s["department_code"] == "LIB" for s in lines)
        assert all(
            s["sub_object"] == "Electronic Collection-LIB Only" and s["department_code"] == "LIB"
            for s in pos
        )
        assert (
            sumd(lines, "vouchers_paid")
            == sumd(pos, "vouchers_paid")
            == libpays[i]
            == D(linked[i]["pmt_amt"])
        )
        # Continuing payments on old orders can appear after a contract's recorded end.
        po_pay = by(lines, "purchase_order")
        po_summary = by(pos, "purchase_order")
        assert set(po_pay) == set(po_summary)
        for po, sub in po_pay.items():
            assert sumd(sub, "vouchers_paid") == sumd(po_summary[po], "vouchers_paid")
        open_po = sumd(pos, "encumbrance_balance")
        assert open_po == D(linked[i]["consumed_amt"])
        assert libpays[i] + open_po + D(linked[i]["remaining_amt"]) == D(r["award"])
        dates = [s["data_as_of"][:10] for s in lines if D(s["vouchers_paid"]) > 0]
        r.update(
            lines=len(lines),
            distinct_vouchers=len(by(lines, "voucher")),
            pos=len(po_pay),
            open_po=money(open_po),
            negative=sum(D(s["vouchers_paid"]) < 0 for s in lines),
            zero=sum(D(s["vouchers_paid"]) == 0 for s in lines),
            first_positive_update=min(dates),
            last_positive_update=max(dates),
            pending=money(sumd(lines, "vouchers_pending")),
            pending_retainage=money(sumd(lines, "vouchers_pending_retainage")),
        )
    handoffs = []
    for a, b in itertools.pairwise(mids):
        datediff = (date.fromisoformat(b["start"]) - date.fromisoformat(a["end"])).days
        left = {r["purchase_order"] for r in po_by_id[a["id"]]}
        right = {r["purchase_order"] for r in po_by_id[b["id"]]}
        handoffs.append(
            {
                "older": a["id"],
                "newer": b["id"],
                "overlap_days": max(1 - datediff, 0),
                "gap_days": max(datediff - 1, 0),
                "shared_orders": sorted(left & right),
            }
        )
    csvfile("midwest_vouchers.csv", data["midlines"])
    csvfile("midwest_orders.csv", data["midpos"])
    return {
        "agreements": summary,
        "library_prime_rows": len(data["liball"]),
        "modern_library_prime_rows": sum(
            r.get("term_start_date", "")[:10] >= START for r in data["liball"]
        ),
        "modern_midwest_paid": money(sum(D(r["library_vouchers"]) for r in mids if r["start"] >= START)),
        "midwest_handoffs": handoffs,
        "unlinked_peer_payments": [r for r in data["peerpay"] if "contract_number" not in r],
        "parent_four_paid": parent["totals"]["net_paid"],
        "parent_handoff_days": [r["inclusive_days"] for r in parent["term_overlaps"]],
    }


def checks(data, records, screen):
    indexed = {r["id"]: r for r in records}
    cases = []
    for c in data["casecontracts"]:
        i = c["contract_no"]
        r = indexed[i]
        lines = [s for s in data["casepay"] if s["contract_number"] == i]
        assert {s["vendor"] for s in lines} == {c["prime_contractor"]}
        assert (
            sumd(lines, "paid") == r["paid"] and r["team_rows"] == 1 and D(c["agreed_amt"]) == r["team"]
        )
        po = by([p for p in data["casepos"] if p["contract_number"] == i], "purchase_order")
        v = by([p for p in data["casebyPO"] if p["contract_number"] == i], "purchase_order")
        po_total = sum((sumd(rows, "paid") for rows in po.values()), D(0))
        assert sum((sumd(rows, "paid") for rows in v.values()), D(0)) == r["paid"]
        assert po_total == D(next(p["paid"] for p in data["poextras"] if p["contract_number"] == i))
        differences = [
            {"po": k, "po_paid": money(sumd(po[k], "paid")), "voucher_paid": money(sumd(v[k], "paid"))}
            for k in sorted(po.keys() | v.keys())
            if sumd(po[k], "paid") != sumd(v[k], "paid")
        ]
        cases.append(
            dict(
                **c,
                voucher_paid=money(r["paid"]),
                po_paid=money(po_total),
                differing_orders=differences,
                paying_departments=sorted({s["department_code"] for s in lines}),
            )
        )
    assert {r["contract_no"] for r in cases} == set(screen["team_below_paid_above"])
    sites = data["ecs_sites"]
    assert len({r["contract_title"] for r in sites}) == len(sites) and all(
        indexed[r["contract_no"]]["team"] == D(r["agreed_amt"]) for r in sites
    )
    return {
        "individual_cases": cases,
        "distinct_sites": sites,
        "ethics_current_matches": len(data["context"]),
        "midwest_paper_matches": int(data["midpaper"][0]["matches"]),
        "historical_filings": data["histlinks"],
        "separate_housing_filings": data["ecsforms"],
    }


def chart(screen):
    groups = sorted(screen["departments"], key=lambda r: -r["contracts_in_repeat_groups"])[:5]
    width, height = 690, 90 + len(groups) * 47
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img"><title>Departments with the most repeat awards below $10 million</title><rect width="100%" height="100%" fill="#fff"/>',
        '<g font-family="sans-serif" fill="#172b39"><text x="16" y="27" font-size="20">Repeated awards from $9 million to below $10 million</text>',
        '<text x="16" y="52" font-size="13">Contracts in groups with the same awarding department and supplier, terms starting July 2017 onward</text>',
    ]
    for n, g in enumerate(groups):
        y = 80 + n * 47
        count = g["contracts_in_repeat_groups"]
        w = 410 * count / groups[0]["contracts_in_repeat_groups"]
        svg.append(
            f'<text x="16" y="{y + 15}">{escape(g["department"])}</text><rect x="80" y="{y}" width="{w:.2f}" height="20" fill="#22665e"/><text x="{90 + w:.2f}" y="{y + 16}">{count} contracts</text>'
        )
    (OUT / "repeat_awards.svg").write_text("".join(svg) + "</g></svg>\n")


def main():
    data = inputs()
    screen, records = city(data)
    result = {
        "claimedState": "supported",
        "scope": "Distinct contract IDs, team allocations summed, modern term starts on or after 2017-07-01.",
        "city": screen,
        "library": library(data, records),
        "controls": checks(data, records, screen),
    }
    assert any("unutilized" in r["asset_description"] for r in data["coverage"])
    assert any(
        r["fieldname"] == "agreed_amt" and "portion" in r["column_description"] for r in data["dict"]
    )
    result["parent"] = {
        "id": PARENT,
        "result_sha256": "aeab126f98454e3beceef7caa0a2e212e020de639cb0a7604f46ac16fb89fb9f",
    }
    result["interpretation"] = (
        "Midwest Tape repeats the award amount with consecutive subscription terms. A legal determination requires the executed scopes, amendments and applicable Board authority."
    )
    chart(screen)
    (OUT / "result.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    main()
