"""Agent tests for specification S3 v1: the owner of a note stays the session user.

Integration level: DRF APIClient, real session identity (session['user_id']),
real NoteViewSet/NoteSerializer, real SQLite test database. No substitutes.
"""
import pytest
from django.db.models import Max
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


def missing_user_id():
    """An id that matches no user."""
    return (User.objects.aggregate(m=Max("pk"))["m"] or 0) + 1000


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


def counts():
    """Rows that 'nothing is created' covers: notes, tags, note-tag links."""
    return (Note.objects.count(), Tag.objects.count(), NoteTag.objects.count())


def create_payload(user_id, **extra):
    payload = {
        "user": user_id,
        "title": "s3 new note",
        "content": "s3 new note body",
        "tag_names": ["s3-fresh-tag"],
    }
    payload.update(extra)
    return payload


def normalized_error(response, submitted_id):
    """The response with the submitted id masked, for indistinguishability checks."""
    body = response.json()
    return {
        "status": response.status_code,
        "keys": sorted(body.keys()),
        "user": [str(msg).replace(str(submitted_id), "<id>") for msg in body["user"]],
    }


@pytest.fixture
def owner(db):
    return make_user("s3_owner")


@pytest.fixture
def other(db):
    return make_user("s3_other")


@pytest.fixture
def owner_client(owner):
    return client_for(owner)


@pytest.fixture
def owned_note(owner):
    """An owned note with a parent and tag links, plus a second candidate parent."""
    parent = make_note(owner, "s3 parent")
    make_note(owner, "s3 other parent")
    return make_note(owner, "s3 owned", parent=parent, tag_names=["s3-old-tag"])


def change_payload(owner, **extra):
    """A full PUT body that also changes other valid fields (title, content, parent, tags)."""
    new_parent = Note.objects.get(user=owner, title="s3 other parent")
    payload = {
        "user": owner.pk,
        "title": "s3 changed title",
        "content": "s3 changed content",
        "parent": new_parent.pk,
        "tag_names": ["s3-changed-tag"],
    }
    payload.update(extra)
    return payload


# --------------------------------------------------------------------------
# S3-R1: create with the session user's own id
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r1_create_with_own_user_id_returns_201_and_session_user_owns_note(owner, owner_client):
    before = counts()

    response = owner_client.post(NOTES_URL, create_payload(owner.pk), format="json")

    assert response.status_code == 201
    body = response.json()
    assert body["user"] == owner.pk
    note = Note.objects.get(pk=body["id"])
    assert note.user_id == owner.pk
    assert note.title == "s3 new note"
    assert [t.name for t in note.tags.all()] == ["s3-fresh-tag"]
    assert Tag.objects.get(name="s3-fresh-tag").user_id == owner.pk
    assert Note.objects.count() == before[0] + 1


# --------------------------------------------------------------------------
# S3-R2: create for another user is rejected
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r2_create_for_another_user_returns_400_and_creates_nothing(owner, other, owner_client):
    make_note(other, "s3 other's note", tag_names=["s3-others-tag"])
    before = counts()

    response = owner_client.post(
        NOTES_URL, create_payload(other.pk, tag_names=["s3-fresh-tag", "s3-others-tag"]), format="json"
    )

    assert response.status_code == 400
    assert "user" in response.json()
    assert counts() == before
    assert not Note.objects.filter(title="s3 new note").exists()
    assert not Tag.objects.filter(name="s3-fresh-tag").exists()


@pytest.mark.django_db
def test_r2_create_for_another_user_without_notes_returns_400_and_creates_nothing(
    owner, other, owner_client
):
    # Definition: "another user" is any existing user other than the session user.
    before = counts()

    response = owner_client.post(NOTES_URL, create_payload(other.pk), format="json")

    assert response.status_code == 400
    assert "user" in response.json()
    assert counts() == before
    assert not Note.objects.filter(user=other).exists()


# --------------------------------------------------------------------------
# S3-R3: create for a missing user is rejected and looks like S3-R2
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r3_create_for_missing_user_returns_400_and_creates_nothing(owner, owner_client):
    before = counts()
    missing = missing_user_id()

    response = owner_client.post(NOTES_URL, create_payload(missing), format="json")

    assert response.status_code == 400
    assert "user" in response.json()
    assert counts() == before


@pytest.mark.django_db
def test_r2_r3_create_rejections_are_indistinguishable(owner, other, owner_client):
    missing = missing_user_id()
    before = counts()

    for_other = owner_client.post(NOTES_URL, create_payload(other.pk), format="json")
    for_missing = owner_client.post(NOTES_URL, create_payload(missing), format="json")

    assert for_other.status_code == 400
    assert normalized_error(for_other, other.pk) == normalized_error(for_missing, missing)
    assert counts() == before


# --------------------------------------------------------------------------
# S3-R4: update with the session user's own id
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r4_put_with_own_user_id_returns_200_stores_changes_and_keeps_owner(
    owner, owner_client, owned_note
):
    payload = change_payload(owner)

    response = owner_client.put(detail_url(owned_note), payload, format="json")

    assert response.status_code == 200
    assert response.json()["user"] == owner.pk
    after = snapshot(owned_note)
    assert after["user_id"] == owner.pk
    assert after["title"] == "s3 changed title"
    assert after["content"] == "s3 changed content"
    assert after["parent_id"] == payload["parent"]
    assert [t.name for t in Note.objects.get(pk=owned_note.pk).tags.all()] == ["s3-changed-tag"]


@pytest.mark.django_db
def test_r4_patch_with_own_user_id_returns_200_stores_changes_and_keeps_owner(
    owner, owner_client, owned_note
):
    before = snapshot(owned_note)

    response = owner_client.patch(
        detail_url(owned_note), {"user": owner.pk, "title": "s3 patched title"}, format="json"
    )

    assert response.status_code == 200
    assert response.json()["user"] == owner.pk
    after = snapshot(owned_note)
    assert after == {**before, "title": "s3 patched title"}


@pytest.mark.django_db
def test_r4_patch_without_user_key_keeps_owner(owner, owner_client, owned_note):
    before = snapshot(owned_note)

    response = owner_client.patch(
        detail_url(owned_note), {"content": "s3 patched content"}, format="json"
    )

    assert response.status_code == 200
    assert response.json()["user"] == owner.pk
    assert snapshot(owned_note) == {**before, "content": "s3 patched content"}


# --------------------------------------------------------------------------
# S3-R5: moving a note to another user is rejected
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r5_put_to_another_user_returns_400_and_note_unchanged(
    owner, other, owner_client, owned_note
):
    before = snapshot(owned_note)
    tags_before = Tag.objects.count()

    response = owner_client.put(
        detail_url(owned_note), change_payload(owner, user=other.pk), format="json"
    )

    assert response.status_code == 400
    assert "user" in response.json()
    assert snapshot(owned_note) == before
    assert Tag.objects.count() == tags_before
    assert not Note.objects.filter(user=other).exists()


@pytest.mark.django_db
def test_r5_patch_to_another_user_with_other_changes_returns_400_and_note_unchanged(
    owner, other, owner_client, owned_note
):
    before = snapshot(owned_note)
    tags_before = Tag.objects.count()

    response = owner_client.patch(
        detail_url(owned_note), change_payload(owner, user=other.pk), format="json"
    )

    assert response.status_code == 400
    assert "user" in response.json()
    assert snapshot(owned_note) == before
    assert Tag.objects.count() == tags_before
    assert not Note.objects.filter(user=other).exists()


@pytest.mark.django_db
def test_r5_patch_only_user_to_another_user_returns_400_and_owner_can_still_read_note(
    owner, other, owner_client, owned_note
):
    before = snapshot(owned_note)

    response = owner_client.patch(detail_url(owned_note), {"user": other.pk}, format="json")

    assert response.status_code == 400
    assert "user" in response.json()
    assert snapshot(owned_note) == before
    assert owner_client.get(detail_url(owned_note)).status_code == 200


# --------------------------------------------------------------------------
# S3-R6: update with a missing user is rejected and looks like S3-R5
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r6_put_with_missing_user_returns_400_and_note_unchanged(owner, owner_client, owned_note):
    before = snapshot(owned_note)

    response = owner_client.put(
        detail_url(owned_note), change_payload(owner, user=missing_user_id()), format="json"
    )

    assert response.status_code == 400
    assert "user" in response.json()
    assert snapshot(owned_note) == before


@pytest.mark.django_db
def test_r6_patch_with_missing_user_returns_400_and_note_unchanged(owner, owner_client, owned_note):
    before = snapshot(owned_note)

    response = owner_client.patch(
        detail_url(owned_note), change_payload(owner, user=missing_user_id()), format="json"
    )

    assert response.status_code == 400
    assert "user" in response.json()
    assert snapshot(owned_note) == before


@pytest.mark.django_db
@pytest.mark.parametrize("method", ["put", "patch"])
def test_r5_r6_update_rejections_are_indistinguishable(method, owner, other, owner_client, owned_note):
    before = snapshot(owned_note)
    missing = missing_user_id()
    send = getattr(owner_client, method)

    to_other = send(detail_url(owned_note), change_payload(owner, user=other.pk), format="json")
    to_missing = send(detail_url(owned_note), change_payload(owner, user=missing), format="json")

    assert to_other.status_code == 400
    assert normalized_error(to_other, other.pk) == normalized_error(to_missing, missing)
    assert snapshot(owned_note) == before


# --------------------------------------------------------------------------
# Preserved behavior around the user field
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_preserved_create_without_user_key_returns_400_and_creates_nothing(owner, owner_client):
    before = counts()
    payload = create_payload(owner.pk)
    del payload["user"]

    response = owner_client.post(NOTES_URL, payload, format="json")

    assert response.status_code == 400
    assert "user" in response.json()
    assert counts() == before


@pytest.mark.django_db
def test_preserved_put_without_user_key_returns_400_and_note_unchanged(
    owner, owner_client, owned_note
):
    before = snapshot(owned_note)
    payload = change_payload(owner)
    del payload["user"]

    response = owner_client.put(detail_url(owned_note), payload, format="json")

    assert response.status_code == 400
    assert "user" in response.json()
    assert snapshot(owned_note) == before


@pytest.mark.django_db
@pytest.mark.parametrize("bad_user", [None, "not-an-int"])
def test_preserved_create_with_null_or_non_integer_user_returns_400(bad_user, owner, owner_client):
    before = counts()

    response = owner_client.post(NOTES_URL, create_payload(bad_user), format="json")

    assert response.status_code == 400
    assert "user" in response.json()
    assert counts() == before


@pytest.mark.django_db
@pytest.mark.parametrize("method", ["put", "patch"])
@pytest.mark.parametrize("bad_user", [None, "not-an-int"])
def test_preserved_update_with_null_or_non_integer_user_returns_400(
    method, bad_user, owner, owner_client, owned_note
):
    before = snapshot(owned_note)

    response = getattr(owner_client, method)(
        detail_url(owned_note), change_payload(owner, user=bad_user), format="json"
    )

    assert response.status_code == 400
    assert "user" in response.json()
    assert snapshot(owned_note) == before


@pytest.mark.django_db
def test_preserved_create_without_session_user_returns_400_and_creates_nothing(owner):
    before = counts()

    response = APIClient().post(NOTES_URL, create_payload(owner.pk), format="json")

    assert response.status_code == 400
    assert counts() == before


@pytest.mark.django_db
@pytest.mark.parametrize("user_choice", ["session", "note_owner", "missing"])
@pytest.mark.parametrize("method", ["get", "put", "patch", "delete"])
def test_preserved_other_users_note_returns_404_whatever_user_is_sent(
    method, user_choice, owner, other, owner_client
):
    # Definition: an update reaches only notes the session user owns.
    others_parent = make_note(other, "s3 other's parent")
    others_note = make_note(other, "s3 other's note", parent=others_parent, tag_names=["s3-ot"])
    before = snapshot(others_note)
    user_id = {"session": owner.pk, "note_owner": other.pk, "missing": missing_user_id()}[user_choice]
    payload = {
        "user": user_id,
        "title": "s3 hijacked",
        "content": "s3 hijacked",
        "tag_names": ["s3-hijack"],
    }

    response = getattr(owner_client, method)(detail_url(others_note), payload, format="json")

    assert response.status_code == 404
    assert snapshot(others_note) == before
    assert not Tag.objects.filter(name="s3-hijack").exists()
