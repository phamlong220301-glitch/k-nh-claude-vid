import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "cong_cu"))
import kenh


class YeuCau:
    def __init__(self, kq): self.kq = kq
    def execute(self): return self.kq
    def next_chunk(self, num_retries=0): return None, self.kq


class DriveGia:
    def __init__(self): self.ban = {}; self.hong = False
    def files(self): return self
    def create(self, body, fields, media_body=None):
        if media_body is None:
            return YeuCau({"id": "thumuc"})
        assert body["parents"] == ["thumuc"]
        self.ban["d1"] = {"md5Checksum": "sai" if self.hong else kenh.md5(media_body), "trashed": False}
        return YeuCau({"id": "d1", "webViewLink": "https://drive/d1", **self.ban["d1"]})
    def get(self, fileId, fields): return YeuCau(self.ban[fileId])


class YoutubeGia:
    def videos(self): return self
    def insert(self, part, body, media_body):
        self.than = body
        return YeuCau({"id": "yt1"})


@pytest.fixture
def moi(tmp_path, monkeypatch):
    monkeypatch.setenv("KENH_DU_LIEU", str(tmp_path / "du-lieu"))
    goc = tmp_path / "Kết quả"; goc.mkdir()
    tep = goc / "v.mp4"; tep.write_bytes(b"noi dung")
    return SimpleNamespace(goc=goc, tep=tep, drive=DriveGia(), tmp=tmp_path)


def luu(m): return kenh.len_drive("V1", m.tep, m.drive, media=lambda t: t)
def dang_het():
    for n in kenh.NEN_TANG: kenh.ghi_dang("V1", n, "https://x")


def test_drive_sai_ma_bam_thi_khong_ghi_nhan(moi):
    moi.drive.hong = True
    with pytest.raises(kenh.Loi): luu(moi)
    assert not kenh.doc_so()["video"].get("V1", {}).get("drive_id")


def test_xem_truoc_khong_xoa_roi_xoa_that(moi):
    luu(moi); dang_het()
    assert len(kenh.don_may(moi.goc, drive=moi.drive)["video"]) == 1
    assert moi.tep.exists()
    kenh.don_may(moi.goc, xoa=True, drive=moi.drive)
    assert not moi.tep.exists()
    assert kenh.don_may(moi.goc, xoa=True, drive=moi.drive)["video"] == []


@pytest.mark.parametrize("truong_hop", ["thieu_nen_tang", "tep_doi", "drive_trong_thung_rac", "drive_loi", "ngoai_goc"])
def test_giu_tep_khi_chua_chac(moi, truong_hop):
    luu(moi)
    if truong_hop == "thieu_nen_tang":
        kenh.ghi_dang("V1", "TikTok", "https://x")
    else:
        dang_het()
    goc = moi.goc
    if truong_hop == "tep_doi": moi.tep.write_bytes(b"khac")
    if truong_hop == "drive_trong_thung_rac": moi.drive.ban["d1"]["trashed"] = True
    if truong_hop == "drive_loi": moi.drive.ban.clear()
    if truong_hop == "ngoai_goc": goc = moi.tmp / "khac"; goc.mkdir()
    kq = kenh.don_may(goc, xoa=True, drive=moi.drive)
    assert moi.tep.exists() and len(kq["giu_lai"]) == 1


def test_bo_nho_tam_chi_xoa_tep_cu(moi):
    tam = moi.tmp / "remotion-tmp"; tam.mkdir()
    cu, moi_tao = tam / "cu", tam / "moi"
    cu.write_text("a"); moi_tao.write_text("b")
    os.utime(cu, (time.time() - 200000,) * 2)
    kenh.don_may(moi.goc, tam, xoa=True)
    assert not cu.exists() and moi_tao.exists()
    with pytest.raises(kenh.Loi): kenh.don_may(moi.goc, moi.goc, xoa=True)


def test_khong_don_ca_o_dia(moi):
    with pytest.raises(kenh.Loi): kenh.don_may(Path(moi.goc.anchor), xoa=True)


def test_youtube_hen_gio_va_khong_tai_hai_lan(moi):
    luu(moi); yt = YoutubeGia()
    gio = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    kenh.len_youtube("V1", "T", "", [], gio, youtube=yt, media=lambda t: t)
    s = yt.than["status"]
    assert s["privacyStatus"] == "private" and s["publishAt"].endswith("Z")
    assert s["selfDeclaredMadeForKids"] is False
    with pytest.raises(kenh.Loi): kenh.len_youtube("V1", "T", "", [], gio, youtube=yt)


def test_gio_dang_can_mui_gio_va_o_tuong_lai():
    for g in ("2099-01-01T00:00:00", "2020-01-01T00:00:00+07:00"):
        with pytest.raises(kenh.Loi): kenh.doc_gio(g)


def test_so_lieu_youtube(moi):
    luu(moi)
    so = kenh.doc_so(); so["video"]["V1"]["youtube_id"] = "yt1"; kenh.ghi_so(so)
    yt = SimpleNamespace(videos=lambda: SimpleNamespace(list=lambda **k: YeuCau({"items": [
        {"id": "yt1", "statistics": {"viewCount": "9"}, "status": {"privacyStatus": "public"}}]})))
    pt = SimpleNamespace(reports=lambda: SimpleNamespace(query=lambda **k: YeuCau({"rows": [["yt1", 2, 31]]})))
    d = kenh.so_lieu_youtube(yt, pt)[0]
    assert (d["ma"], d["xem"], d["chia_se"], d["xem_trung_binh_giay"]) == ("V1", 9, 2, 31)


def test_video_khong_len_youtube_van_don_duoc(moi):
    luu(moi)
    for n in ("TikTok", "Instagram"): kenh.ghi_dang("V1", n, "https://x")
    assert kenh.don_may(moi.goc, xoa=True, drive=moi.drive)["video"] == [] and moi.tep.exists()
    kenh.chon_nen_tang("V1", ["TikTok", "Instagram"])
    with pytest.raises(kenh.Loi): kenh.len_youtube("V1", "T", "", [], "2099-01-01T00:00:00+07:00", youtube=YoutubeGia())
    kenh.don_may(moi.goc, xoa=True, drive=moi.drive)
    assert not moi.tep.exists()


def test_khong_bo_youtube_khi_da_tai_len(moi):
    luu(moi)
    so = kenh.doc_so(); so["video"]["V1"]["youtube_id"] = "yt1"; kenh.ghi_so(so)
    with pytest.raises(kenh.Loi): kenh.chon_nen_tang("V1", ["TikTok"])
