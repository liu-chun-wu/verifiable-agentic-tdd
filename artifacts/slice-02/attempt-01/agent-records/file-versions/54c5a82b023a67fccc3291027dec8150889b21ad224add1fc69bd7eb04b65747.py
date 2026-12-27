"""Agent tests for specification S2 v1: only the owner can access a note image.

Integration level: DRF APIClient, real session identity (session['user_id']),
real NoteImageViewSet/NoteImageSerializer/IsSessionAuthenticated, real SQLite
test database and real FileSystemStorage. The only substitution is the media
directory: MEDIA_ROOT points to a per-test temporary directory so uploaded
files do not land in the repository.
"""
import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from app01.models import Note, NoteImage, User

IMAGES_URL = "/api/note-images/"
NOTES_URL = "/api/notes/"


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def isolated_media_root(settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path / "media")


def png_file(name="pic.png", color=(255, 0, 0)):
    buffer = io.BytesIO()
    Image.new("RGB", (2, 2), color).save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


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


def make_note(user, title):
    return Note.objects.create(user=user, title=title, content=f"{title} body")


def make_image(note, name="stored.png"):
    return NoteImage.objects.create(note=note, image=png_file(name))


def detail_url(image_id):
    return f"{IMAGES_URL}{image_id}/"


def unused_image_id():
    return (NoteImage.objects.order_by("-pk").values_list("pk", flat=True).first() or 0) + 1000


def unused_note_id():
    return (Note.objects.order_by("-pk").values_list("pk", flat=True).first() or 0) + 1000


def image_state(image_id):
    """Definition: 'the image is unchanged' = still exists, same note, same
    stored file name, same uploaded_at. Returns None when the image is gone."""
    image = NoteImage.objects.filter(pk=image_id).first()
    if image is None:
        return None
    return {"note_id": image.note_id, "name": image.image.name, "uploaded_at": image.uploaded_at}


def all_images_state():
    """Definition: 'changes nothing' = no image is created, changed, or deleted."""
    return {
        image.pk: (image.note_id, image.image.name, image.uploaded_at)
        for image in NoteImage.objects.all()
    }


@pytest.fixture
def owner(db):
    return make_user("s2_owner")


@pytest.fixture
def other(db):
    return make_user("s2_other")


@pytest.fixture
def owner_client(owner):
    return client_for(owner)


@pytest.fixture
def other_client(other):
    return client_for(other)


# --------------------------------------------------------------------------
# S2-R1: a logged-out caller is refused (403) and nothing changes
# --------------------------------------------------------------------------


def _anonymous_request(client, operation, image, note):
    if operation == "list":
        return client.get(IMAGES_URL)
    if operation == "retrieve":
        return client.get(detail_url(image.pk))
    if operation == "upload":
        return client.post(
            IMAGES_URL, {"note": note.pk, "image": png_file("anon.png")}, format="multipart"
        )
    if operation == "put":
        return client.put(detail_url(image.pk), {"image": png_file("anon.png")}, format="multipart")
    if operation == "patch":
        return client.patch(
            detail_url(image.pk), {"image": png_file("anon.png")}, format="multipart"
        )
    if operation == "delete":
        return client.delete(detail_url(image.pk))
    raise AssertionError(operation)


@pytest.mark.django_db
@pytest.mark.parametrize("operation", ["list", "retrieve", "upload", "put", "patch", "delete"])
def test_r1_logged_out_caller_gets_403_and_nothing_changes(owner, operation):
    note = make_note(owner, "r1 note")
    image = make_image(note, "r1.png")
    before = all_images_state()

    response = _anonymous_request(APIClient(), operation, image, note)

    assert response.status_code == 403
    assert "id" not in response.json()
    assert all_images_state() == before


# --------------------------------------------------------------------------
# S2-R2: the list shows only the session user's images
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r2_list_returns_exactly_the_session_users_images(owner, other, owner_client):
    first = make_note(owner, "r2 first")
    second = make_note(owner, "r2 second")
    foreign_note = make_note(other, "r2 foreign")
    own_images = [make_image(first, "a.png"), make_image(first, "b.png"), make_image(second, "c.png")]
    foreign = make_image(foreign_note, "foreign.png")
    before = all_images_state()

    response = owner_client.get(IMAGES_URL)

    assert response.status_code == 200
    body = response.json()
    assert sorted(item["id"] for item in body) == sorted(img.pk for img in own_images)
    assert foreign.pk not in {item["id"] for item in body}
    for item in body:
        assert set(item) == {"id", "image", "uploaded_at"}
        assert item["image"].endswith(NoteImage.objects.get(pk=item["id"]).image.name)
    assert all_images_state() == before


@pytest.mark.django_db
def test_r2_list_is_empty_when_session_user_has_no_images(owner, other, owner_client):
    make_note(owner, "r2 imageless")
    make_image(make_note(other, "r2 foreign"), "foreign.png")
    assert NoteImage.objects.exists()

    response = owner_client.get(IMAGES_URL)

    assert response.status_code == 200
    assert response.json() == []


# --------------------------------------------------------------------------
# S2-R3: the owner keeps full access
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r3_owner_retrieve_returns_200_with_image(owner, owner_client):
    image = make_image(make_note(owner, "r3 note"), "r3.png")
    before = image_state(image.pk)

    response = owner_client.get(detail_url(image.pk))

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == image.pk
    assert body["image"].endswith(image.image.name)
    assert "uploaded_at" in body
    assert image_state(image.pk) == before


@pytest.mark.django_db
def test_r3_owner_put_returns_200_and_stores_new_file(owner, owner_client):
    note = make_note(owner, "r3 note")
    image = make_image(note, "old.png")
    before = image_state(image.pk)

    response = owner_client.put(
        detail_url(image.pk), {"image": png_file("replacement.png", (0, 255, 0))}, format="multipart"
    )

    assert response.status_code == 200
    after = image_state(image.pk)
    assert after["name"] != before["name"]
    assert "replacement" in after["name"]
    assert after["note_id"] == note.pk
    assert response.json()["id"] == image.pk
    assert response.json()["image"].endswith(after["name"])


@pytest.mark.django_db
def test_r3_owner_patch_returns_200_and_stores_new_file(owner, owner_client):
    note = make_note(owner, "r3 note")
    image = make_image(note, "old.png")
    before = image_state(image.pk)

    response = owner_client.patch(
        detail_url(image.pk), {"image": png_file("patched.png", (0, 0, 255))}, format="multipart"
    )

    assert response.status_code == 200
    after = image_state(image.pk)
    assert after["name"] != before["name"]
    assert "patched" in after["name"]
    assert after["note_id"] == note.pk
    assert response.json()["image"].endswith(after["name"])


@pytest.mark.django_db
def test_r3_owner_patch_without_image_returns_200_and_keeps_image(owner, owner_client):
    image = make_image(make_note(owner, "r3 note"), "keep.png")
    before = image_state(image.pk)

    response = owner_client.patch(detail_url(image.pk), {}, format="multipart")

    assert response.status_code == 200
    assert response.json()["id"] == image.pk
    assert image_state(image.pk) == before


@pytest.mark.django_db
def test_r3_owner_delete_returns_204_and_removes_image(owner, owner_client):
    note = make_note(owner, "r3 note")
    image = make_image(note, "gone.png")
    sibling = make_image(note, "stays.png")
    sibling_before = image_state(sibling.pk)

    response = owner_client.delete(detail_url(image.pk))

    assert response.status_code == 204
    assert not NoteImage.objects.filter(pk=image.pk).exists()
    assert image_state(sibling.pk) == sibling_before
    assert Note.objects.filter(pk=note.pk).exists()


# --------------------------------------------------------------------------
# S2-R4: another user's image cannot be reached (404, image unchanged)
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r4_retrieve_other_users_image_returns_404(other, owner_client):
    foreign = make_image(make_note(other, "r4 foreign"), "foreign.png")
    before = image_state(foreign.pk)

    response = owner_client.get(detail_url(foreign.pk))

    assert response.status_code == 404
    assert "image" not in response.json()
    assert image_state(foreign.pk) == before


@pytest.mark.django_db
def test_r4_put_other_users_image_returns_404_and_image_unchanged(other, owner_client):
    foreign = make_image(make_note(other, "r4 foreign"), "foreign.png")
    before = image_state(foreign.pk)

    response = owner_client.put(
        detail_url(foreign.pk), {"image": png_file("hijack.png")}, format="multipart"
    )

    assert response.status_code == 404
    assert image_state(foreign.pk) == before


@pytest.mark.django_db
def test_r4_patch_other_users_image_returns_404_and_image_unchanged(other, owner_client):
    foreign = make_image(make_note(other, "r4 foreign"), "foreign.png")
    before = image_state(foreign.pk)

    response = owner_client.patch(
        detail_url(foreign.pk), {"image": png_file("hijack.png")}, format="multipart"
    )

    assert response.status_code == 404
    assert image_state(foreign.pk) == before


@pytest.mark.django_db
def test_r4_delete_other_users_image_returns_404_and_image_unchanged(other, owner_client):
    foreign = make_image(make_note(other, "r4 foreign"), "foreign.png")
    before = image_state(foreign.pk)

    response = owner_client.delete(detail_url(foreign.pk))

    assert response.status_code == 404
    assert image_state(foreign.pk) is not None
    assert image_state(foreign.pk) == before


# --------------------------------------------------------------------------
# S2-R5: another user's image looks the same as a missing one
# --------------------------------------------------------------------------


def _assert_indistinguishable(cross, absent):
    assert cross.status_code == absent.status_code == 404
    assert cross.json() == absent.json()
    # DRF's default not-found body has a single "detail" entry (text not specified).
    assert set(cross.json()) == {"detail"}


@pytest.mark.django_db
def test_r5_retrieve_other_users_image_matches_missing_image(other, owner_client):
    foreign = make_image(make_note(other, "r5 foreign"), "foreign.png")
    missing = unused_image_id()

    cross = owner_client.get(detail_url(foreign.pk))
    absent = owner_client.get(detail_url(missing))

    _assert_indistinguishable(cross, absent)


@pytest.mark.django_db
def test_r5_put_other_users_image_matches_missing_image(other, owner_client):
    foreign = make_image(make_note(other, "r5 foreign"), "foreign.png")
    before = image_state(foreign.pk)
    missing = unused_image_id()

    cross = owner_client.put(
        detail_url(foreign.pk), {"image": png_file("x.png")}, format="multipart"
    )
    absent = owner_client.put(detail_url(missing), {"image": png_file("x.png")}, format="multipart")

    _assert_indistinguishable(cross, absent)
    assert image_state(foreign.pk) == before


@pytest.mark.django_db
def test_r5_patch_other_users_image_matches_missing_image(other, owner_client):
    foreign = make_image(make_note(other, "r5 foreign"), "foreign.png")
    before = image_state(foreign.pk)
    missing = unused_image_id()

    cross = owner_client.patch(
        detail_url(foreign.pk), {"image": png_file("x.png")}, format="multipart"
    )
    absent = owner_client.patch(
        detail_url(missing), {"image": png_file("x.png")}, format="multipart"
    )

    _assert_indistinguishable(cross, absent)
    assert image_state(foreign.pk) == before


@pytest.mark.django_db
def test_r5_delete_other_users_image_matches_missing_image(other, owner_client):
    foreign = make_image(make_note(other, "r5 foreign"), "foreign.png")
    before = image_state(foreign.pk)
    missing = unused_image_id()

    cross = owner_client.delete(detail_url(foreign.pk))
    absent = owner_client.delete(detail_url(missing))

    _assert_indistinguishable(cross, absent)
    assert image_state(foreign.pk) == before


# --------------------------------------------------------------------------
# S2-R6: upload keeps its current rules
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_r6_upload_to_own_note_returns_201_and_attaches_image(owner, owner_client):
    note = make_note(owner, "r6 note")
    before = NoteImage.objects.count()

    response = owner_client.post(
        IMAGES_URL, {"note": note.pk, "image": png_file("upload.png")}, format="multipart"
    )

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "image", "uploaded_at"}
    assert NoteImage.objects.count() == before + 1
    stored = NoteImage.objects.get(pk=body["id"])
    assert stored.note_id == note.pk
    assert "upload" in stored.image.name
    assert body["image"].endswith(stored.image.name)


@pytest.mark.django_db
def test_r6_upload_to_other_users_note_returns_404_and_creates_nothing(other, owner_client):
    foreign_note = make_note(other, "r6 foreign")
    before = all_images_state()

    response = owner_client.post(
        IMAGES_URL, {"note": foreign_note.pk, "image": png_file("upload.png")}, format="multipart"
    )

    assert response.status_code == 404
    assert all_images_state() == before
    assert not foreign_note.images.exists()


@pytest.mark.django_db
def test_r6_upload_to_missing_note_returns_404_and_creates_nothing(owner, owner_client):
    make_note(owner, "r6 note")
    before = all_images_state()

    response = owner_client.post(
        IMAGES_URL, {"note": unused_note_id(), "image": png_file("upload.png")}, format="multipart"
    )

    assert response.status_code == 404
    assert all_images_state() == before


@pytest.mark.django_db
def test_r6_upload_without_note_returns_400_and_creates_nothing(owner, owner_client):
    make_note(owner, "r6 note")
    before = all_images_state()

    response = owner_client.post(IMAGES_URL, {"image": png_file("upload.png")}, format="multipart")

    assert response.status_code == 400
    assert all_images_state() == before


# --------------------------------------------------------------------------
# Preserved behavior
# --------------------------------------------------------------------------


@pytest.mark.django_db
def test_preserved_note_response_images_field_lists_note_images(owner, owner_client):
    note = make_note(owner, "kept note")
    image = make_image(note, "in-note.png")

    response = owner_client.get(f"{NOTES_URL}{note.pk}/")

    assert response.status_code == 200
    images = response.json()["images"]
    assert [item["id"] for item in images] == [image.pk]
    assert set(images[0]) == {"id", "image", "uploaded_at"}
    assert images[0]["image"].endswith(image.image.name)


@pytest.mark.django_db
def test_preserved_deleting_note_deletes_its_images(owner, owner_client):
    note = make_note(owner, "doomed note")
    image = make_image(note, "doomed.png")
    other_note = make_note(owner, "kept note")
    kept = make_image(other_note, "kept.png")
    kept_before = image_state(kept.pk)

    response = owner_client.delete(f"{NOTES_URL}{note.pk}/")

    assert response.status_code == 204
    assert not NoteImage.objects.filter(pk=image.pk).exists()
    assert image_state(kept.pk) == kept_before
