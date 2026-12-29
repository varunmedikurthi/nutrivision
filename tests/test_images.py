import io
import os
import pytest
from PIL import Image
from app.services import images, portion
from conftest import picture
import numpy as np


class Up(io.BytesIO):
    def __init__(self, data, filename):
        super().__init__(data)
        self.filename, self.file = filename, self


def test_accepts_jpg_and_png():
    assert images.read_upload(Up(picture().read(), "a.JPG")).mode == "RGB"
    assert images.read_upload(Up(picture("PNG").read(), "a.png")).size == (320, 240)


@pytest.mark.parametrize("data,name", [(b"", "a.jpg"), (b"<?php echo 1;", "a.jpg"), (b"MZ" * 50, "a.exe"), (picture("GIF").read(), "a.jpg"),
                                       (picture().read(), "a.svg"), (picture(size=(20, 20)).read(), "a.jpg"), (picture().read()[:200], "cut.jpg")])
def test_rejects_bad_files(data, name):
    with pytest.raises(images.BadImage):
        images.read_upload(Up(data, name))


def test_metadata_is_removed(tmp_path):
    b = io.BytesIO()
    im = Image.new("RGB", (100, 100))
    ex = im.getexif()
    ex[0x010E] = "home address"
    im.save(b, "JPEG", exif=ex)
    name = images.store(images.read_upload(Up(b.getvalue(), "a.jpg")), tmp_path)
    assert len(Image.open(tmp_path / name).getexif()) == 0


def test_path_traversal_is_blocked():
    assert images.path_of("../../etc/passwd", "/x") is None


def test_sweep_keeps_saved_photos(tmp_path):
    a, b = images.store(Image.new("RGB", (80, 80)), tmp_path), images.store(Image.new("RGB", (80, 80)), tmp_path)
    [os.utime(tmp_path / n, (0, 0)) for n in (a, b)]
    images.sweep(tmp_path, {a}, 60)
    assert os.listdir(tmp_path) == [a]


def test_reference_weight():
    # A 20 x 20 cm food on a 40 cm wide photo is 400 cm2; at 0.5 g/cm2 that is 200 g.
    assert portion.from_reference(.25, 1000, 1000, [0, .5, 1, .5], 40, .5) == (200, 120, 280)
    with pytest.raises(ValueError):
        portion.from_reference(.25, 1000, 1000, [.5, .5, .5, .5], 40, .5)


def test_food_area_uses_only_the_box():
    m = np.zeros((28, 28))
    m[:14] = 1
    assert portion.food_area(m, [0, 0, 1, 1]) == pytest.approx(.5)
    assert portion.food_area(m, [0, 0, .5, .5]) == pytest.approx(.25)
