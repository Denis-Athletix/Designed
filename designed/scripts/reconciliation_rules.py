"""Shared checks for recorded cause identity and corrective changes."""

import re


SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
VISUAL_COMPETITION = "visual-competition"
FAILURE_ALIASES = {
    "competing-emphasis": VISUAL_COMPETITION,
    "competing-prominence": VISUAL_COMPETITION,
    "competing-visual-weight": VISUAL_COMPETITION,
    "equal-emphasis": VISUAL_COMPETITION,
    "equal-prominence": VISUAL_COMPETITION,
    "weak-visual-hierarchy": VISUAL_COMPETITION,
    "missing-units": "missing-unit",
    "unclear-link-affordance": "weak-link-affordance",
    "weak-link-signifier": "weak-link-affordance",
}
ROLE_ALIASES = {"cta": "action", "call-to-action": "action"}
GENERIC_ANCHORS = {"action", "button", "card", "control", "panel", "screen", "view"}
TASK_IMPACTS = ("primary", "secondary", "polish")
FIX_CHANGES = frozenset({"visual_hierarchy", "copy", "behavior", "content", "layout", "other"})
WORDS = re.compile(r"[a-z]+(?:'[a-z]+)?")
QUANTITY = re.compile(r"[$€£]?\d+(?:[.,]\d+)*(?:\s*(?:%|(?:px|ms|kg|gb)\b))?", re.I)
ANCHOR_STOPWORDS = frozenset("""
    a about after again all also an and are as at be because been before both but by can capture
    change clear could current currently do does each element even for from get give had has have here how i if in
    into is it its just may might more most much near next no new of on one only or other out over
    page same screen see screenshot should so some still such than that the their them then there
    these they this those through to too two up use user users using very view was were what when
    where which while who will with within without would you your visible visually
""".split())
CORRECTIONS = {
    "add": {"add", "display", "expose", "include", "provide", "show", "surface"},
    "remove": {"delete", "eliminate", "hide", "omit", "remove"},
    "increase": {"boost", "enlarge", "increase", "raise", "strengthen"},
    "decrease": {"decrease", "dim", "downplay", "reduce", "shrink", "soften", "tone"},
    "label": {"label", "relabel", "rename", "retitle", "reword"},
    "move": {"move", "place", "position", "relocate", "shift"},
    "group": {"align", "group", "pair"},
    "separate": {"differentiate", "distinguish", "separate", "split"},
    "enable": {"activate", "allow", "enable", "restore"},
    "disable": {"block", "disable", "prevent"},
    "replace": {"replace", "swap"},
}
CORRECTION_TYPES = {word: kind for kind, words in CORRECTIONS.items() for word in words}
TARGET_BOUNDARIES = frozenset("above after at before below beside by for from near over to under where with".split())
OPPOSITIONS = (
    ({"add"}, {"remove"}), ({"increase"}, {"decrease"}), ({"enable"}, {"disable"}),
    ({"left"}, {"right"}), ({"above", "upward"}, {"below", "downward"}),
    ({"before", "earlier"}, {"after", "later"}),
    ({"open", "expanded"}, {"closed", "collapsed"}),
    ({"selected"}, {"unselected"}),
)


def valid_identity(identity):
    def is_slug(value):
        return isinstance(value, str) and SLUG.fullmatch(value) is not None

    if not isinstance(identity, dict):
        return False
    roles = identity.get("elements")
    return (
        all(is_slug(identity.get(field)) for field in ("surface", "state", "failure"))
        and isinstance(roles, list) and bool(roles) and all(is_slug(role) for role in roles)
        and len(roles) == len(set(roles))
    )


def valid_fix_changes(changes):
    return isinstance(changes, list) and all(
        isinstance(change, str) and change in FIX_CHANGES for change in changes
    )


def failure_kind(identity):
    failure = identity["failure"]
    return FAILURE_ALIASES.get(failure, failure)


def label_parts(label):
    return tuple(label.split("-"))


def role_parts(role):
    for original, equivalent in ROLE_ALIASES.items():
        role = re.sub(rf"(?<![a-z0-9]){original}(?![a-z0-9])", equivalent, role)
    return label_parts(role)


def same_anchor(left, right):
    # Allow a more specific label to extend a shared, contiguous anchor.
    short, long = sorted((left, right), key=len)
    if len(short) == 1 and short[0] in GENERIC_ANCHORS:
        return left == right
    return any(long[start:start + len(short)] == short for start in range(len(long) - len(short) + 1))


def same_identity(left, right, shared_key=False):
    if (
        failure_kind(left) != failure_kind(right)
        or left["state"] != right["state"]
        or len(left["elements"]) != len(right["elements"])
    ):
        return False

    left_roles = {role_parts(role) for role in left["elements"]}
    right_roles = {role_parts(role) for role in right["elements"]}
    if left["surface"] != right["surface"]:
        return left_roles == right_roles and (
            shared_key or same_anchor(label_parts(left["surface"]), label_parts(right["surface"]))
        )
    if left_roles == right_roles:
        return True
    left_only = left_roles - right_roles
    right_only = right_roles - left_roles
    # Require an exact shared role before allowing a wording variation on its peer.
    return bool(left_roles & right_roles) and len(left_only) == len(right_only) == 1 and same_anchor(
        next(iter(left_only)), next(iter(right_only))
    )


def same_cause(left, right, *, same_capture=False):
    if left.get("evidence_basis") != right.get("evidence_basis"):
        return False
    left_key = left.get("merge_key")
    right_key = right.get("merge_key")
    shared_key = bool(left_key) and left_key == right_key
    if valid_identity(left.get("identity")) and valid_identity(right.get("identity")):
        if same_identity(left["identity"], right["identity"], shared_key):
            return True
    elif shared_key or (not (left_key or right_key) and literal_cause_match(left, right)):
        return True
    return same_capture and capture_paraphrase(left, right)


def literal_cause_match(left, right):
    def same_text(field):
        left_text, right_text = left.get(field), right.get(field)
        if not isinstance(left_text, str) or not isinstance(right_text, str):
            return False
        left_text = " ".join(left_text.split()).casefold()
        return bool(left_text) and left_text == " ".join(right_text.split()).casefold()

    return bool(same_text("condition") and same_text("cause"))


def anchor_words(value):
    return tuple(
        word[:-1] if len(word) > 4 and word.endswith("s") and not word.endswith("ss") else word
        for word in WORDS.findall(value.casefold().replace("’", "'"))
        if word not in ANCHOR_STOPWORDS and word not in CORRECTION_TYPES
    )


def correction_targets(value):
    targets = {}
    for clause in re.split(r"[,;.!?\n]", value.casefold()):
        words = WORDS.findall(clause)
        for index, word in enumerate(words):
            kind = CORRECTION_TYPES.get(word)
            if kind is None:
                continue
            phrase = []
            for following in words[index + 1:]:
                if following in CORRECTION_TYPES or following in TARGET_BOUNDARIES:
                    break
                phrase.append(following)
            anchors = anchor_words(" ".join(phrase))[:5]
            if anchors:
                targets.setdefault(kind, []).append(anchors)
    return targets


def conflicting_text(left, right):
    def quantities(text):
        return {re.sub(r"\s+", "", match) for match in QUANTITY.findall(text.casefold())}

    left_numbers, right_numbers = quantities(left), quantities(right)
    if left_numbers and right_numbers and left_numbers != right_numbers:
        return True

    def directions(text):
        words = WORDS.findall(text.casefold())
        return {CORRECTION_TYPES.get(word, word) for word in words}

    left_words, right_words = directions(left), directions(right)
    return any(
        (left_words - right_words) & one and (right_words - left_words) & other
        or (left_words - right_words) & other and (right_words - left_words) & one
        for one, other in OPPOSITIONS
    )


def capture_paraphrase(left, right):
    if not left.get("source") or not right.get("source") or left["source"] == right["source"]:
        return False
    evidence = [row.get("evidence") for row in (left, right)]
    fixes = [row.get("recommendation") for row in (left, right)]
    if not all(isinstance(value, str) and value.strip() for value in (*evidence, *fixes)):
        return False
    if conflicting_text(*evidence) or conflicting_text(*fixes):
        return False
    conditions = [row.get("condition") for row in (left, right)]
    if all(isinstance(condition, str) for condition in conditions) and conflicting_text(*conditions):
        return False

    first, second = map(anchor_words, evidence)
    shared = set(first) & set(second)
    shorter = min(len(set(first)), len(set(second)))
    if len(shared) < 3 or 2 * len(shared) < shorter:
        return False
    if len(shared) == 3 and not (set(zip(first, first[1:])) & set(zip(second, second[1:]))):
        return False

    first_targets, second_targets = map(correction_targets, fixes)
    for kind in first_targets.keys() & second_targets.keys():
        for first_target in first_targets[kind]:
            for second_target in second_targets[kind]:
                anchors = set(first_target) & set(second_target)
                if len(anchors) >= 2 and first_target[0] in anchors and second_target[0] in anchors and anchors & shared:
                    return True
    return False


def hierarchy_fix_needed(candidate):
    identity = candidate.get("identity")
    return valid_identity(identity) and failure_kind(identity) == VISUAL_COMPETITION


def has_hierarchy_fix(row):
    changes = row.get("fix_changes")
    return valid_fix_changes(changes) and "visual_hierarchy" in changes
