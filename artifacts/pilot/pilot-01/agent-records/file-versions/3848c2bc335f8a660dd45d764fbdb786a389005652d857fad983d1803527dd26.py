"""PILOT-01: reject duplicate tag names in note writes.

Integration tests through DRF APIClient with real session identity,
serializer validation, and the isolated SQLite test database.
"""
import pytest
from rest_framework.test import APIClient

from app01.models import Note, NoteTag, Tag, User


def make_user(username):
    return User.objects.create(
        username=username, email=f"{username}@example.test", password="secret123"
    )


def client_for(user):
    client = APIClient()
    session = client.session
    session["user_id"] = user.pk  # application session identity
    session.save()
    return client


def owned_note_with_tags(user, title, content, tag_names):
    note = Note.objects.create(user=user, title=title, content=content)
    for name in tag_names:
        tag, _ = Tag.objects.get_or_create(user=user, name=name)
        NoteTag.objects.create(note=note, tag=tag)
    return note


def note_state(note):
    note.refresh_from_db()
    return {
        "title": note.title,
        "content": note.content,
        "tags": sorted(note.tags.values_list("name", flat=True)),
        "links": NoteTag.objects.filter(note=note).count(),
    }


def persisted_counts(user):
    return {
        "notes": Note.objects.filter(user=user).count(),
        "tags": Tag.objects.filter(user=user).count(),
        "note_tags": NoteTag.objects.filter(note__user=user).count(),
    }


@pytest.mark.django_db
def test_create_with_repeated_tag_name_returns_400_and_persists_nothing():
    owner = make_user("p1_create_dup")
    before = persisted_counts(owner)
    total_notes_before = Note.objects.count()

    response = client_for(owner).post(
        "/api/notes/",
        {
            "user": owner.pk,
            "title": "p1 dup create",
            "content": "body",
            "tag_names": ["work", "todo", "work"],
        },
        format="json",
    )

    assert response.status_code == 400
    assert "tag_names" in response.json()
    assert persisted_counts(owner) == before
    assert Note.objects.count() == total_notes_before
    assert not Note.objects.filter(title="p1 dup create").exists()


@pytest.mark.django_db
def test_create_with_names_equal_after_trimming_returns_400_and_persists_nothing():
    owner = make_user("p1_create_trim_dup")
    before = persisted_counts(owner)
    total_notes_before = Note.objects.count()

    response = client_for(owner).post(
        "/api/notes/",
        {
            "user": owner.pk,
            "title": "p1 trim dup create",
            "content": "body",
            "tag_names": ["work", "  work "],
        },
        format="json",
    )

    assert response.status_code == 400
    assert "tag_names" in response.json()
    assert persisted_counts(owner) == before
    assert Note.objects.count() == total_notes_before


@pytest.mark.django_db
def test_put_with_repeated_tag_name_returns_400_and_leaves_note_unchanged():
    owner = make_user("p1_put_dup")
    note = owned_note_with_tags(owner, "orig put", "orig body", ["alpha", "beta"])
    before = note_state(note)
    tags_before = Tag.objects.filter(user=owner).count()

    response = client_for(owner).put(
        f"/api/notes/{note.pk}/",
        {
            "user": owner.pk,
            "title": "changed put",
            "content": "changed body",
            "tag_names": ["gamma", "gamma"],
        },
        format="json",
    )

    assert response.status_code == 400
    assert "tag_names" in response.json()
    assert note_state(note) == before
    assert before == {
        "title": "orig put",
        "content": "orig body",
        "tags": ["alpha", "beta"],
        "links": 2,
    }
    assert Tag.objects.filter(user=owner).count() == tags_before


@pytest.mark.django_db
def test_patch_with_repeated_tag_name_returns_400_and_leaves_note_unchanged():
    owner = make_user("p1_patch_dup")
    note = owned_note_with_tags(owner, "orig patch", "orig body", ["alpha"])
    before = note_state(note)
    tags_before = Tag.objects.filter(user=owner).count()

    response = client_for(owner).patch(
        f"/api/notes/{note.pk}/",
        {"title": "changed patch", "tag_names": ["alpha", "delta", "alpha"]},
        format="json",
    )

    assert response.status_code == 400
    assert "tag_names" in response.json()
    assert note_state(note) == before
    assert before == {
        "title": "orig patch",
        "content": "orig body",
        "tags": ["alpha"],
        "links": 1,
    }
    assert Tag.objects.filter(user=owner).count() == tags_before


@pytest.mark.django_db
def test_create_with_case_differing_distinct_names_links_each_tag_once():
    owner = make_user("p1_create_distinct")

    response = client_for(owner).post(
        "/api/notes/",
        {
            "user": owner.pk,
            "title": "p1 distinct create",
            "content": "body",
            "tag_names": ["Work", "work", "todo"],
        },
        format="json",
    )

    assert response.status_code == 201
    note = Note.objects.get(pk=response.json()["id"])
    assert note.user_id == owner.pk
    assert sorted(note.tags.values_list("name", flat=True)) == ["Work", "todo", "work"]
    for name in ["Work", "work", "todo"]:
        assert NoteTag.objects.filter(note=note, tag__name=name, tag__user=owner).count() == 1
    assert NoteTag.objects.filter(note=note).count() == 3


@pytest.mark.django_db
def test_put_with_distinct_names_replaces_tags_linking_each_once():
    owner = make_user("p1_put_distinct")
    note = owned_note_with_tags(owner, "orig put ok", "orig body", ["alpha", "beta"])

    response = client_for(owner).put(
        f"/api/notes/{note.pk}/",
        {
            "user": owner.pk,
            "title": "updated put ok",
            "content": "updated body",
            "tag_names": ["beta", "Gamma", "gamma"],
        },
        format="json",
    )

    assert response.status_code == 200
    state = note_state(note)
    assert state == {
        "title": "updated put ok",
        "content": "updated body",
        "tags": ["Gamma", "beta", "gamma"],
        "links": 3,
    }
    for name in ["beta", "Gamma", "gamma"]:
        assert NoteTag.objects.filter(note=note, tag__name=name, tag__user=owner).count() == 1


@pytest.mark.django_db
def test_patch_with_distinct_names_replaces_tags_linking_each_once():
    owner = make_user("p1_patch_distinct")
    note = owned_note_with_tags(owner, "orig patch ok", "orig body", ["alpha"])

    response = client_for(owner).patch(
        f"/api/notes/{note.pk}/",
        {"tag_names": ["alpha", " delta "]},
        format="json",
    )

    assert response.status_code == 200
    assert note_state(note) == {
        "title": "orig patch ok",
        "content": "orig body",
        "tags": ["alpha", "delta"],
        "links": 2,
    }
    for name in ["alpha", "delta"]:
        assert NoteTag.objects.filter(note=note, tag__name=name, tag__user=owner).count() == 1
