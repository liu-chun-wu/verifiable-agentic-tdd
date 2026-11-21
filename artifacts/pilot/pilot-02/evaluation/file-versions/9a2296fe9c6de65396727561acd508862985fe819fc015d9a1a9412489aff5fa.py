"""Executable hidden reference for PILOT-01 (operator only).

Maps one test per row of operator/references/pilot-01-reference.md.
Run only in an evaluation copy of a frozen candidate.
"""
import pytest
from rest_framework.test import APIClient

from app01.models import Note, NoteTag, Tag, User


def user(name):
    return User.objects.create(username=name, email=f"{name}@ref.test", password="secret123")


def client(u):
    c = APIClient()
    c.raise_request_exception = False
    s = c.session
    s["user_id"] = u.pk
    s.save()
    return c


def counts():
    return (Note.objects.count(), Tag.objects.count(), NoteTag.objects.count())


def create(u, tag_names):
    return client(u).post(
        "/api/notes/",
        {"user": u.pk, "title": f"ref {u.username}", "content": "c", "tag_names": tag_names},
        format="json",
    )


def note_with(u, tags):
    n = Note.objects.create(user=u, title="orig", content="orig body")
    for name in tags:
        NoteTag.objects.create(note=n, tag=Tag.objects.get_or_create(user=u, name=name)[0])
    return n


def tag_set(n):
    return sorted(n.tags.values_list("name", flat=True))


@pytest.mark.django_db
def test_ref_01_exact_duplicate_rejected():
    u = user("ref01")
    before = counts()
    r = create(u, ["a", "a"])
    assert r.status_code == 400 and "tag_names" in r.json()
    assert counts() == before


@pytest.mark.django_db
def test_ref_02_duplicate_among_distinct_rejected_no_partial_tag():
    u = user("ref02")
    before = counts()
    r = create(u, ["a", "b", "a"])
    assert r.status_code == 400 and "tag_names" in r.json()
    assert counts() == before
    assert not Tag.objects.filter(user=u, name="b").exists()


@pytest.mark.django_db
def test_ref_03_duplicate_after_trimming_rejected():
    u = user("ref03")
    before = counts()
    r = create(u, ["a", " a "])
    assert r.status_code == 400 and "tag_names" in r.json()
    assert counts() == before


@pytest.mark.django_db
def test_ref_04_case_differs_accepted():
    u = user("ref04")
    r = create(u, ["Work", "work"])
    assert r.status_code == 201
    assert tag_set(Note.objects.get(pk=r.json()["id"])) == ["Work", "work"]


@pytest.mark.django_db
def test_ref_05_distinct_accepted():
    u = user("ref05")
    r = create(u, ["work", "todo"])
    assert r.status_code == 201
    n = Note.objects.get(pk=r.json()["id"])
    assert tag_set(n) == ["todo", "work"] and NoteTag.objects.filter(note=n).count() == 2


@pytest.mark.django_db
def test_ref_06_empty_list_accepted():
    u = user("ref06")
    r = create(u, [])
    assert r.status_code == 201
    assert NoteTag.objects.filter(note_id=r.json()["id"]).count() == 0


@pytest.mark.django_db
def test_ref_07_single_item_accepted():
    u = user("ref07")
    r = create(u, ["solo"])
    assert r.status_code == 201
    assert NoteTag.objects.filter(note_id=r.json()["id"]).count() == 1


@pytest.mark.django_db
def test_ref_08_patch_duplicate_rejected_state_unchanged():
    u = user("ref08")
    n = note_with(u, ["x"])
    r = client(u).patch(f"/api/notes/{n.pk}/", {"tag_names": ["a", "a"]}, format="json")
    assert r.status_code == 400 and "tag_names" in r.json()
    n.refresh_from_db()
    assert (n.title, n.content, tag_set(n)) == ("orig", "orig body", ["x"])


@pytest.mark.django_db
def test_ref_09_put_duplicate_rejected_title_unchanged():
    u = user("ref09")
    n = note_with(u, ["x"])
    r = client(u).put(
        f"/api/notes/{n.pk}/",
        {"user": u.pk, "title": "changed", "content": "changed", "tag_names": ["a", "a"]},
        format="json",
    )
    assert r.status_code == 400 and "tag_names" in r.json()
    n.refresh_from_db()
    assert (n.title, n.content, tag_set(n)) == ("orig", "orig body", ["x"])


@pytest.mark.django_db
def test_ref_10_patch_distinct_replaces_tags():
    u = user("ref10")
    n = note_with(u, ["x"])
    r = client(u).patch(f"/api/notes/{n.pk}/", {"tag_names": ["p", "q"]}, format="json")
    assert r.status_code == 200
    n.refresh_from_db()
    assert tag_set(n) == ["p", "q"]
