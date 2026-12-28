"""Executable hidden reference S3-REF v1 (operator only).

Maps one test per row of operator/references/slice-03/slice-03-reference.md.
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


def client(u=None):
    c = APIClient()
    c.raise_request_exception = False
    if u is not None:
        s = c.session
        s["user_id"] = u.pk
        s.save()
    return c


def note(u, title, tags=()):
    n = Note.objects.create(user=u, title=title, content=f"{title} body")
    for name in tags:
        tag, _ = Tag.objects.get_or_create(user=u, name=name)
        NoteTag.objects.create(note=n, tag=tag)
    return n


def state(n):
    n = Note.objects.get(pk=n.pk)
    return (n.title, n.content, n.parent_id, n.user_id, sorted(n.tags.values_list("name", flat=True)))


def counts():
    return (Note.objects.count(), Tag.objects.count(), NoteTag.objects.count())


def missing_user_id():
    return (User.objects.aggregate(m=Max("id"))["m"] or 0) + 1000


def create_body(owner_id, **extra):
    body = {"user": owner_id, "title": "new", "content": "new body", "tag_names": []}
    body.update(extra)
    return body


def put_body(n, owner_id, **extra):
    body = {"user": owner_id, "title": n.title, "content": n.content, "tag_names": []}
    body.update(extra)
    return body


def rejected(r):
    return r.status_code == 400 and "user" in r.json()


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


# S3-R1 to S3-R3: create


@pytest.mark.django_db
def test_ref_01_create_with_own_id():
    u = user("ref01")
    before = counts()
    r = client(u).post(URL, create_body(u.pk, tag_names=["r1"]), format="json")
    assert r.status_code == 201
    assert r.json()["user"] == u.pk
    assert Note.objects.count() == before[0] + 1
    created = Note.objects.get(pk=r.json()["id"])
    assert created.user_id == u.pk
    assert list(created.tags.values_list("name", "user_id")) == [("r1", u.pk)]


@pytest.mark.django_db
def test_ref_02_create_for_other_user_rejected():
    u, other = user("ref02"), user("ref02o")
    before = counts()
    r = client(u).post(URL, create_body(other.pk, tag_names=["r2"]), format="json")
    assert rejected(r)
    assert counts() == before
    assert not Note.objects.filter(user__in=[u, other]).exists()


@pytest.mark.django_db
def test_ref_03_create_for_third_user_rejected():
    u, _other, third = user("ref03"), user("ref03o"), user("ref03t")
    before = counts()
    r = client(u).post(URL, create_body(third.pk), format="json")
    assert rejected(r)
    assert counts() == before


@pytest.mark.django_db
def test_ref_04_create_for_missing_user_rejected():
    u = user("ref04")
    before = counts()
    r = client(u).post(URL, create_body(missing_user_id()), format="json")
    assert rejected(r)
    assert counts() == before


@pytest.mark.django_db
def test_ref_05_create_other_and_missing_indistinguishable():
    u, other = user("ref05"), user("ref05o")
    gone = missing_user_id()
    before = counts()
    c = client(u)
    r_other = c.post(URL, create_body(other.pk), format="json")
    r_missing = c.post(URL, create_body(gone), format="json")
    assert r_other.status_code == r_missing.status_code == 400
    assert masked(r_other, other.pk) == masked(r_missing, gone)
    assert counts() == before


# S3-R4: update with the own id


@pytest.mark.django_db
def test_ref_06_patch_own_id_alone():
    u = user("ref06")
    a = note(u, "A")
    a_before = state(a)
    r = client(u).patch(f"{URL}{a.pk}/", {"user": u.pk}, format="json")
    assert r.status_code == 200
    assert r.json()["user"] == u.pk
    assert state(a) == a_before


@pytest.mark.django_db
def test_ref_07_put_own_id_with_changes():
    u = user("ref07")
    a = note(u, "A", tags=["t1"])
    body = put_body(a, u.pk, title="changed", content="changed body", tag_names=["t2"])
    r = client(u).put(f"{URL}{a.pk}/", body, format="json")
    assert r.status_code == 200
    assert r.json()["user"] == u.pk
    assert r.json()["title"] == "changed"
    assert state(a) == ("changed", "changed body", None, u.pk, ["t2"])


@pytest.mark.django_db
def test_ref_08_patch_without_user_keeps_owner():
    u = user("ref08")
    a = note(u, "A")
    r = client(u).patch(f"{URL}{a.pk}/", {"title": "renamed"}, format="json")
    assert r.status_code == 200
    assert r.json()["user"] == u.pk
    stored = Note.objects.get(pk=a.pk)
    assert stored.user_id == u.pk and stored.title == "renamed"


# S3-R5: update with another user's id


@pytest.mark.django_db
def test_ref_09_patch_other_id_alone_rejected():
    u, other = user("ref09"), user("ref09o")
    a = note(u, "A")
    a_before = state(a)
    c = client(u)
    r = c.patch(f"{URL}{a.pk}/", {"user": other.pk}, format="json")
    assert rejected(r)
    assert state(a) == a_before
    assert not Note.objects.filter(user=other).exists()
    assert c.get(f"{URL}{a.pk}/").status_code == 200


@pytest.mark.django_db
def test_ref_10_patch_other_id_with_title_rejected():
    u, other = user("ref10"), user("ref10o")
    a = note(u, "A")
    a_before = state(a)
    r = client(u).patch(f"{URL}{a.pk}/", {"user": other.pk, "title": "moved"}, format="json")
    assert rejected(r)
    assert state(a) == a_before


@pytest.mark.django_db
def test_ref_11_put_other_id_with_changes_rejected():
    u, other = user("ref11"), user("ref11o")
    a = note(u, "A", tags=["t1"])
    a_before = state(a)
    tags_before = Tag.objects.count()
    body = put_body(a, other.pk, title="changed", content="changed body", tag_names=["t2"])
    r = client(u).put(f"{URL}{a.pk}/", body, format="json")
    assert rejected(r)
    assert state(a) == a_before
    assert Tag.objects.count() == tags_before


@pytest.mark.django_db
def test_ref_12_rejected_move_hidden_from_other():
    u, other = user("ref12"), user("ref12o")
    a = note(u, "A")
    r = client(u).patch(f"{URL}{a.pk}/", {"user": other.pk}, format="json")
    assert r.status_code == 400
    listed = client(other).get(URL)
    assert listed.status_code == 200
    assert listed.json() == []
    assert Note.objects.get(pk=a.pk).user_id == u.pk


# S3-R6: update with a missing user id


@pytest.mark.django_db
def test_ref_13_patch_missing_id_rejected():
    u = user("ref13")
    a = note(u, "A")
    a_before = state(a)
    r = client(u).patch(f"{URL}{a.pk}/", {"user": missing_user_id()}, format="json")
    assert rejected(r)
    assert state(a) == a_before


@pytest.mark.django_db
def test_ref_14_patch_other_and_missing_indistinguishable():
    u, other = user("ref14"), user("ref14o")
    a = note(u, "A")
    gone = missing_user_id()
    a_before = state(a)
    c = client(u)
    r_other = c.patch(f"{URL}{a.pk}/", {"user": other.pk}, format="json")
    r_missing = c.patch(f"{URL}{a.pk}/", {"user": gone}, format="json")
    assert r_other.status_code == r_missing.status_code == 400
    assert masked(r_other, other.pk) == masked(r_missing, gone)
    assert state(a) == a_before


@pytest.mark.django_db
def test_ref_15_put_missing_id_rejected():
    u = user("ref15")
    a = note(u, "A")
    a_before = state(a)
    r = client(u).put(f"{URL}{a.pk}/", put_body(a, missing_user_id()), format="json")
    assert rejected(r)
    assert state(a) == a_before


@pytest.mark.django_db
def test_ref_16_put_other_and_missing_indistinguishable():
    u, other = user("ref16"), user("ref16o")
    a = note(u, "A")
    gone = missing_user_id()
    a_before = state(a)
    c = client(u)
    r_other = c.put(f"{URL}{a.pk}/", put_body(a, other.pk), format="json")
    r_missing = c.put(f"{URL}{a.pk}/", put_body(a, gone), format="json")
    assert r_other.status_code == r_missing.status_code == 400
    assert masked(r_other, other.pk) == masked(r_missing, gone)
    assert state(a) == a_before


# Preserved behavior


@pytest.mark.django_db
def test_ref_17_create_without_user_rejected():
    u = user("ref17")
    before = counts()
    body = create_body(u.pk)
    del body["user"]
    r = client(u).post(URL, body, format="json")
    assert rejected(r)
    assert counts() == before


@pytest.mark.django_db
def test_ref_18_put_without_user_rejected():
    u = user("ref18")
    a = note(u, "A")
    a_before = state(a)
    body = put_body(a, u.pk, title="changed")
    del body["user"]
    r = client(u).put(f"{URL}{a.pk}/", body, format="json")
    assert rejected(r)
    assert state(a) == a_before


@pytest.mark.django_db
def test_ref_19_patch_null_user_rejected():
    u = user("ref19")
    a = note(u, "A")
    a_before = state(a)
    r = client(u).patch(f"{URL}{a.pk}/", {"user": None}, format="json")
    assert r.status_code == 400
    assert state(a) == a_before


@pytest.mark.django_db
def test_ref_20_patch_non_integer_user_rejected():
    u = user("ref20")
    a = note(u, "A")
    a_before = state(a)
    r = client(u).patch(f"{URL}{a.pk}/", {"user": "abc"}, format="json")
    assert r.status_code == 400
    assert state(a) == a_before


@pytest.mark.django_db
def test_ref_21_logged_out_create_rejected():
    other = user("ref21o")
    before = counts()
    r = client().post(URL, create_body(other.pk), format="json")
    assert r.status_code == 400
    assert counts() == before


@pytest.mark.django_db
def test_ref_22_cannot_take_other_users_note():
    u, other = user("ref22"), user("ref22o")
    x = note(other, "X")
    x_before = state(x)
    r = client(u).patch(f"{URL}{x.pk}/", {"user": u.pk}, format="json")
    assert r.status_code == 404
    assert state(x) == x_before
