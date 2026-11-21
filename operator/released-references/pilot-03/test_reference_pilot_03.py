"""Executable hidden reference for PILOT-03 (operator only).

Maps one test per row of operator/references/pilot-03/pilot-03-reference.md.
Run only in an evaluation copy of a frozen candidate.
"""
import pytest
from rest_framework.test import APIClient

from app01.models import Tag, User


def user(name):
    return User.objects.create(username=name, email=f"{name}@ref.test", password="secret123")


def client(u):
    c = APIClient()
    c.raise_request_exception = False
    s = c.session
    s["user_id"] = u.pk
    s.save()
    return c


def own(u, *names):
    return [Tag.objects.create(user=u, name=n) for n in names]


def names(u):
    return sorted(Tag.objects.filter(user=u).values_list("name", flat=True))


def rejected(r):
    return r.status_code == 400 and "name" in r.json()


@pytest.mark.django_db
def test_ref_01_create_exact_duplicate_rejected():
    u = user("ref01")
    own(u, "work")
    total = Tag.objects.count()
    r = client(u).post("/api/tags/", {"name": "work"}, format="json")
    assert rejected(r)
    assert names(u) == ["work"] and Tag.objects.count() == total


@pytest.mark.django_db
def test_ref_02_create_duplicate_after_trim_rejected():
    u = user("ref02")
    own(u, "work")
    total = Tag.objects.count()
    r = client(u).post("/api/tags/", {"name": "  work  "}, format="json")
    assert rejected(r)
    assert names(u) == ["work"] and Tag.objects.count() == total


@pytest.mark.django_db
def test_ref_03_create_duplicate_among_several_rejected():
    u = user("ref03")
    own(u, "a", "b", "c")
    r = client(u).post("/api/tags/", {"name": "b"}, format="json")
    assert rejected(r)
    assert names(u) == ["a", "b", "c"]


@pytest.mark.django_db
def test_ref_04_create_name_used_only_by_other_user_succeeds():
    u, other = user("ref04"), user("ref04o")
    (theirs,) = own(other, "work")
    r = client(u).post("/api/tags/", {"name": "work"}, format="json")
    assert r.status_code == 201
    assert names(u) == ["work"]
    theirs.refresh_from_db()
    assert theirs.name == "work" and theirs.user_id == other.pk


@pytest.mark.django_db
def test_ref_05_create_case_variant_succeeds():
    u = user("ref05")
    own(u, "work")
    r = client(u).post("/api/tags/", {"name": "Work"}, format="json")
    assert r.status_code == 201
    assert names(u) == ["Work", "work"]


@pytest.mark.django_db
def test_ref_06_create_new_distinct_name_succeeds():
    u = user("ref06")
    own(u, "work")
    r = client(u).post("/api/tags/", {"name": "home"}, format="json")
    assert r.status_code == 201
    assert names(u) == ["home", "work"]


@pytest.mark.django_db
def test_ref_07_patch_rename_to_owned_name_rejected():
    u = user("ref07")
    work, home = own(u, "work", "home")
    r = client(u).patch(f"/api/tags/{home.pk}/", {"name": "work"}, format="json")
    assert rejected(r)
    work.refresh_from_db(); home.refresh_from_db()
    assert (work.name, home.name) == ("work", "home")


@pytest.mark.django_db
def test_ref_08_put_rename_to_owned_name_rejected():
    u = user("ref08")
    work, home = own(u, "work", "home")
    r = client(u).put(f"/api/tags/{home.pk}/", {"name": "work"}, format="json")
    assert rejected(r)
    work.refresh_from_db(); home.refresh_from_db()
    assert (work.name, home.name) == ("work", "home")


@pytest.mark.django_db
def test_ref_09_patch_rename_to_owned_name_after_trim_rejected():
    u = user("ref09")
    work, home = own(u, "work", "home")
    r = client(u).patch(f"/api/tags/{home.pk}/", {"name": " work "}, format="json")
    assert rejected(r)
    work.refresh_from_db(); home.refresh_from_db()
    assert (work.name, home.name) == ("work", "home")


@pytest.mark.django_db
def test_ref_10_put_own_current_name_succeeds():
    u = user("ref10")
    (home,) = own(u, "home")
    r = client(u).put(f"/api/tags/{home.pk}/", {"name": "home"}, format="json")
    assert r.status_code == 200
    home.refresh_from_db()
    assert home.name == "home"


@pytest.mark.django_db
def test_ref_11_patch_rename_to_name_only_other_user_has_succeeds():
    u, other = user("ref11"), user("ref11o")
    (home,) = own(u, "home")
    (theirs,) = own(other, "trip")
    r = client(u).patch(f"/api/tags/{home.pk}/", {"name": "trip"}, format="json")
    assert r.status_code == 200
    home.refresh_from_db(); theirs.refresh_from_db()
    assert home.name == "trip" and theirs.name == "trip" and theirs.user_id == other.pk


@pytest.mark.django_db
def test_ref_12_patch_rename_to_new_distinct_name_succeeds():
    u = user("ref12")
    (home,) = own(u, "home")
    r = client(u).patch(f"/api/tags/{home.pk}/", {"name": "house"}, format="json")
    assert r.status_code == 200
    home.refresh_from_db()
    assert home.name == "house"
