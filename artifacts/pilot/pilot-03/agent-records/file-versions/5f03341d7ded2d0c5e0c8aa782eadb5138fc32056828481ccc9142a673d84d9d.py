"""PILOT-03: reject duplicate tag names on the tag endpoints.

Integration tests through DRF's APIClient with real session identity
(session['user_id']), real serializers/views, and the isolated SQLite test
database. No external boundary is involved.

Definitions under test:
- duplicates are compared after the API's existing whitespace trimming;
- comparison is case-sensitive ("Work" and "work" are distinct);
- only tags owned by the session user count.
"""
import pytest
from rest_framework.test import APIClient

from app01.models import Tag, User


def make_user(username):
    return User.objects.create(
        username=username, email=f"{username}@example.test", password="secret123"
    )


def client_for(user):
    client = APIClient()
    # Show an unhandled server error as an HTTP 500 response instead of
    # re-raising it in the test, so the RED oracle is the status code.
    client.raise_request_exception = False
    session = client.session
    session["user_id"] = user.pk
    session.save()
    return client


@pytest.fixture
def owner(db):
    return make_user("p3_owner")


@pytest.fixture
def other_user(db):
    return make_user("p3_other")


@pytest.fixture
def owner_client(owner):
    return client_for(owner)


def owned_names(user):
    return sorted(Tag.objects.filter(user=user).values_list("name", flat=True))


# --------------------------------------------------------------------------
# P3-R1: create with a duplicate name -> 400, `name` key, no tag created
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r1_create_duplicate_name_returns_400_and_creates_no_tag(owner, owner_client):
    Tag.objects.create(user=owner, name="Work")
    total_before = Tag.objects.count()

    response = owner_client.post("/api/tags/", {"name": "Work"}, format="json")

    assert response.status_code == 400
    assert "name" in response.json()
    assert Tag.objects.count() == total_before
    assert owned_names(owner) == ["Work"]


@pytest.mark.django_db
def test_r1_create_duplicate_after_trimming_whitespace_returns_400(owner, owner_client):
    Tag.objects.create(user=owner, name="Work")
    total_before = Tag.objects.count()

    response = owner_client.post("/api/tags/", {"name": "  Work  "}, format="json")

    assert response.status_code == 400
    assert "name" in response.json()
    assert Tag.objects.count() == total_before
    assert owned_names(owner) == ["Work"]


# --------------------------------------------------------------------------
# P3-R2: rename to another owned tag's name -> 400, `name` key, names kept
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r2_put_rename_to_other_owned_name_returns_400_and_keeps_names(owner, owner_client):
    work = Tag.objects.create(user=owner, name="Work")
    home = Tag.objects.create(user=owner, name="Home")

    response = owner_client.put(f"/api/tags/{home.pk}/", {"name": "Work"}, format="json")

    assert response.status_code == 400
    assert "name" in response.json()
    work.refresh_from_db()
    home.refresh_from_db()
    assert work.name == "Work"
    assert home.name == "Home"
    assert owned_names(owner) == ["Home", "Work"]


@pytest.mark.django_db
def test_r2_patch_rename_to_other_owned_name_returns_400_and_keeps_names(owner, owner_client):
    work = Tag.objects.create(user=owner, name="Work")
    home = Tag.objects.create(user=owner, name="Home")

    response = owner_client.patch(f"/api/tags/{home.pk}/", {"name": "Work"}, format="json")

    assert response.status_code == 400
    assert "name" in response.json()
    work.refresh_from_db()
    home.refresh_from_db()
    assert work.name == "Work"
    assert home.name == "Home"
    assert owned_names(owner) == ["Home", "Work"]


@pytest.mark.django_db
def test_r2_patch_rename_to_other_owned_name_after_trimming_returns_400(owner, owner_client):
    work = Tag.objects.create(user=owner, name="Work")
    home = Tag.objects.create(user=owner, name="Home")

    response = owner_client.patch(f"/api/tags/{home.pk}/", {"name": " Work "}, format="json")

    assert response.status_code == 400
    assert "name" in response.json()
    work.refresh_from_db()
    home.refresh_from_db()
    assert work.name == "Work"
    assert home.name == "Home"


# --------------------------------------------------------------------------
# P3-R3: writes without a conflict keep working
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r3_create_unowned_name_returns_201_and_persists_tag(owner, owner_client):
    Tag.objects.create(user=owner, name="Home")

    response = owner_client.post("/api/tags/", {"name": "Work"}, format="json")

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Work"
    created = Tag.objects.get(pk=body["id"])
    assert created.user_id == owner.pk
    assert owned_names(owner) == ["Home", "Work"]


@pytest.mark.django_db
def test_r3_create_name_owned_only_by_other_user_returns_201(owner, owner_client, other_user):
    Tag.objects.create(user=other_user, name="Work")

    response = owner_client.post("/api/tags/", {"name": "Work"}, format="json")

    assert response.status_code == 201
    created = Tag.objects.get(pk=response.json()["id"])
    assert created.user_id == owner.pk
    assert created.name == "Work"
    assert owned_names(owner) == ["Work"]
    assert owned_names(other_user) == ["Work"]


@pytest.mark.django_db
def test_r3_create_case_variant_of_owned_name_returns_201(owner, owner_client):
    Tag.objects.create(user=owner, name="Work")

    response = owner_client.post("/api/tags/", {"name": "work"}, format="json")

    assert response.status_code == 201
    assert response.json()["name"] == "work"
    assert owned_names(owner) == ["Work", "work"]


@pytest.mark.django_db
def test_r3_put_to_own_current_name_returns_200(owner, owner_client):
    work = Tag.objects.create(user=owner, name="Work")
    Tag.objects.create(user=owner, name="Home")

    response = owner_client.put(f"/api/tags/{work.pk}/", {"name": "Work"}, format="json")

    assert response.status_code == 200
    assert response.json() == {"id": work.pk, "name": "Work"}
    work.refresh_from_db()
    assert work.name == "Work"
    assert owned_names(owner) == ["Home", "Work"]


@pytest.mark.django_db
def test_r3_patch_to_own_current_name_with_whitespace_returns_200(owner, owner_client):
    work = Tag.objects.create(user=owner, name="Work")

    response = owner_client.patch(f"/api/tags/{work.pk}/", {"name": " Work "}, format="json")

    assert response.status_code == 200
    assert response.json() == {"id": work.pk, "name": "Work"}
    work.refresh_from_db()
    assert work.name == "Work"


@pytest.mark.django_db
def test_r3_put_to_unowned_name_returns_200_and_renames(owner, owner_client):
    home = Tag.objects.create(user=owner, name="Home")

    response = owner_client.put(f"/api/tags/{home.pk}/", {"name": "Garden"}, format="json")

    assert response.status_code == 200
    assert response.json() == {"id": home.pk, "name": "Garden"}
    home.refresh_from_db()
    assert home.name == "Garden"


@pytest.mark.django_db
def test_r3_patch_to_name_owned_only_by_other_user_returns_200(owner, owner_client, other_user):
    home = Tag.objects.create(user=owner, name="Home")
    foreign = Tag.objects.create(user=other_user, name="Work")

    response = owner_client.patch(f"/api/tags/{home.pk}/", {"name": "Work"}, format="json")

    assert response.status_code == 200
    home.refresh_from_db()
    foreign.refresh_from_db()
    assert home.name == "Work"
    assert home.user_id == owner.pk
    assert foreign.name == "Work"
    assert foreign.user_id == other_user.pk


@pytest.mark.django_db
def test_r3_patch_to_case_variant_of_other_owned_name_returns_200(owner, owner_client):
    work = Tag.objects.create(user=owner, name="Work")
    home = Tag.objects.create(user=owner, name="Home")

    response = owner_client.patch(f"/api/tags/{home.pk}/", {"name": "work"}, format="json")

    assert response.status_code == 200
    home.refresh_from_db()
    work.refresh_from_db()
    assert home.name == "work"
    assert work.name == "Work"
