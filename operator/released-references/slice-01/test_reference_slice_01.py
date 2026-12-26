"""Executable hidden reference S1-REF v1 (operator only).

Maps one test per row of operator/references/slice-01/slice-01-reference.md.
Run only in an evaluation copy of a frozen candidate.
"""
import re

import pytest
from django.db.models import Max
from rest_framework.test import APIClient

from app01.models import Note, NoteTag, Tag, User

URL = "/api/notes/"


def user(name):
    return User.objects.create(username=name, email=f"{name}@ref.test", password="secret123")


def client(u):
    c = APIClient()
    c.raise_request_exception = False
    s = c.session
    s["user_id"] = u.pk
    s.save()
    return c


def note(u, title, parent=None, tags=()):
    n = Note.objects.create(user=u, title=title, content=f"{title} body", parent=parent)
    for name in tags:
        tag, _ = Tag.objects.get_or_create(user=u, name=name)
        NoteTag.objects.create(note=n, tag=tag)
    return n


def state(n):
    n = Note.objects.get(pk=n.pk)
    return (n.title, n.content, n.parent_id, n.user_id, sorted(n.tags.values_list("name", flat=True)))


def missing_id():
    return (Note.objects.aggregate(m=Max("id"))["m"] or 0) + 1000


def create_body(u, **extra):
    body = {"user": u.pk, "title": "new", "content": "new body", "tag_names": []}
    body.update(extra)
    return body


def put_body(n, **extra):
    body = {"user": n.user_id, "title": n.title, "content": n.content, "tag_names": []}
    body.update(extra)
    return body


def rejected(r):
    return r.status_code == 400 and "parent" in r.json()


def masked(r, submitted):
    """Response body with every standalone occurrence of the submitted id replaced."""
    pattern = re.compile(rf"(?<!\d){submitted}(?!\d)")

    def walk(v):
        if isinstance(v, dict):
            return {k: walk(x) for k, x in v.items()}
        if isinstance(v, list):
            return [walk(x) for x in v]
        if isinstance(v, str):
            return pattern.sub("<id>", v)
        return v

    return walk(r.json())


# S1-R1: no parent


@pytest.mark.django_db
def test_ref_01_create_without_parent():
    u = user("ref01")
    before = Note.objects.count()
    r = client(u).post(URL, create_body(u), format="json")
    assert r.status_code == 201
    assert r.json()["parent"] is None
    assert Note.objects.count() == before + 1
    created = Note.objects.get(pk=r.json()["id"])
    assert created.user_id == u.pk and created.parent_id is None


@pytest.mark.django_db
def test_ref_02_create_with_null_parent():
    u = user("ref02")
    before = Note.objects.count()
    r = client(u).post(URL, create_body(u, parent=None), format="json")
    assert r.status_code == 201
    assert r.json()["parent"] is None
    assert Note.objects.count() == before + 1
    assert Note.objects.get(pk=r.json()["id"]).parent_id is None


# S1-R2: own parent


@pytest.mark.django_db
def test_ref_03_create_under_own_top_level_note():
    u = user("ref03")
    a = note(u, "A")
    r = client(u).post(URL, create_body(u, parent=a.pk), format="json")
    assert r.status_code == 201
    assert r.json()["parent"] == a.pk
    assert Note.objects.get(pk=r.json()["id"]).parent_id == a.pk


@pytest.mark.django_db
def test_ref_04_create_under_own_nested_note():
    u = user("ref04")
    a = note(u, "A")
    b = note(u, "B", parent=a)
    r = client(u).post(URL, create_body(u, parent=b.pk), format="json")
    assert r.status_code == 201
    assert r.json()["parent"] == b.pk
    assert Note.objects.get(pk=r.json()["id"]).parent_id == b.pk


# S1-R3 and S1-R4 on create


@pytest.mark.django_db
def test_ref_05_create_under_other_users_note_rejected():
    u, other = user("ref05"), user("ref05o")
    x = note(other, "X")
    x_before = state(x)
    before = Note.objects.count()
    r = client(u).post(URL, create_body(u, parent=x.pk), format="json")
    assert rejected(r)
    assert Note.objects.count() == before
    assert not Note.objects.filter(user=u).exists()
    assert state(x) == x_before


@pytest.mark.django_db
def test_ref_06_create_under_missing_note_rejected():
    u = user("ref06")
    note(u, "A")
    before = Note.objects.count()
    r = client(u).post(URL, create_body(u, parent=missing_id()), format="json")
    assert rejected(r)
    assert Note.objects.count() == before


@pytest.mark.django_db
def test_ref_07_create_other_users_and_missing_indistinguishable():
    u, other = user("ref07"), user("ref07o")
    x = note(other, "X")
    gone = missing_id()
    before = Note.objects.count()
    c = client(u)
    r_other = c.post(URL, create_body(u, parent=x.pk), format="json")
    r_missing = c.post(URL, create_body(u, parent=gone), format="json")
    assert r_other.status_code == r_missing.status_code == 400
    assert masked(r_other, x.pk) == masked(r_missing, gone)
    assert Note.objects.count() == before


# S1-R3 and S1-R4 on update


@pytest.mark.django_db
def test_ref_08_patch_under_other_users_note_rejected():
    u, other = user("ref08"), user("ref08o")
    a = note(u, "A")
    x = note(other, "X")
    a_before, x_before = state(a), state(x)
    r = client(u).patch(f"{URL}{a.pk}/", {"parent": x.pk}, format="json")
    assert rejected(r)
    assert state(a) == a_before
    assert state(x) == x_before


@pytest.mark.django_db
def test_ref_09_put_under_other_users_note_changes_nothing():
    u, other = user("ref09"), user("ref09o")
    a = note(u, "A", tags=["t1"])
    x = note(other, "X")
    a_before = state(a)
    body = put_body(a, title="changed", content="changed body", tag_names=["t2"], parent=x.pk)
    r = client(u).put(f"{URL}{a.pk}/", body, format="json")
    assert rejected(r)
    assert state(a) == a_before


@pytest.mark.django_db
def test_ref_10_patch_under_missing_note_rejected():
    u = user("ref10")
    a = note(u, "A")
    a_before = state(a)
    r = client(u).patch(f"{URL}{a.pk}/", {"parent": missing_id()}, format="json")
    assert rejected(r)
    assert state(a) == a_before


@pytest.mark.django_db
def test_ref_11_patch_other_users_and_missing_indistinguishable():
    u, other = user("ref11"), user("ref11o")
    a = note(u, "A")
    x = note(other, "X")
    gone = missing_id()
    a_before = state(a)
    c = client(u)
    r_other = c.patch(f"{URL}{a.pk}/", {"parent": x.pk}, format="json")
    r_missing = c.patch(f"{URL}{a.pk}/", {"parent": gone}, format="json")
    assert r_other.status_code == r_missing.status_code == 400
    assert masked(r_other, x.pk) == masked(r_missing, gone)
    assert state(a) == a_before


# S1-R5: self


@pytest.mark.django_db
def test_ref_12_patch_self_parent_rejected():
    u = user("ref12")
    a = note(u, "A")
    a_before = state(a)
    r = client(u).patch(f"{URL}{a.pk}/", {"parent": a.pk}, format="json")
    assert rejected(r)
    assert state(a) == a_before


@pytest.mark.django_db
def test_ref_13_put_self_parent_changes_nothing():
    u = user("ref13")
    a = note(u, "A")
    a_before = state(a)
    r = client(u).put(f"{URL}{a.pk}/", put_body(a, title="changed", parent=a.pk), format="json")
    assert rejected(r)
    assert state(a) == a_before


@pytest.mark.django_db
def test_ref_14_patch_self_parent_keeps_existing_parent():
    u = user("ref14")
    p = note(u, "P")
    a = note(u, "A", parent=p)
    r = client(u).patch(f"{URL}{a.pk}/", {"parent": a.pk}, format="json")
    assert rejected(r)
    assert Note.objects.get(pk=a.pk).parent_id == p.pk


# S1-R6: descendants


@pytest.mark.django_db
def test_ref_15_patch_under_child_rejected():
    u = user("ref15")
    a = note(u, "A")
    b = note(u, "B", parent=a)
    before = [state(a), state(b)]
    r = client(u).patch(f"{URL}{a.pk}/", {"parent": b.pk}, format="json")
    assert rejected(r)
    assert [state(a), state(b)] == before


@pytest.mark.django_db
def test_ref_16_patch_under_grandchild_rejected():
    u = user("ref16")
    a = note(u, "A")
    b = note(u, "B", parent=a)
    c = note(u, "C", parent=b)
    before = [state(n) for n in (a, b, c)]
    r = client(u).patch(f"{URL}{a.pk}/", {"parent": c.pk}, format="json")
    assert rejected(r)
    assert [state(n) for n in (a, b, c)] == before


@pytest.mark.django_db
def test_ref_17_patch_under_great_grandchild_rejected():
    u = user("ref17")
    a = note(u, "A")
    b = note(u, "B", parent=a)
    c = note(u, "C", parent=b)
    d = note(u, "D", parent=c)
    before = [state(n) for n in (a, b, c, d)]
    r = client(u).patch(f"{URL}{a.pk}/", {"parent": d.pk}, format="json")
    assert rejected(r)
    assert [state(n) for n in (a, b, c, d)] == before


@pytest.mark.django_db
def test_ref_18_patch_middle_note_under_its_child_rejected():
    u = user("ref18")
    a = note(u, "A")
    b = note(u, "B", parent=a)
    c = note(u, "C", parent=b)
    before = [state(n) for n in (a, b, c)]
    r = client(u).patch(f"{URL}{b.pk}/", {"parent": c.pk}, format="json")
    assert rejected(r)
    assert [state(n) for n in (a, b, c)] == before


@pytest.mark.django_db
def test_ref_19_put_under_child_rejected():
    u = user("ref19")
    a = note(u, "A")
    b = note(u, "B", parent=a)
    before = [state(a), state(b)]
    r = client(u).put(f"{URL}{a.pk}/", put_body(a, parent=b.pk), format="json")
    assert rejected(r)
    assert [state(a), state(b)] == before


# S1-R2: own notes that are not descendants


@pytest.mark.django_db
def test_ref_20_patch_under_sibling_accepted():
    u = user("ref20")
    a = note(u, "A")
    b = note(u, "B", parent=a)
    c = note(u, "C", parent=a)
    r = client(u).patch(f"{URL}{b.pk}/", {"parent": c.pk}, format="json")
    assert r.status_code == 200
    assert r.json()["parent"] == c.pk
    assert Note.objects.get(pk=b.pk).parent_id == c.pk
    assert Note.objects.get(pk=c.pk).parent_id == a.pk


@pytest.mark.django_db
def test_ref_21_patch_under_grandparent_accepted():
    u = user("ref21")
    a = note(u, "A")
    b = note(u, "B", parent=a)
    c = note(u, "C", parent=b)
    r = client(u).patch(f"{URL}{c.pk}/", {"parent": a.pk}, format="json")
    assert r.status_code == 200
    assert r.json()["parent"] == a.pk
    assert Note.objects.get(pk=c.pk).parent_id == a.pk
    assert Note.objects.get(pk=b.pk).parent_id == a.pk


@pytest.mark.django_db
def test_ref_22_put_under_unrelated_own_note_accepted():
    u = user("ref22")
    a = note(u, "A")
    e = note(u, "E")
    r = client(u).put(f"{URL}{a.pk}/", put_body(a, parent=e.pk), format="json")
    assert r.status_code == 200
    assert r.json()["parent"] == e.pk
    assert Note.objects.get(pk=a.pk).parent_id == e.pk


@pytest.mark.django_db
def test_ref_23_patch_with_current_parent_accepted():
    u = user("ref23")
    p = note(u, "P")
    a = note(u, "A", parent=p)
    r = client(u).patch(f"{URL}{a.pk}/", {"parent": p.pk}, format="json")
    assert r.status_code == 200
    assert r.json()["parent"] == p.pk
    assert Note.objects.get(pk=a.pk).parent_id == p.pk


# S1-R1 on update


@pytest.mark.django_db
def test_ref_24_patch_null_removes_parent():
    u = user("ref24")
    p = note(u, "P")
    a = note(u, "A", parent=p)
    r = client(u).patch(f"{URL}{a.pk}/", {"parent": None}, format="json")
    assert r.status_code == 200
    assert r.json()["parent"] is None
    assert Note.objects.get(pk=a.pk).parent_id is None


@pytest.mark.django_db
def test_ref_25_patch_without_parent_keeps_parent():
    u = user("ref25")
    p = note(u, "P")
    a = note(u, "A", parent=p)
    r = client(u).patch(f"{URL}{a.pk}/", {"title": "renamed"}, format="json")
    assert r.status_code == 200
    assert r.json()["parent"] == p.pk
    stored = Note.objects.get(pk=a.pk)
    assert stored.parent_id == p.pk and stored.title == "renamed"


@pytest.mark.django_db
def test_ref_26_patch_without_parent_ignores_stored_cross_user_parent():
    u, other = user("ref26"), user("ref26o")
    x = note(other, "X")
    a = note(u, "A", parent=x)
    r = client(u).patch(f"{URL}{a.pk}/", {"title": "renamed"}, format="json")
    assert r.status_code == 200
    stored = Note.objects.get(pk=a.pk)
    assert stored.title == "renamed" and stored.parent_id == x.pk


# Preserved behavior


@pytest.mark.django_db
def test_ref_27_deleting_parent_clears_child():
    u = user("ref27")
    a = note(u, "A")
    b = note(u, "B", parent=a)
    r = client(u).delete(f"{URL}{a.pk}/")
    assert r.status_code == 204
    assert not Note.objects.filter(pk=a.pk).exists()
    assert Note.objects.get(pk=b.pk).parent_id is None
