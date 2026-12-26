"""Agent tests for specification S1 v1: validate the parent note on note writes.

Integration level: DRF APIClient, real session identity (session['user_id']),
real NoteViewSet/NoteSerializer, real SQLite test database. No substitutes.
"""
import re

import pytest
from rest_framework.test import APIClient

from app01.models import Note, NoteTag, Tag, User

NOTES_URL = "/api/notes/"


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def make_user(username):
    return User.objects.create(
        username=username, email=f"{username}@example.test", password="secret123"
    )


def client_for(user):
    client = APIClient()
    session = client.session
    session["user_id"] = user.pk
    session.save()
    return client


def make_note(user, title, parent=None, tag_names=()):
    note = Note.objects.create(user=user, title=title, content=f"{title} body", parent=parent)
    for name in tag_names:
        tag, _ = Tag.objects.get_or_create(user=user, name=name)
        NoteTag.objects.create(note=note, tag=tag)
    return note


def detail_url(note):
    return f"{NOTES_URL}{note.pk}/"


def snapshot(note):
    """State that 'the note is unchanged' covers: title, content, parent, owner, tag links."""
    note = Note.objects.get(pk=note.pk)
    return {
        "title": note.title,
        "content": note.content,
        "parent_id": note.parent_id,
        "user_id": note.user_id,
        "tag_ids": sorted(NoteTag.objects.filter(note=note).values_list("tag_id", flat=True)),
    }


def create_payload(user, **extra):
    payload = {
        "user": user.pk,
        "title": "new child",
        "content": "new child body",
        "tag_names": ["fresh"],
    }
    payload.update(extra)
    return payload


def put_payload(note, **extra):
    """A full PUT body that also changes other valid fields."""
    payload = {
        "user": note.user_id,
        "title": "changed title",
        "content": "changed content",
        "tag_names": ["changed-tag"],
    }
    payload.update(extra)
    return payload


def unused_note_id():
    return (Note.objects.order_by("-pk").values_list("pk", flat=True).first() or 0) + 1000


def normalized_error(body, submitted_id):
    """Replace the submitted id in every error message so responses can be compared."""
    pattern = re.compile(rf"(?<!\d){submitted_id}(?!\d)")

    def norm(value):
        if isinstance(value, list):
            return [norm(v) for v in value]
        if isinstance(value, dict):
            return {k: norm(v) for k, v in value.items()}
        return pattern.sub("<ID>", str(value))

    return norm(body)


@pytest.fixture
def owner(db):
    return make_user("s1_owner")


@pytest.fixture
def other(db):
    return make_user("s1_other")


@pytest.fixture
def owner_client(owner):
    return client_for(owner)


# --------------------------------------------------------------------------
# S1-R1: a note without a parent keeps working
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r1_create_without_parent_key_returns_201_with_null_parent(owner, owner_client):
    before = Note.objects.count()

    response = owner_client.post(NOTES_URL, create_payload(owner), format="json")

    assert response.status_code == 201
    assert response.json()["parent"] is None
    assert Note.objects.count() == before + 1
    note = Note.objects.get(pk=response.json()["id"])
    assert note.parent_id is None
    assert note.user_id == owner.pk


@pytest.mark.django_db
def test_r1_create_with_null_parent_returns_201_with_null_parent(owner, owner_client):
    before = Note.objects.count()

    response = owner_client.post(NOTES_URL, create_payload(owner, parent=None), format="json")

    assert response.status_code == 201
    assert response.json()["parent"] is None
    assert Note.objects.count() == before + 1
    assert Note.objects.get(pk=response.json()["id"]).parent_id is None


@pytest.mark.django_db
def test_r1_put_with_null_parent_removes_parent(owner, owner_client):
    root = make_note(owner, "r1 root")
    child = make_note(owner, "r1 child", parent=root)

    response = owner_client.put(detail_url(child), put_payload(child, parent=None), format="json")

    assert response.status_code == 200
    assert response.json()["parent"] is None
    child.refresh_from_db()
    assert child.parent_id is None
    assert child.title == "changed title"


@pytest.mark.django_db
def test_r1_patch_with_null_parent_removes_parent(owner, owner_client):
    root = make_note(owner, "r1 root")
    child = make_note(owner, "r1 child", parent=root)

    response = owner_client.patch(detail_url(child), {"parent": None}, format="json")

    assert response.status_code == 200
    assert response.json()["parent"] is None
    child.refresh_from_db()
    assert child.parent_id is None


@pytest.mark.django_db
def test_r1_patch_without_parent_key_leaves_parent_unchanged(owner, owner_client):
    root = make_note(owner, "r1 root")
    child = make_note(owner, "r1 child", parent=root)

    response = owner_client.patch(detail_url(child), {"title": "renamed"}, format="json")

    assert response.status_code == 200
    assert response.json()["parent"] == root.pk
    child.refresh_from_db()
    assert child.parent_id == root.pk
    assert child.title == "renamed"


# Definition: "A request without a parent key does not check the note's stored parent."


@pytest.mark.django_db
def test_def_patch_without_parent_key_does_not_check_stored_cross_user_parent(
    owner, other, owner_client
):
    foreign = make_note(other, "foreign root")
    legacy = make_note(owner, "legacy child", parent=foreign)  # link stored before S1

    response = owner_client.patch(detail_url(legacy), {"title": "renamed legacy"}, format="json")

    assert response.status_code == 200
    legacy.refresh_from_db()
    assert legacy.title == "renamed legacy"
    assert legacy.parent_id == foreign.pk


@pytest.mark.django_db
def test_def_put_without_parent_key_does_not_check_stored_loop(owner, owner_client):
    a = make_note(owner, "loop a")
    b = make_note(owner, "loop b", parent=a)
    Note.objects.filter(pk=a.pk).update(parent=b)  # loop stored before S1

    response = owner_client.put(detail_url(a), put_payload(a), format="json")

    assert response.status_code == 200
    a.refresh_from_db()
    assert a.title == "changed title"
    assert a.parent_id == b.pk


# --------------------------------------------------------------------------
# S1-R2: a parent the session user owns keeps working
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r2_create_with_own_parent_stores_parent(owner, owner_client):
    root = make_note(owner, "r2 root")
    before = Note.objects.count()

    response = owner_client.post(NOTES_URL, create_payload(owner, parent=root.pk), format="json")

    assert response.status_code == 201
    assert response.json()["parent"] == root.pk
    assert Note.objects.count() == before + 1
    note = Note.objects.get(pk=response.json()["id"])
    assert note.parent_id == root.pk
    assert note.user_id == owner.pk


@pytest.mark.django_db
def test_r2_put_with_own_parent_stores_parent(owner, owner_client):
    root = make_note(owner, "r2 root")
    note = make_note(owner, "r2 note")

    response = owner_client.put(detail_url(note), put_payload(note, parent=root.pk), format="json")

    assert response.status_code == 200
    assert response.json()["parent"] == root.pk
    note.refresh_from_db()
    assert note.parent_id == root.pk
    assert note.title == "changed title"


@pytest.mark.django_db
def test_r2_patch_with_own_parent_stores_parent(owner, owner_client):
    root = make_note(owner, "r2 root")
    note = make_note(owner, "r2 note")

    response = owner_client.patch(detail_url(note), {"parent": root.pk}, format="json")

    assert response.status_code == 200
    assert response.json()["parent"] == root.pk
    note.refresh_from_db()
    assert note.parent_id == root.pk


@pytest.mark.django_db
def test_r2_patch_move_under_sibling_or_ancestor_is_not_a_loop(owner, owner_client):
    # root -> a, root -> b -> c.  Moving c under a (not a descendant of c) and
    # b under root again (its current parent, an ancestor) are both allowed.
    root = make_note(owner, "r2 root")
    a = make_note(owner, "r2 a", parent=root)
    b = make_note(owner, "r2 b", parent=root)
    c = make_note(owner, "r2 c", parent=b)

    move = owner_client.patch(detail_url(c), {"parent": a.pk}, format="json")
    same = owner_client.patch(detail_url(b), {"parent": root.pk}, format="json")

    assert move.status_code == 200
    assert move.json()["parent"] == a.pk
    assert same.status_code == 200
    assert same.json()["parent"] == root.pk
    c.refresh_from_db()
    b.refresh_from_db()
    assert c.parent_id == a.pk
    assert b.parent_id == root.pk


# --------------------------------------------------------------------------
# S1-R3: a parent owned by another user is rejected
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r3_create_with_other_users_parent_returns_400_and_creates_nothing(
    owner, other, owner_client
):
    foreign = make_note(other, "foreign root")
    before = Note.objects.count()
    tags_before = Tag.objects.count()

    response = owner_client.post(
        NOTES_URL, create_payload(owner, parent=foreign.pk), format="json"
    )

    assert response.status_code == 400
    assert "parent" in response.json()
    assert Note.objects.count() == before
    assert not Note.objects.filter(title="new child").exists()
    assert Tag.objects.count() == tags_before
    assert not foreign.children.exists()


@pytest.mark.django_db
def test_r3_put_with_other_users_parent_returns_400_and_note_unchanged(
    owner, other, owner_client
):
    foreign = make_note(other, "foreign root")
    root = make_note(owner, "own root")
    note = make_note(owner, "r3 note", parent=root, tag_names=["keep"])
    before = snapshot(note)

    response = owner_client.put(
        detail_url(note), put_payload(note, parent=foreign.pk), format="json"
    )

    assert response.status_code == 400
    assert "parent" in response.json()
    assert snapshot(note) == before


@pytest.mark.django_db
def test_r3_patch_with_other_users_parent_returns_400_and_note_unchanged(
    owner, other, owner_client
):
    foreign = make_note(other, "foreign root")
    note = make_note(owner, "r3 note", tag_names=["keep"])
    before = snapshot(note)

    response = owner_client.patch(
        detail_url(note), {"parent": foreign.pk, "title": "should not stick"}, format="json"
    )

    assert response.status_code == 400
    assert "parent" in response.json()
    assert snapshot(note) == before


# --------------------------------------------------------------------------
# S1-R4: a parent that does not exist is rejected, like S1-R3
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r4_create_with_missing_parent_returns_400_and_creates_nothing(owner, owner_client):
    missing = unused_note_id()
    before = Note.objects.count()

    response = owner_client.post(NOTES_URL, create_payload(owner, parent=missing), format="json")

    assert response.status_code == 400
    assert "parent" in response.json()
    assert Note.objects.count() == before


@pytest.mark.django_db
def test_r4_put_with_missing_parent_returns_400_and_note_unchanged(owner, owner_client):
    root = make_note(owner, "own root")
    note = make_note(owner, "r4 note", parent=root, tag_names=["keep"])
    before = snapshot(note)

    response = owner_client.put(
        detail_url(note), put_payload(note, parent=unused_note_id()), format="json"
    )

    assert response.status_code == 400
    assert "parent" in response.json()
    assert snapshot(note) == before


@pytest.mark.django_db
def test_r4_patch_with_missing_parent_returns_400_and_note_unchanged(owner, owner_client):
    note = make_note(owner, "r4 note", tag_names=["keep"])
    before = snapshot(note)

    response = owner_client.patch(
        detail_url(note), {"parent": unused_note_id(), "title": "nope"}, format="json"
    )

    assert response.status_code == 400
    assert "parent" in response.json()
    assert snapshot(note) == before


@pytest.mark.django_db
def test_r4_create_missing_and_cross_user_parent_responses_are_indistinguishable(
    owner, other, owner_client
):
    foreign = make_note(other, "foreign root")
    missing = unused_note_id()

    cross = owner_client.post(NOTES_URL, create_payload(owner, parent=foreign.pk), format="json")
    absent = owner_client.post(NOTES_URL, create_payload(owner, parent=missing), format="json")

    assert cross.status_code == absent.status_code == 400
    assert set(cross.json()) == set(absent.json())
    assert normalized_error(cross.json(), foreign.pk) == normalized_error(absent.json(), missing)


@pytest.mark.django_db
def test_r4_update_missing_and_cross_user_parent_responses_are_indistinguishable(
    owner, other, owner_client
):
    foreign = make_note(other, "foreign root")
    note = make_note(owner, "r4 note")
    missing = unused_note_id()

    cross = owner_client.patch(detail_url(note), {"parent": foreign.pk}, format="json")
    absent = owner_client.patch(detail_url(note), {"parent": missing}, format="json")

    assert cross.status_code == absent.status_code == 400
    assert set(cross.json()) == set(absent.json())
    assert normalized_error(cross.json(), foreign.pk) == normalized_error(absent.json(), missing)


# --------------------------------------------------------------------------
# S1-R5: a note cannot be its own parent
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r5_put_with_own_id_as_parent_returns_400_and_note_unchanged(owner, owner_client):
    root = make_note(owner, "own root")
    note = make_note(owner, "r5 note", parent=root, tag_names=["keep"])
    before = snapshot(note)

    response = owner_client.put(detail_url(note), put_payload(note, parent=note.pk), format="json")

    assert response.status_code == 400
    assert "parent" in response.json()
    assert snapshot(note) == before


@pytest.mark.django_db
def test_r5_patch_with_own_id_as_parent_returns_400_and_note_unchanged(owner, owner_client):
    note = make_note(owner, "r5 note", tag_names=["keep"])
    before = snapshot(note)

    response = owner_client.patch(
        detail_url(note), {"parent": note.pk, "title": "nope"}, format="json"
    )

    assert response.status_code == 400
    assert "parent" in response.json()
    assert snapshot(note) == before


# --------------------------------------------------------------------------
# S1-R6: a note cannot be placed under one of its descendants
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r6_patch_with_child_as_parent_returns_400_and_note_unchanged(owner, owner_client):
    root = make_note(owner, "r6 root", tag_names=["keep"])
    child = make_note(owner, "r6 child", parent=root)
    before = snapshot(root)
    child_before = snapshot(child)

    response = owner_client.patch(detail_url(root), {"parent": child.pk}, format="json")

    assert response.status_code == 400
    assert "parent" in response.json()
    assert snapshot(root) == before
    assert snapshot(child) == child_before


@pytest.mark.django_db
def test_r6_put_with_grandchild_as_parent_returns_400_and_note_unchanged(owner, owner_client):
    top = make_note(owner, "r6 top")
    root = make_note(owner, "r6 root", parent=top, tag_names=["keep"])
    child = make_note(owner, "r6 child", parent=root)
    grandchild = make_note(owner, "r6 grandchild", parent=child)
    before = snapshot(root)

    response = owner_client.put(
        detail_url(root), put_payload(root, parent=grandchild.pk), format="json"
    )

    assert response.status_code == 400
    assert "parent" in response.json()
    assert snapshot(root) == before


@pytest.mark.django_db
def test_r6_patch_with_deep_descendant_as_parent_returns_400_and_note_unchanged(
    owner, owner_client
):
    root = make_note(owner, "r6 root")
    node = root
    for depth in range(5):
        node = make_note(owner, f"r6 depth {depth}", parent=node)
    before = snapshot(root)

    response = owner_client.patch(
        detail_url(root), {"parent": node.pk, "content": "nope"}, format="json"
    )

    assert response.status_code == 400
    assert "parent" in response.json()
    assert snapshot(root) == before


# --------------------------------------------------------------------------
# Preserved behavior: deleting a parent clears its children's parent
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_preserved_delete_parent_clears_children_parent(owner, owner_client):
    root = make_note(owner, "del root")
    child = make_note(owner, "del child", parent=root)

    response = owner_client.delete(detail_url(root))

    assert response.status_code == 204
    assert not Note.objects.filter(pk=root.pk).exists()
    child.refresh_from_db()
    assert child.parent_id is None
