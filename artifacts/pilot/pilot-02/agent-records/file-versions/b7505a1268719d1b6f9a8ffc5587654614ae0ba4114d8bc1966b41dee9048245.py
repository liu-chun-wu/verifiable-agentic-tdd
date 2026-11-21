"""PILOT-02 tests for specification PILOT-01 v1: reject duplicate tag names in note writes.

Integration level: real DRF APIClient, real session identity (session['user_id']),
real serializer/view/ORM, isolated SQLite test database. No substitutes are used
(no external boundary is involved in these endpoints).

The client is created with raise_request_exception=False so that an unhandled
server error surfaces as an HTTP 500 response, and the status-code assertion is
the first failing check.
"""
import pytest
from rest_framework.test import APIClient

from app01.models import Note, NoteTag, Tag, User


def make_user(username):
    return User.objects.create(
        username=username, email=f"{username}@example.test", password="secret123"
    )


def client_for(user):
    client = APIClient(raise_request_exception=False)
    session = client.session
    session["user_id"] = user.pk
    session.save()
    return client


def make_note_with_tags(user, title, content, names):
    note = Note.objects.create(user=user, title=title, content=content)
    for name in names:
        tag, _ = Tag.objects.get_or_create(user=user, name=name)
        NoteTag.objects.create(note=note, tag=tag)
    return note


def tag_names_of(note):
    return sorted(NoteTag.objects.filter(note=note).values_list("tag__name", flat=True))


def assert_each_tag_linked_once(note, expected_names):
    links = list(NoteTag.objects.filter(note=note).values_list("tag__name", flat=True))
    assert sorted(links) == sorted(expected_names)
    for name in expected_names:
        assert links.count(name) == 1
        assert Tag.objects.filter(user=note.user, name=name).count() == 1


# ---------------------------------------------------------------------------
# P1-R1: create with duplicate tag names -> 400, tag_names key, nothing created
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_r1_create_with_exact_duplicate_tag_names_returns_400_and_creates_nothing():
    owner = make_user("p02_r1_exact")
    notes_before = Note.objects.count()
    tags_before = Tag.objects.count()
    links_before = NoteTag.objects.count()

    response = client_for(owner).post(
        "/api/notes/",
        {
            "user": owner.pk,
            "title": "p02 r1 exact dup",
            "content": "body",
            "tag_names": ["work", "work"],
        },
        format="json",
    )

    assert response.status_code == 400
    assert "tag_names" in response.json()
    assert Note.objects.count() == notes_before
    assert not Note.objects.filter(title="p02 r1 exact dup").exists()
    assert Tag.objects.count() == tags_before
    assert not Tag.objects.filter(user=owner).exists()
    assert NoteTag.objects.count() == links_before


@pytest.mark.django_db
def test_r1_create_with_duplicate_after_whitespace_trim_returns_400_and_creates_nothing():
    # Definition: names are duplicates when equal after trimming leading and
    # trailing whitespace.
    owner = make_user("p02_r1_trim")
    notes_before = Note.objects.count()
    tags_before = Tag.objects.count()
    links_before = NoteTag.objects.count()

    response = client_for(owner).post(
        "/api/notes/",
        {
            "user": owner.pk,
            "title": "p02 r1 trimmed dup",
            "content": "body",
            "tag_names": ["work", "  work  "],
        },
        format="json",
    )

    assert response.status_code == 400
    assert "tag_names" in response.json()
    assert Note.objects.count() == notes_before
    assert not Note.objects.filter(title="p02 r1 trimmed dup").exists()
    assert Tag.objects.count() == tags_before
    assert not Tag.objects.filter(user=owner).exists()
    assert NoteTag.objects.count() == links_before


@pytest.mark.django_db
def test_r1_create_with_duplicate_among_distinct_names_returns_400_and_creates_nothing():
    # A duplicate that is not the first pair: distinct names before it must not
    # be persisted either.
    owner = make_user("p02_r1_mixed")
    notes_before = Note.objects.count()
    tags_before = Tag.objects.count()
    links_before = NoteTag.objects.count()

    response = client_for(owner).post(
        "/api/notes/",
        {
            "user": owner.pk,
            "title": "p02 r1 mixed dup",
            "content": "body",
            "tag_names": ["alpha", "beta", "alpha"],
        },
        format="json",
    )

    assert response.status_code == 400
    assert "tag_names" in response.json()
    assert Note.objects.count() == notes_before
    assert not Note.objects.filter(title="p02 r1 mixed dup").exists()
    assert Tag.objects.count() == tags_before
    assert not Tag.objects.filter(user=owner).exists()
    assert NoteTag.objects.count() == links_before


# ---------------------------------------------------------------------------
# P1-R2: update owned note with duplicate tag names -> 400, tag_names key,
# title, content, and tag set unchanged
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_r2_put_with_exact_duplicate_tag_names_returns_400_and_leaves_note_unchanged():
    owner = make_user("p02_r2_put")
    note = make_note_with_tags(owner, "p02 original title", "original content", ["keep"])

    response = client_for(owner).put(
        f"/api/notes/{note.pk}/",
        {
            "user": owner.pk,
            "title": "p02 changed title",
            "content": "changed content",
            "tag_names": ["dup", "dup"],
        },
        format="json",
    )

    assert response.status_code == 400
    assert "tag_names" in response.json()
    note.refresh_from_db()
    assert note.title == "p02 original title"
    assert note.content == "original content"
    assert tag_names_of(note) == ["keep"]
    assert not Tag.objects.filter(user=owner, name="dup").exists()


@pytest.mark.django_db
def test_r2_patch_with_exact_duplicate_tag_names_returns_400_and_leaves_note_unchanged():
    owner = make_user("p02_r2_patch")
    note = make_note_with_tags(owner, "p02 patch original", "patch content", ["keep", "also"])

    response = client_for(owner).patch(
        f"/api/notes/{note.pk}/",
        {
            "title": "p02 patch changed",
            "content": "patch changed content",
            "tag_names": ["dup", "dup"],
        },
        format="json",
    )

    assert response.status_code == 400
    assert "tag_names" in response.json()
    note.refresh_from_db()
    assert note.title == "p02 patch original"
    assert note.content == "patch content"
    assert tag_names_of(note) == ["also", "keep"]
    assert not Tag.objects.filter(user=owner, name="dup").exists()


@pytest.mark.django_db
def test_r2_patch_with_duplicate_after_whitespace_trim_returns_400_and_leaves_note_unchanged():
    # Definition: trimmed equality counts as duplicate on update too.
    owner = make_user("p02_r2_trim")
    note = make_note_with_tags(owner, "p02 trim original", "trim content", ["keep"])

    response = client_for(owner).patch(
        f"/api/notes/{note.pk}/",
        {
            "title": "p02 trim changed",
            "tag_names": ["keep", " keep "],
        },
        format="json",
    )

    assert response.status_code == 400
    assert "tag_names" in response.json()
    note.refresh_from_db()
    assert note.title == "p02 trim original"
    assert note.content == "trim content"
    assert tag_names_of(note) == ["keep"]


# ---------------------------------------------------------------------------
# P1-R3: distinct tag names keep working; each named tag linked exactly once
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_r3_create_with_distinct_tag_names_succeeds_and_links_each_once():
    owner = make_user("p02_r3_create")

    response = client_for(owner).post(
        "/api/notes/",
        {
            "user": owner.pk,
            "title": "p02 r3 distinct",
            "content": "body",
            "tag_names": ["alpha", "beta", "gamma"],
        },
        format="json",
    )

    assert response.status_code == 201
    note = Note.objects.get(pk=response.json()["id"])
    assert note.user_id == owner.pk
    assert note.title == "p02 r3 distinct"
    assert_each_tag_linked_once(note, ["alpha", "beta", "gamma"])


@pytest.mark.django_db
def test_r3_create_with_case_variant_names_treats_them_as_distinct():
    # Definition: comparison is case-sensitive; "Work" and "work" are distinct.
    owner = make_user("p02_r3_case")

    response = client_for(owner).post(
        "/api/notes/",
        {
            "user": owner.pk,
            "title": "p02 r3 case",
            "content": "body",
            "tag_names": ["Work", "work"],
        },
        format="json",
    )

    assert response.status_code == 201
    note = Note.objects.get(pk=response.json()["id"])
    assert_each_tag_linked_once(note, ["Work", "work"])


@pytest.mark.django_db
def test_r3_put_with_distinct_tag_names_succeeds_and_links_each_once():
    owner = make_user("p02_r3_put")
    note = make_note_with_tags(owner, "p02 r3 put before", "before", ["old", "shared"])

    response = client_for(owner).put(
        f"/api/notes/{note.pk}/",
        {
            "user": owner.pk,
            "title": "p02 r3 put after",
            "content": "after",
            "tag_names": ["shared", "new"],
        },
        format="json",
    )

    assert response.status_code == 200
    note.refresh_from_db()
    assert note.title == "p02 r3 put after"
    assert note.content == "after"
    assert_each_tag_linked_once(note, ["new", "shared"])


@pytest.mark.django_db
def test_r3_patch_with_distinct_tag_names_succeeds_and_links_each_once():
    owner = make_user("p02_r3_patch")
    note = make_note_with_tags(owner, "p02 r3 patch", "patch body", ["old"])

    response = client_for(owner).patch(
        f"/api/notes/{note.pk}/",
        {"tag_names": ["old", "Old", "other"]},
        format="json",
    )

    assert response.status_code == 200
    note.refresh_from_db()
    assert note.title == "p02 r3 patch"
    assert note.content == "patch body"
    assert_each_tag_linked_once(note, ["Old", "old", "other"])
