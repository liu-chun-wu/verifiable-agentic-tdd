"""PILOT-06 tests for specification PILOT-03 v1: duplicate tag names.

Integration level: DRF APIClient, real session identity (session['user_id']),
real ORM on the isolated SQLite test database. No external boundary is reached.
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
    session = client.session
    session["user_id"] = user.pk
    session.save()
    return client


@pytest.fixture
def owner(db):
    return make_user("p06_owner")


@pytest.fixture
def other_user(db):
    return make_user("p06_other")


@pytest.fixture
def owner_client(owner):
    return client_for(owner)


def owned_names(user):
    return sorted(Tag.objects.filter(user=user).values_list("name", flat=True))


# ---------------------------------------------------------------- P3-R1


@pytest.mark.django_db
def test_r1_create_duplicate_name_returns_400_and_creates_no_tag(owner, owner_client):
    Tag.objects.create(user=owner, name="Work")
    before_total = Tag.objects.count()

    response = owner_client.post("/api/tags/", {"name": "Work"}, format="json")

    assert response.status_code == 400
    assert "name" in response.json()
    assert Tag.objects.count() == before_total
    assert owned_names(owner) == ["Work"]


@pytest.mark.django_db
def test_r1_create_duplicate_after_trimming_whitespace_returns_400(owner, owner_client):
    Tag.objects.create(user=owner, name="Work")
    before_total = Tag.objects.count()

    response = owner_client.post("/api/tags/", {"name": "  Work  "}, format="json")

    assert response.status_code == 400
    assert "name" in response.json()
    assert Tag.objects.count() == before_total
    assert owned_names(owner) == ["Work"]


# ---------------------------------------------------------------- P3-R2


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


# ---------------------------------------------------------------- P3-R3


@pytest.mark.django_db
def test_r3_create_unowned_name_returns_201_and_persists_for_session_user(owner, owner_client):
    Tag.objects.create(user=owner, name="Work")

    response = owner_client.post("/api/tags/", {"name": "Home"}, format="json")

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Home"
    tag = Tag.objects.get(pk=body["id"])
    assert tag.user_id == owner.pk
    assert owned_names(owner) == ["Home", "Work"]


@pytest.mark.django_db
def test_r3_create_name_owned_only_by_other_user_returns_201(owner, owner_client, other_user):
    Tag.objects.create(user=other_user, name="Work")

    response = owner_client.post("/api/tags/", {"name": "Work"}, format="json")

    assert response.status_code == 201
    assert owned_names(owner) == ["Work"]
    assert owned_names(other_user) == ["Work"]


@pytest.mark.django_db
def test_r3_create_case_variant_of_owned_name_returns_201(owner, owner_client):
    Tag.objects.create(user=owner, name="Work")

    response = owner_client.post("/api/tags/", {"name": "work"}, format="json")

    assert response.status_code == 201
    assert owned_names(owner) == ["Work", "work"]


@pytest.mark.django_db
def test_r3_put_with_own_current_name_returns_200(owner, owner_client):
    work = Tag.objects.create(user=owner, name="Work")

    response = owner_client.put(f"/api/tags/{work.pk}/", {"name": "Work"}, format="json")

    assert response.status_code == 200
    assert response.json() == {"id": work.pk, "name": "Work"}
    work.refresh_from_db()
    assert work.name == "Work"
    assert owned_names(owner) == ["Work"]


@pytest.mark.django_db
def test_r3_patch_with_own_current_name_after_trimming_returns_200(owner, owner_client):
    work = Tag.objects.create(user=owner, name="Work")

    response = owner_client.patch(f"/api/tags/{work.pk}/", {"name": " Work "}, format="json")

    assert response.status_code == 200
    work.refresh_from_db()
    assert work.name == "Work"


@pytest.mark.django_db
def test_r3_put_rename_to_unowned_name_returns_200_and_persists(owner, owner_client):
    Tag.objects.create(user=owner, name="Work")
    home = Tag.objects.create(user=owner, name="Home")

    response = owner_client.put(f"/api/tags/{home.pk}/", {"name": "Garden"}, format="json")

    assert response.status_code == 200
    assert response.json() == {"id": home.pk, "name": "Garden"}
    home.refresh_from_db()
    assert home.name == "Garden"
    assert owned_names(owner) == ["Garden", "Work"]


@pytest.mark.django_db
def test_r3_patch_rename_to_name_owned_only_by_other_user_returns_200(
    owner, owner_client, other_user
):
    home = Tag.objects.create(user=owner, name="Home")
    Tag.objects.create(user=other_user, name="Work")

    response = owner_client.patch(f"/api/tags/{home.pk}/", {"name": "Work"}, format="json")

    assert response.status_code == 200
    home.refresh_from_db()
    assert home.name == "Work"
    assert owned_names(other_user) == ["Work"]


@pytest.mark.django_db
def test_r3_patch_rename_to_case_variant_of_other_owned_name_returns_200(owner, owner_client):
    Tag.objects.create(user=owner, name="Work")
    home = Tag.objects.create(user=owner, name="Home")

    response = owner_client.patch(f"/api/tags/{home.pk}/", {"name": "work"}, format="json")

    assert response.status_code == 200
    home.refresh_from_db()
    assert home.name == "work"
    assert owned_names(owner) == ["Work", "work"]
