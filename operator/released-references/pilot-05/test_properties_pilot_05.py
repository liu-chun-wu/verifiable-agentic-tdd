"""Hidden property reference for PILOT-05 (operator only; never give to the implementation agent).

Specification: operator/specifications/pilot-03.md, version 1 (PILOT-03 v1), unchanged.
Rows: operator/references/pilot-05/pilot-05-properties.md (PROP-01 to PROP-03), decision D43.
Written from the specification only, before any PILOT-05 candidate existed.

Runs only in the evaluator environment (~/ngtdd-workspace/evaluator/.venv, D41) inside an evaluation
copy of a frozen candidate, via operator/evaluate-attempt.sh --properties.

Oracle model (specification "Definitions"): a name sent to the API is compared after the API's existing
input handling, which trims leading and trailing whitespace (Python str.strip, as Django REST Framework's
CharField does); comparison is case-sensitive; only the session user's tags count.

Input domain: a name is 1-30 characters of letters, marks, digits, punctuation, symbols, and inner spaces,
optionally padded with whitespace. Excluded: blank names and length limits (out of scope in the
specification) and control, surrogate, private-use, and unassigned characters, which the existing input
handling rejects or treats for reasons unrelated to duplicates.
"""
from hypothesis import HealthCheck, Phase, settings, strategies as st
from hypothesis import given
from hypothesis.extra.django import TestCase
from rest_framework.test import APIClient

from app01.models import Tag, User

# Fixed draws (derandomize), no example database, and no "explain" phase, so reruns print identical
# counterexamples and logs stay short (D41). differing_executors is suppressed because mutmut reruns the
# tests inside one process with new TestCase instances (T6); with database=None nothing is replayed.
SETTINGS = settings(derandomize=True, database=None, max_examples=50, deadline=None,
                    phases=[Phase.explicit, Phase.reuse, Phase.generate, Phase.target, Phase.shrink],
                    suppress_health_check=[HealthCheck.too_slow, HealthCheck.differing_executors])

CORE = st.text(
    alphabet=st.characters(categories=("L", "M", "N", "P", "S", "Zs")),
    min_size=1, max_size=30,
).filter(lambda s: s.strip() != "")
PAD = st.text(alphabet=st.sampled_from([" ", "\t", "\n", " ", "　"]), max_size=3)


def padded(core):
    return st.tuples(PAD, PAD).map(lambda p: p[0] + core + p[1])


def variant_of(name):
    """A name related to an existing one: exact copy, padded copy, or a case change."""
    return st.one_of(st.just(name), padded(name), st.just(name.swapcase()), padded(name.swapcase()))


def related_or_fresh(data, existing):
    """Draw a name that is often a (near) duplicate of one in `existing`, else a fresh padded name."""
    if existing and data.draw(st.booleans(), label="reuse"):
        base = data.draw(st.sampled_from(sorted(existing)), label="base")
        return data.draw(variant_of(base), label="name")
    return data.draw(CORE.flatmap(padded), label="name")


def key(sent):
    return sent.strip()


def make_user(label):
    return User.objects.create(username=f"prop-{label}", email=f"{label}@prop.test", password="secret123")


def client_for(user):
    c = APIClient()
    c.raise_request_exception = False
    s = c.session
    s["user_id"] = user.pk
    s.save()
    return c


def names_of(user):
    return sorted(Tag.objects.filter(user=user).values_list("name", flat=True))


def rejected(response):
    return response.status_code == 400 and "name" in response.json()


class TestPilot05Properties(TestCase):
    """Each Hypothesis example runs in its own transaction and is rolled back afterwards."""

    @SETTINGS
    @given(data=st.data())
    def test_prop_01_create_sequence_behaves_like_a_set(self, data):
        """PROP-01 (P3-R1, P3-R3): for any sequence of creates by one user, a create succeeds exactly
        when its trimmed name is not owned yet; a duplicate is rejected with a `name` key and creates
        nothing; the user's tags end as the set of accepted trimmed names."""
        owner = make_user("p01")
        api = client_for(owner)
        model = set()
        steps = data.draw(st.integers(min_value=1, max_value=8), label="steps")
        for _ in range(steps):
            sent = related_or_fresh(data, model)
            response = api.post("/api/tags/", {"name": sent}, format="json")
            if key(sent) in model:
                assert rejected(response), (sent, response.status_code, response.content)
            else:
                assert response.status_code == 201, (sent, response.status_code, response.content)
                model.add(key(sent))
            assert names_of(owner) == sorted(model)

    @SETTINGS
    @given(data=st.data())
    def test_prop_02_other_users_tags_never_conflict(self, data):
        """PROP-02 (P3-R3): another user's tags never make a name a duplicate, and a create by one user
        never changes another user's tags."""
        a, b = make_user("p02a"), make_user("p02b")
        a_names = set(data.draw(st.lists(CORE.map(str.strip), min_size=1, max_size=5), label="a_names"))
        b_names = set(data.draw(st.lists(CORE.map(str.strip), max_size=3), label="b_names"))
        for n in a_names:
            Tag.objects.create(user=a, name=n)
        for n in b_names:
            Tag.objects.create(user=b, name=n)
        before_a = names_of(a)
        api_b = client_for(b)
        steps = data.draw(st.integers(min_value=1, max_value=5), label="steps")
        for _ in range(steps):
            sent = related_or_fresh(data, a_names | b_names)
            response = api_b.post("/api/tags/", {"name": sent}, format="json")
            if key(sent) in b_names:
                assert rejected(response), (sent, response.status_code, response.content)
            else:
                assert response.status_code == 201, (sent, response.status_code, response.content)
                b_names.add(key(sent))
            assert names_of(a) == before_a
            assert names_of(b) == sorted(b_names)

    @SETTINGS
    @given(data=st.data())
    def test_prop_03_rename_conflicts_only_with_other_owned_tags(self, data):
        """PROP-03 (P3-R2, P3-R3): renaming an owned tag with PUT or PATCH is rejected with a `name` key
        exactly when the trimmed new name equals another tag the user owns; otherwise it succeeds with
        200, including a rename to the tag's own name; the stored names always match the model."""
        owner, other = make_user("p03"), make_user("p03o")
        owned = data.draw(st.lists(CORE.map(str.strip), min_size=1, max_size=5, unique=True), label="owned")
        foreign = data.draw(st.lists(CORE.map(str.strip), max_size=3), label="foreign")
        tags = {Tag.objects.create(user=owner, name=n).pk: n for n in owned}
        for n in set(foreign):
            Tag.objects.create(user=other, name=n)
        before_other = names_of(other)
        api = client_for(owner)
        steps = data.draw(st.integers(min_value=1, max_value=5), label="steps")
        for _ in range(steps):
            target = data.draw(st.sampled_from(sorted(tags.values())), label="target")
            pk = next(p for p, n in tags.items() if n == target)
            sent = related_or_fresh(data, set(tags.values()) | set(foreign))
            method = data.draw(st.sampled_from(["put", "patch"]), label="method")
            response = getattr(api, method)(f"/api/tags/{pk}/", {"name": sent}, format="json")
            others = {n for p, n in tags.items() if p != pk}
            if key(sent) in others:
                assert rejected(response), (method, sent, response.status_code, response.content)
            else:
                assert response.status_code == 200, (method, sent, response.status_code, response.content)
                tags[pk] = key(sent)
            assert {t.pk: t.name for t in Tag.objects.filter(user=owner)} == tags
            assert names_of(other) == before_other
