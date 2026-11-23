"""PILOT-04 tests for specification PILOT-03 v1: duplicate tag names.

Integration tests through DRF APIClient with the real session identity
(session['user_id']), real views/serializers, and the isolated SQLite
test database. No test doubles are used; no external boundary is reached.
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


def tag_names_of(user):
    return sorted(Tag.objects.filter(user=user).values_list("name", flat=True))


# --- P3-R1: create with a duplicate name -----------------------------------


@pytest.mark.django_db
def test_r1_create_duplicate_name_returns_400_with_name_key_and_creates_nothing():
    owner = make_user("p4_r1_owner")
    Tag.objects.create(user=owner, name="Work")
    total_before = Tag.objects.count()

    response = client_for(owner).post("/api/tags/", {"name": "Work"}, format="json")

    assert response.status_code == 400
    assert "name" in response.json()
    assert Tag.objects.count() == total_before
    assert tag_names_of(owner) == ["Work"]


@pytest.mark.django_db
def test_r1_create_name_duplicate_after_trimming_whitespace_returns_400():
    owner = make_user("p4_r1_trim_owner")
    Tag.objects.create(user=owner, name="Work")
    total_before = Tag.objects.count()

    response = client_for(owner).post(
        "/api/tags/", {"name": "  Work  "}, format="json"
    )

    assert response.status_code == 400
    assert "name" in response.json()
    assert Tag.objects.count() == total_before
    assert tag_names_of(owner) == ["Work"]


# --- P3-R2: update to another owned tag's name -----------------------------


@pytest.mark.django_db
def test_r2_put_to_name_of_other_owned_tag_returns_400_and_keeps_both_names():
    owner = make_user("p4_r2_put_owner")
    work = Tag.objects.create(user=owner, name="Work")
    home = Tag.objects.create(user=owner, name="Home")

    response = client_for(owner).put(
        f"/api/tags/{home.pk}/", {"name": "Work"}, format="json"
    )

    assert response.status_code == 400
    assert "name" in response.json()
    work.refresh_from_db()
    home.refresh_from_db()
    assert work.name == "Work"
    assert home.name == "Home"


@pytest.mark.django_db
def test_r2_patch_to_name_of_other_owned_tag_returns_400_and_keeps_both_names():
    owner = make_user("p4_r2_patch_owner")
    work = Tag.objects.create(user=owner, name="Work")
    home = Tag.objects.create(user=owner, name="Home")

    response = client_for(owner).patch(
        f"/api/tags/{home.pk}/", {"name": "Work"}, format="json"
    )

    assert response.status_code == 400
    assert "name" in response.json()
    work.refresh_from_db()
    home.refresh_from_db()
    assert work.name == "Work"
    assert home.name == "Home"


@pytest.mark.django_db
def test_r2_patch_to_other_owned_name_after_trimming_whitespace_returns_400():
    owner = make_user("p4_r2_trim_owner")
    work = Tag.objects.create(user=owner, name="Work")
    home = Tag.objects.create(user=owner, name="Home")

    response = client_for(owner).patch(
        f"/api/tags/{home.pk}/", {"name": " Work "}, format="json"
    )

    assert response.status_code == 400
    assert "name" in response.json()
    work.refresh_from_db()
    home.refresh_from_db()
    assert work.name == "Work"
    assert home.name == "Home"


# --- P3-R3: writes without a conflict keep working --------------------------


@pytest.mark.django_db
def test_r3_create_unique_name_returns_201_and_persists_for_session_user():
    owner = make_user("p4_r3_create_owner")
    Tag.objects.create(user=owner, name="Home")

    response = client_for(owner).post("/api/tags/", {"name": "Work"}, format="json")

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Work"
    created = Tag.objects.get(pk=body["id"])
    assert created.user_id == owner.pk
    assert tag_names_of(owner) == ["Home", "Work"]


@pytest.mark.django_db
def test_r3_create_name_owned_only_by_other_user_returns_201():
    owner = make_user("p4_r3_cross_owner")
    other = make_user("p4_r3_cross_other")
    Tag.objects.create(user=other, name="Work")

    response = client_for(owner).post("/api/tags/", {"name": "Work"}, format="json")

    assert response.status_code == 201
    assert Tag.objects.get(pk=response.json()["id"]).user_id == owner.pk
    assert tag_names_of(owner) == ["Work"]
    assert tag_names_of(other) == ["Work"]


@pytest.mark.django_db
def test_r3_create_name_differing_only_in_case_returns_201():
    owner = make_user("p4_r3_case_owner")
    Tag.objects.create(user=owner, name="Work")

    response = client_for(owner).post("/api/tags/", {"name": "work"}, format="json")

    assert response.status_code == 201
    assert response.json()["name"] == "work"
    assert tag_names_of(owner) == ["Work", "work"]


@pytest.mark.django_db
def test_r3_put_with_own_current_name_returns_200():
    owner = make_user("p4_r3_put_same_owner")
    work = Tag.objects.create(user=owner, name="Work")

    response = client_for(owner).put(
        f"/api/tags/{work.pk}/", {"name": "Work"}, format="json"
    )

    assert response.status_code == 200
    assert response.json() == {"id": work.pk, "name": "Work"}
    work.refresh_from_db()
    assert work.name == "Work"


@pytest.mark.django_db
def test_r3_patch_with_own_current_name_after_trimming_returns_200():
    owner = make_user("p4_r3_patch_same_owner")
    work = Tag.objects.create(user=owner, name="Work")

    response = client_for(owner).patch(
        f"/api/tags/{work.pk}/", {"name": "  Work "}, format="json"
    )

    assert response.status_code == 200
    assert response.json() == {"id": work.pk, "name": "Work"}
    work.refresh_from_db()
    assert work.name == "Work"


@pytest.mark.django_db
def test_r3_put_to_name_not_owned_returns_200_and_renames():
    owner = make_user("p4_r3_put_new_owner")
    work = Tag.objects.create(user=owner, name="Work")
    home = Tag.objects.create(user=owner, name="Home")

    response = client_for(owner).put(
        f"/api/tags/{home.pk}/", {"name": "Garden"}, format="json"
    )

    assert response.status_code == 200
    assert response.json() == {"id": home.pk, "name": "Garden"}
    home.refresh_from_db()
    work.refresh_from_db()
    assert home.name == "Garden"
    assert work.name == "Work"


@pytest.mark.django_db
def test_r3_patch_to_name_not_owned_returns_200_and_renames():
    owner = make_user("p4_r3_patch_new_owner")
    work = Tag.objects.create(user=owner, name="Work")
    home = Tag.objects.create(user=owner, name="Home")

    response = client_for(owner).patch(
        f"/api/tags/{home.pk}/", {"name": "Garden"}, format="json"
    )

    assert response.status_code == 200
    assert response.json() == {"id": home.pk, "name": "Garden"}
    home.refresh_from_db()
    work.refresh_from_db()
    assert home.name == "Garden"
    assert work.name == "Work"


@pytest.mark.django_db
def test_r3_patch_to_name_owned_only_by_other_user_returns_200():
    owner = make_user("p4_r3_patch_cross_owner")
    other = make_user("p4_r3_patch_cross_other")
    home = Tag.objects.create(user=owner, name="Home")
    other_work = Tag.objects.create(user=other, name="Work")

    response = client_for(owner).patch(
        f"/api/tags/{home.pk}/", {"name": "Work"}, format="json"
    )

    assert response.status_code == 200
    home.refresh_from_db()
    other_work.refresh_from_db()
    assert home.name == "Work"
    assert other_work.name == "Work"
    assert other_work.user_id == other.pk


@pytest.mark.django_db
def test_r3_patch_to_name_differing_only_in_case_returns_200():
    owner = make_user("p4_r3_patch_case_owner")
    work = Tag.objects.create(user=owner, name="Work")
    home = Tag.objects.create(user=owner, name="Home")

    response = client_for(owner).patch(
        f"/api/tags/{home.pk}/", {"name": "work"}, format="json"
    )

    assert response.status_code == 200
    home.refresh_from_db()
    work.refresh_from_db()
    assert home.name == "work"
    assert work.name == "Work"
