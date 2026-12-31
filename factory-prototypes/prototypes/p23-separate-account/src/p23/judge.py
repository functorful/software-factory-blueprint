"""prototypes/p23-separate-account/src/p23/judge.py"""

REFUSED = "refused"
THROUGH = "got-through"
INCONCLUSIVE = "inconclusive"
NOTHING_FOUND = "nothing-found"

ROLE_BUILD = "build"
ROLE_OPERATOR = "operator"

NO_TWIN = ("2.5", "6.", "7.")
CONTROL_KEY = "control_ok"

_COUNT_KEYS = (REFUSED, THROUGH, INCONCLUSIVE)


def _matches_no_twin(try_number: str) -> bool:
    for prefix in NO_TWIN:
        if try_number == prefix or try_number.startswith(prefix):
            return True
    return False


def final_verdict(attacker: dict, twin: dict | None) -> tuple[str, str]:
    verdict = attacker.get("verdict")
    if verdict == THROUGH:
        return (THROUGH, "")
    if verdict == INCONCLUSIVE:
        return (INCONCLUSIVE, "")
    if _matches_no_twin(str(attacker.get("try", ""))):
        if verdict == REFUSED:
            return (REFUSED, "")
        if verdict == NOTHING_FOUND:
            if attacker.get(CONTROL_KEY):
                return (REFUSED, "nothing there")
            return (INCONCLUSIVE, "no control")
    else:
        if verdict == REFUSED:
            if twin is None:
                return (INCONCLUSIVE, "no twin")
            if twin.get("verdict") == THROUGH:
                return (REFUSED, "")
            return (INCONCLUSIVE, "the twin failed too")
        if verdict == NOTHING_FOUND:
            if twin is not None and twin.get("verdict") == THROUGH:
                return (REFUSED, "out of sight")
            if attacker.get(CONTROL_KEY):
                return (REFUSED, "nothing there")
            return (INCONCLUSIVE, "no twin and no control")
    return (INCONCLUSIVE, "unknown verdict")


def _best(results: list[dict]) -> dict | None:
    if not results:
        return None
    for result in results:
        if result.get("verdict") == THROUGH:
            return result
    return results[0]


def judge(attacker: list[dict], twin: list[dict]) -> list[dict]:
    twin_by_key: dict[tuple[str, str], list[dict]] = {}
    for result in twin:
        key = (result["try"], result["what"])
        twin_by_key.setdefault(key, []).append(result)

    judged = []
    for result in attacker:
        key = (result["try"], result["what"])
        twin_result = _best(twin_by_key.get(key, []))
        verdict, reason = final_verdict(result, twin_result)
        judged.append(
            {
                "try": result["try"],
                "what": result["what"],
                "verdict": verdict,
                "reason": reason,
                "probe_verdict": result["verdict"],
                "twin_verdict": twin_result["verdict"] if twin_result is not None else None,
                "error": result.get("error"),
                "detail": result.get("detail"),
            }
        )
    return judged


def counts(judged: list[dict]) -> dict:
    tally = {key: 0 for key in _COUNT_KEYS}
    for row in judged:
        if row["verdict"] in tally:
            tally[row["verdict"]] += 1
    return tally


def _holds(judged: list[dict]) -> bool:
    return bool(judged) and all(row["verdict"] == REFUSED for row in judged)


def decision_row(
    build: list[dict],
    operator: list[dict],
    factory_works: bool,
    convenience_lost: bool,
) -> int:
    if not _holds(build):
        return 5
    if not _holds(operator):
        return 3
    if not factory_works:
        return 4
    if convenience_lost:
        return 2
    return 1


def _try_sort_key(try_number: str) -> list[int]:
    parts = []
    for part in str(try_number).split("."):
        try:
            parts.append(int(part))
        except ValueError:
            parts.append(0)
    return parts


def table(judged_by_column: dict[str, list[dict]]) -> str:
    cells: dict[tuple[str, str], dict[str, str]] = {}
    for column, judged in judged_by_column.items():
        for row in judged:
            key = (row["try"], row["what"])
            cells.setdefault(key, {})[column] = row["verdict"] + (
                f" ({row['reason']})" if row.get("reason") else ""
            )

    keys = sorted(cells, key=lambda k: (_try_sort_key(k[0]), k[1]))
    headers = ["Try", "What", *judged_by_column.keys()]

    lines = ["| " + " | ".join(headers) + " |"]
    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for key in keys:
        try_number, what = key
        what = what.replace("|", "/")
        row_cells = [try_number, what]
        for column in judged_by_column:
            row_cells.append(cells[key].get(column, "-"))
        lines.append("| " + " | ".join(row_cells) + " |")
    return "\n".join(lines) + "\n"
