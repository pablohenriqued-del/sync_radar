# Showcase PPTX export endpoint tests (GET /api/showcase.pptx)
import io
import os
import zipfile

import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL").rstrip("/")
PPTX_MIME = "application/vnd.openxmlformats-officedocument.presentationml.presentation"


@pytest.fixture(scope="module")
def resp():
    r = requests.get(f"{BASE_URL}/api/showcase.pptx", timeout=60)
    return r


class TestShowcasePptx:
    def test_status_200(self, resp):
        assert resp.status_code == 200

    def test_content_type(self, resp):
        assert resp.headers.get("content-type", "").startswith(PPTX_MIME)

    def test_content_disposition(self, resp):
        cd = resp.headers.get("content-disposition", "")
        assert "attachment" in cd
        assert 'filename="sync-radar-showcase.pptx"' in cd

    def test_body_size(self, resp):
        assert len(resp.content) > 1_000_000

    def test_zip_signature(self, resp):
        assert resp.content[:2] == b"PK"

    def test_valid_pptx_structure(self, resp):
        z = zipfile.ZipFile(io.BytesIO(resp.content))
        names = z.namelist()
        assert "[Content_Types].xml" in names
        assert "ppt/presentation.xml" in names
        slides = [n for n in names if n.startswith("ppt/slides/slide") and n.endswith(".xml")]
        assert len(slides) == 20

    def test_python_pptx_opens_and_portuguese(self, resp):
        pptx = pytest.importorskip("pptx")
        prs = pptx.Presentation(io.BytesIO(resp.content))
        assert len(prs.slides) == 20
        text = " ".join(
            sh.text_frame.text for s in prs.slides for sh in s.shapes if sh.has_text_frame
        ).lower()
        # Portuguese markers
        assert any(w in text for w in ["ção", "você", " de ", " para "])

    def test_head_or_range_not_500(self):
        r = requests.head(f"{BASE_URL}/api/showcase.pptx", timeout=30)
        assert r.status_code < 500
