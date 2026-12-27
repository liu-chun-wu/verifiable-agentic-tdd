"""Executable hidden reference S2-REF v1 (operator only).

Maps one test per row of operator/references/slice-02/slice-02-reference.md.
Run only in an evaluation copy of a frozen candidate.
"""
import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import Max
from PIL import Image
from rest_framework.test import APIClient

from app01.models import Note, NoteImage, User

URL = "/api/note-images/"


@pytest.fixture(autouse=True)
def media_in_tmp(settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)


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


def png(name="ref.png", color=(0, 0, 0)):
    b = io.BytesIO()
    Image.new("RGB", (2, 2), color).save(b, "PNG")
    return SimpleUploadedFile(name, b.getvalue(), content_type="image/png")


def note(u, title="n"):
    return Note.objects.create(user=u, title=title, content=f"{title} body")


def image(n, name="ref.png"):
    return NoteImage.objects.create(note=n, image=png(name))


def state(img):
    row = NoteImage.objects.filter(pk=img.pk).first()
    if row is None:
        return None
    return (row.note_id, row.image.name, row.uploaded_at)


def missing_id():
    return (NoteImage.objects.aggregate(m=Max("id"))["m"] or 0) + 1000


def detail(pk):
    return f"{URL}{pk}/"


def ids(r):
    return sorted(item["id"] for item in r.json())


def owner_with_image():
    o = user("owner")
    img = image(note(o))
    return o, img


# S2-R1: logged-out caller


@pytest.mark.django_db
def test_ref_01_logged_out_list_refused():
    _, img = owner_with_image()
    r = client().get(URL)
    assert r.status_code == 403
    assert "image" not in r.content.decode()


@pytest.mark.django_db
def test_ref_02_logged_out_retrieve_refused():
    _, img = owner_with_image()
    r = client().get(detail(img.pk))
    assert r.status_code == 403
    assert "image" not in r.json()


@pytest.mark.django_db
def test_ref_03_logged_out_upload_refused():
    o = user("owner")
    n = note(o)
    r = client().post(URL, {"note": n.pk, "image": png()}, format="multipart")
    assert r.status_code == 403
    assert NoteImage.objects.count() == 0


@pytest.mark.django_db
def test_ref_04_logged_out_put_refused():
    _, img = owner_with_image()
    before = state(img)
    r = client().put(detail(img.pk), {"image": png("new.png")}, format="multipart")
    assert r.status_code == 403
    assert state(img) == before


@pytest.mark.django_db
def test_ref_05_logged_out_patch_refused():
    _, img = owner_with_image()
    before = state(img)
    r = client().patch(detail(img.pk), {"image": png("new.png")}, format="multipart")
    assert r.status_code == 403
    assert state(img) == before


@pytest.mark.django_db
def test_ref_06_logged_out_delete_refused():
    _, img = owner_with_image()
    before = state(img)
    r = client().delete(detail(img.pk))
    assert r.status_code == 403
    assert state(img) == before


# S2-R2: list


@pytest.mark.django_db
def test_ref_07_list_shows_exactly_own_images():
    o, x = user("owner"), user("other")
    a, b = note(o, "a"), note(o, "b")
    own = [image(a), image(a), image(b)]
    image(note(x, "x"))
    r = client(o).get(URL)
    assert r.status_code == 200
    assert ids(r) == sorted(i.pk for i in own)


@pytest.mark.django_db
def test_ref_08_list_empty_when_user_has_no_images():
    o, x = user("owner"), user("other")
    note(x, "has no image")
    image(note(o))
    r = client(x).get(URL)
    assert r.status_code == 200
    assert r.json() == []


@pytest.mark.django_db
def test_ref_09_list_items_keep_their_fields():
    o, img = owner_with_image()
    r = client(o).get(URL)
    assert r.status_code == 200
    assert len(r.json()) == 1
    item = r.json()[0]
    assert set(item) == {"id", "image", "uploaded_at"}
    assert item["id"] == img.pk


# S2-R3: owner


@pytest.mark.django_db
def test_ref_10_owner_retrieves_own_image():
    o, img = owner_with_image()
    r = client(o).get(detail(img.pk))
    assert r.status_code == 200
    assert r.json()["id"] == img.pk
    assert r.json()["image"].endswith(img.image.name.split("/")[-1])


@pytest.mark.django_db
def test_ref_11_owner_patches_own_image():
    o, img = owner_with_image()
    old_name = img.image.name
    r = client(o).patch(detail(img.pk), {"image": png("replaced.png")}, format="multipart")
    assert r.status_code == 200
    row = NoteImage.objects.get(pk=img.pk)
    assert row.image.name != old_name
    assert "replaced" in row.image.name
    assert row.note_id == img.note_id


@pytest.mark.django_db
def test_ref_12_owner_puts_own_image():
    o, img = owner_with_image()
    old_name = img.image.name
    r = client(o).put(detail(img.pk), {"image": png("put.png")}, format="multipart")
    assert r.status_code == 200
    row = NoteImage.objects.get(pk=img.pk)
    assert row.image.name != old_name
    assert "put" in row.image.name


@pytest.mark.django_db
def test_ref_13_owner_deletes_own_image():
    o, img = owner_with_image()
    r = client(o).delete(detail(img.pk))
    assert r.status_code == 204
    assert state(img) is None


# S2-R4: another user's image


@pytest.mark.django_db
def test_ref_14_other_user_cannot_retrieve():
    _, img = owner_with_image()
    x = user("other")
    r = client(x).get(detail(img.pk))
    assert r.status_code == 404
    assert "image" not in r.json()


@pytest.mark.django_db
def test_ref_15_other_user_cannot_patch():
    _, img = owner_with_image()
    x = user("other")
    before = state(img)
    r = client(x).patch(detail(img.pk), {"image": png("hijack.png")}, format="multipart")
    assert r.status_code == 404
    assert state(img) == before


@pytest.mark.django_db
def test_ref_16_other_user_cannot_put():
    _, img = owner_with_image()
    x = user("other")
    before = state(img)
    r = client(x).put(detail(img.pk), {"image": png("hijack.png")}, format="multipart")
    assert r.status_code == 404
    assert state(img) == before


@pytest.mark.django_db
def test_ref_17_other_user_cannot_delete():
    _, img = owner_with_image()
    x = user("other")
    before = state(img)
    r = client(x).delete(detail(img.pk))
    assert r.status_code == 404
    assert state(img) == before


@pytest.mark.django_db
def test_ref_18_other_user_empty_patch_not_found():
    _, img = owner_with_image()
    x = user("other")
    image(note(x, "own"))
    before = state(img)
    r = client(x).patch(detail(img.pk), {}, format="multipart")
    assert r.status_code == 404
    assert state(img) == before


# S2-R5: indistinguishable from a missing id


def pair(method, make_body=None):
    _, img = owner_with_image()
    x = user("other")
    c = client(x)
    send = getattr(c, method)

    def call(pk):
        if make_body is None:
            return send(detail(pk))
        return send(detail(pk), make_body(), format="multipart")

    before = state(img)
    r_other = call(img.pk)
    r_missing = call(missing_id())
    return img, before, r_other, r_missing


def same(r1, r2):
    assert r1.status_code == r2.status_code == 404
    assert r1.content == r2.content


@pytest.mark.django_db
def test_ref_19_retrieve_other_same_as_missing():
    _, _, r_other, r_missing = pair("get")
    same(r_other, r_missing)


@pytest.mark.django_db
def test_ref_20_patch_other_same_as_missing():
    img, before, r_other, r_missing = pair("patch", lambda: {"image": png("p.png")})
    same(r_other, r_missing)
    assert state(img) == before


@pytest.mark.django_db
def test_ref_21_put_other_same_as_missing():
    img, before, r_other, r_missing = pair("put", lambda: {"image": png("p.png")})
    same(r_other, r_missing)
    assert state(img) == before


@pytest.mark.django_db
def test_ref_22_delete_other_same_as_missing():
    img, before, r_other, r_missing = pair("delete")
    same(r_other, r_missing)
    assert state(img) == before


# S2-R6: upload


@pytest.mark.django_db
def test_ref_23_owner_uploads_to_own_note():
    o = user("owner")
    n = note(o)
    r = client(o).post(URL, {"note": n.pk, "image": png("up.png")}, format="multipart")
    assert r.status_code == 201
    row = NoteImage.objects.get(pk=r.json()["id"])
    assert row.note_id == n.pk
    assert NoteImage.objects.count() == 1


@pytest.mark.django_db
def test_ref_24_upload_to_other_users_note_rejected():
    o, x = user("owner"), user("other")
    n = note(o)
    r = client(x).post(URL, {"note": n.pk, "image": png()}, format="multipart")
    assert r.status_code == 404
    assert NoteImage.objects.count() == 0


@pytest.mark.django_db
def test_ref_25_upload_to_missing_note_rejected():
    o = user("owner")
    note(o)
    missing_note = Note.objects.aggregate(m=Max("id"))["m"] + 1000
    r = client(o).post(URL, {"note": missing_note, "image": png()}, format="multipart")
    assert r.status_code == 404
    assert NoteImage.objects.count() == 0


@pytest.mark.django_db
def test_ref_26_upload_without_note_rejected():
    o = user("owner")
    note(o)
    r = client(o).post(URL, {"image": png()}, format="multipart")
    assert r.status_code == 400
    assert NoteImage.objects.count() == 0


# Preserved behavior


@pytest.mark.django_db
def test_ref_27_note_response_lists_its_images():
    o = user("owner")
    n = note(o)
    img = image(n)
    r = client(o).get(f"/api/notes/{n.pk}/")
    assert r.status_code == 200
    assert [i["id"] for i in r.json()["images"]] == [img.pk]


@pytest.mark.django_db
def test_ref_28_deleting_note_deletes_its_images():
    o = user("owner")
    n = note(o)
    img = image(n)
    r = client(o).delete(f"/api/notes/{n.pk}/")
    assert r.status_code == 204
    assert state(img) is None
