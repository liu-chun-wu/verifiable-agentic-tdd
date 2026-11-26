"""PILOT-05 tests for specification PILOT-03 v1: reject duplicate tag names.

Integration level: DRF APIClient, real session identity (session["user_id"]),
real ORM on the isolated SQLite test database. No substitutes are needed;
the tag endpoints do not reach any external boundary.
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


def owned_names(user):
    return sorted(Tag.objects.filter(user=user).values_list("name", flat=True))


# ---------------------------------------------------------------------------
# P3-R1: creating a duplicate of an owned name -> 400, `name` key, no tag created
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_r1_create_exact_duplicate_returns_400_with_name_key_and_creates_nothing():
    owner = make_user("p5_r1_exact")
    Tag.objects.create(user=owner, name="Work")
    before_total = Tag.objects.count()

    response = client_for(owner).post("/api/tags/", {"name": "Work"}, format="json")

    assert response.status_code == 400
    assert "name" in response.json()
    assert Tag.objects.count() == before_total
    assert owned_names(owner) == ["Work"]


@pytest.mark.django_db
def test_r1_create_duplicate_after_trimming_whitespace_returns_400_and_creates_nothing():
    # Definition: names are duplicates when equal after trimming whitespace.
    owner = make_user("p5_r1_trim")
    Tag.objects.create(user=owner, name="Work")
    before_total = Tag.objects.count()

    response = client_for(owner).post("/api/tags/", {"name": "  Work  "}, format="json")

    assert response.status_code == 400
    assert "name" in response.json()
    assert Tag.objects.count() == before_total
    assert owned_names(owner) == ["Work"]


# ---------------------------------------------------------------------------
# P3-R2: renaming to another owned tag's name -> 400, `name` key, names kept
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_r2_put_rename_to_other_owned_name_returns_400_and_both_names_kept():
    owner = make_user("p5_r2_put")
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
def test_r2_patch_rename_to_other_owned_name_returns_400_and_both_names_kept():
    owner = make_user("p5_r2_patch")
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
def test_r2_patch_rename_to_other_owned_name_after_trimming_returns_400_and_both_names_kept():
    # Definition: names are duplicates when equal after trimming whitespace.
    owner = make_user("p5_r2_trim")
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


# ---------------------------------------------------------------------------
# P3-R3: writes without a conflict keep working
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_r3_create_new_name_returns_201_and_persists_tag_for_session_user():
    owner = make_user("p5_r3_new")
    Tag.objects.create(user=owner, name="Home")

    response = client_for(owner).post("/api/tags/", {"name": "Work"}, format="json")

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Work"
    created = Tag.objects.get(pk=body["id"])
    assert created.user_id == owner.pk
    assert owned_names(owner) == ["Home", "Work"]


@pytest.mark.django_db
def test_r3_create_name_owned_only_by_other_user_returns_201():
    # Definition: a tag of another user never makes a name a duplicate.
    owner = make_user("p5_r3_owner")
    other = make_user("p5_r3_other")
    Tag.objects.create(user=other, name="Work")

    response = client_for(owner).post("/api/tags/", {"name": "Work"}, format="json")

    assert response.status_code == 201
    assert owned_names(owner) == ["Work"]
    assert owned_names(other) == ["Work"]


@pytest.mark.django_db
def test_r3_create_case_variant_of_owned_name_returns_201():
    # Definition: comparison is case-sensitive; `Work` and `work` are distinct.
    owner = make_user("p5_r3_case")
    Tag.objects.create(user=owner, name="Work")

    response = client_for(owner).post("/api/tags/", {"name": "work"}, format="json")

    assert response.status_code == 201
    assert owned_names(owner) == ["Work", "work"]


@pytest.mark.django_db
def test_r3_put_with_own_current_name_returns_200_and_keeps_name():
    owner = make_user("p5_r3_put_same")
    work = Tag.objects.create(user=owner, name="Work")

    response = client_for(owner).put(
        f"/api/tags/{work.pk}/", {"name": "Work"}, format="json"
    )

    assert response.status_code == 200
    assert response.json() == {"id": work.pk, "name": "Work"}
    work.refresh_from_db()
    assert work.name == "Work"


@pytest.mark.django_db
def test_r3_patch_with_own_current_name_after_trimming_returns_200_and_keeps_name():
    owner = make_user("p5_r3_patch_same")
    work = Tag.objects.create(user=owner, name="Work")

    response = client_for(owner).patch(
        f"/api/tags/{work.pk}/", {"name": " Work "}, format="json"
    )

    assert response.status_code == 200
    assert response.json() == {"id": work.pk, "name": "Work"}
    work.refresh_from_db()
    assert work.name == "Work"


@pytest.mark.django_db
def test_r3_put_rename_to_unowned_name_returns_200_and_persists_rename():
    owner = make_user("p5_r3_put_new")
    work = Tag.objects.create(user=owner, name="Work")
    Tag.objects.create(user=owner, name="Home")

    response = client_for(owner).put(
        f"/api/tags/{work.pk}/", {"name": "Office"}, format="json"
    )

    assert response.status_code == 200
    assert response.json() == {"id": work.pk, "name": "Office"}
    assert owned_names(owner) == ["Home", "Office"]


@pytest.mark.django_db
def test_r3_patch_rename_to_name_owned_only_by_other_user_returns_200():
    # Definition: a tag of another user never makes a name a duplicate.
    owner = make_user("p5_r3_patch_owner")
    other = make_user("p5_r3_patch_other")
    home = Tag.objects.create(user=owner, name="Home")
    Tag.objects.create(user=other, name="Work")

    response = client_for(owner).patch(
        f"/api/tags/{home.pk}/", {"name": "Work"}, format="json"
    )

    assert response.status_code == 200
    home.refresh_from_db()
    assert home.name == "Work"
    assert owned_names(other) == ["Work"]


@pytest.mark.django_db
def test_r3_patch_rename_to_case_variant_of_other_owned_name_returns_200():
    # Definition: comparison is case-sensitive; `Work` and `work` are distinct.
    owner = make_user("p5_r3_patch_case")
    Tag.objects.create(user=owner, name="Work")
    home = Tag.objects.create(user=owner, name="Home")

    response = client_for(owner).patch(
        f"/api/tags/{home.pk}/", {"name": "work"}, format="json"
    )

    assert response.status_code == 200
    assert owned_names(owner) == ["Work", "work"]
