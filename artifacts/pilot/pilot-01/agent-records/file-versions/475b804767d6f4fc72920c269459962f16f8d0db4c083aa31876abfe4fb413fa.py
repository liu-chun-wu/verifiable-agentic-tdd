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
