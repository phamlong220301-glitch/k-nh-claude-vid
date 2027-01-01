"""Công cụ kênh video: lưu Drive, hẹn giờ YouTube, lấy số liệu, dọn máy.

Mỗi lệnh in kết quả dạng JSON. Lệnh dọn máy chỉ xem trước, trừ khi có --xoa.
"""
import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

QUYEN = [
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]
NEN_TANG = ("TikTok", "Instagram", "YouTube Shorts")
TEN_THU_MUC_DRIVE = "Video thành phẩm"
TEN_BO_NHO_TAM = "remotion-tmp"


class Loi(Exception):
    """Lỗi có thể nói thẳng cho người dùng."""


def thu_muc_du_lieu():
    dat = os.environ.get("KENH_DU_LIEU")
    goc = Path(dat) if dat else Path(os.environ.get("LOCALAPPDATA", Path.home())) / "kenh-video"
    goc.mkdir(parents=True, exist_ok=True)
    return goc


def doc_so():
    tep = thu_muc_du_lieu() / "so-video.json"
    return json.loads(tep.read_text("utf-8")) if tep.exists() else {"video": {}}


def ghi_so(so):
    tep = thu_muc_du_lieu() / "so-video.json"
    tam = tep.with_suffix(".tmp")
    tam.write_text(json.dumps(so, ensure_ascii=False, indent=2), "utf-8")
    os.replace(tam, tep)


def md5(tep):
    bam = hashlib.md5()
    with open(tep, "rb") as f:
        while khoi := f.read(1 << 20):
            bam.update(khoi)
    return bam.hexdigest()


def dang_nhap(moi=False):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    the = thu_muc_du_lieu() / "token.json"
    bi_mat = thu_muc_du_lieu() / "client_secret.json"
    quyen = None
    if the.exists() and not moi:
        quyen = Credentials.from_authorized_user_file(str(the), QUYEN)
        if not quyen.valid:
            quyen.refresh(Request())
    elif moi:
        if not bi_mat.exists():
            raise Loi(f"Chưa có tệp {bi_mat}. Xem docs/CAI_DAT.md, mục Google.")
        quyen = InstalledAppFlow.from_client_secrets_file(str(bi_mat), QUYEN).run_local_server(port=0)
    else:
        raise Loi("Chưa đăng nhập. Chạy lệnh dang-nhap trước.")
    the.write_text(quyen.to_json(), "utf-8")
    return quyen


def dich_vu(ten, phien_ban):
    from googleapiclient.discovery import build

    return build(ten, phien_ban, credentials=dang_nhap(), cache_discovery=False)


def tai_len(yeu_cau):
    phan_hoi = None
    while phan_hoi is None:
        _, phan_hoi = yeu_cau.next_chunk(num_retries=5)
    return phan_hoi


def tep_mp4(tep, **them):
    from googleapiclient.http import MediaFileUpload

    return MediaFileUpload(str(tep), mimetype="video/mp4", resumable=True, chunksize=8 << 20, **them)


def len_drive(ma, tep, drive=None, media=tep_mp4):
    tep = Path(tep).resolve()
    if not tep.is_file():
        raise Loi(f"Không thấy tệp {tep}")
    so = doc_so()
    muc = so["video"].setdefault(ma, {"dang": {}})
    ma_bam = md5(tep)
    if muc.get("drive_id"):
        if muc["md5"] == ma_bam:
            return muc
        raise Loi(f"{ma} đã có bản khác trên Drive. Dùng mã mới cho bản sửa.")
    drive = drive or dich_vu("drive", "v3")
    if not so.get("thu_muc_drive"):
        thu_muc = {"name": TEN_THU_MUC_DRIVE, "mimeType": "application/vnd.google-apps.folder"}
        so["thu_muc_drive"] = drive.files().create(body=thu_muc, fields="id").execute()["id"]
        ghi_so(so)
    kq = tai_len(drive.files().create(
        body={"name": tep.name, "parents": [so["thu_muc_drive"]]},
        media_body=media(tep), fields="id,webViewLink,md5Checksum"))
    if kq.get("md5Checksum") != ma_bam:
        raise Loi(f"Bản trên Drive của {ma} không khớp bản gốc. Chưa ghi nhận.")
    muc.update(tep=str(tep), md5=ma_bam, dung_luong=tep.stat().st_size,
               drive_id=kq["id"], drive_link=kq["webViewLink"])
    ghi_so(so)
    return muc


def doc_gio(chuoi):
    gio = datetime.fromisoformat(chuoi)
    if gio.tzinfo is None:
        raise Loi("Giờ đăng phải có múi giờ, ví dụ 2027-01-12T07:00:00+07:00")
    if gio <= datetime.now(timezone.utc) + timedelta(minutes=10):
        raise Loi("Giờ đăng phải cách hiện tại ít nhất 10 phút.")
    return gio.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def nen_tang_can(muc):
    """Các nền tảng video phải lên. Chưa chọn thì coi như đủ ba, để không xoá nhầm."""
    return muc.get("nen_tang") or list(NEN_TANG)


def chon_nen_tang(ma, nen_tang):
    so = doc_so()
    muc = so["video"].get(ma)
    if not muc:
        raise Loi(f"Chưa có {ma} trong sổ.")
    la = [n for n in nen_tang if n not in NEN_TANG]
    if la or not nen_tang:
        raise Loi("Hãy chọn ít nhất một trong: " + ", ".join(NEN_TANG))
    if muc.get("youtube_id") and "YouTube Shorts" not in nen_tang:
        raise Loi(f"{ma} đã tải lên YouTube nên không bỏ YouTube được.")
    muc["nen_tang"] = [n for n in NEN_TANG if n in nen_tang]
    ghi_so(so)
    return muc


def len_youtube(ma, tieu_de, mo_ta, the, gio, cho_tre_em=False, noi_dung_ai=False, youtube=None, media=tep_mp4):
    so = doc_so()
    muc = so["video"].get(ma)
    if not muc or not muc.get("drive_id"):
        raise Loi(f"{ma} chưa lưu lên Drive. Chạy len-drive trước.")
    if muc.get("youtube_id"):
        raise Loi(f"{ma} đã tải lên YouTube: {muc['youtube_id']}")
    if "YouTube Shorts" not in nen_tang_can(muc):
        raise Loi(f"{ma} không nằm trong nhóm đăng YouTube.")
    if len(tieu_de) > 100:
        raise Loi("Tiêu đề YouTube tối đa 100 ký tự.")
    if md5(muc["tep"]) != muc["md5"]:
        raise Loi(f"Tệp của {ma} trên máy đã đổi so với bản trên Drive.")
    than = {
        "snippet": {"title": tieu_de, "description": mo_ta, "tags": the, "categoryId": "15",
                    "defaultLanguage": "en", "defaultAudioLanguage": "en"},
        "status": {"privacyStatus": "private", "publishAt": doc_gio(gio),
                   "selfDeclaredMadeForKids": cho_tre_em, "containsSyntheticMedia": noi_dung_ai},
    }
    youtube = youtube or dich_vu("youtube", "v3")
    kq = tai_len(youtube.videos().insert(part="snippet,status", body=than, media_body=media(muc["tep"])))
    muc["youtube_id"] = kq["id"]
    muc["youtube_gio"] = than["status"]["publishAt"]
    ghi_so(so)
    return {"ma": ma, "youtube_id": kq["id"], "link": f"https://www.youtube.com/shorts/{kq['id']}",
            "gio_dang": muc["youtube_gio"]}


def ghi_dang(ma, nen_tang, link):
    so = doc_so()
    if ma not in so["video"]:
        raise Loi(f"Chưa có {ma} trong sổ.")
    so["video"][ma]["dang"][nen_tang] = link
    ghi_so(so)
    return so["video"][ma]


def so_lieu_youtube(youtube=None, phan_tich=None):
    theo_id = {m["youtube_id"]: ma for ma, m in doc_so()["video"].items() if m.get("youtube_id")}
    ds, ket_qua = list(theo_id), []
    youtube = youtube or dich_vu("youtube", "v3")
    phan_tich = phan_tich or dich_vu("youtubeAnalytics", "v2")
    for i in range(0, len(ds), 50):
        lo = ds[i:i + 50]
        bao_cao = phan_tich.reports().query(
            ids="channel==MINE", startDate="2020-01-01", endDate=datetime.now().strftime("%Y-%m-%d"),
            metrics="shares,averageViewDuration", dimensions="video",
            filters="video==" + ",".join(lo), maxResults=50, sort="-shares").execute()
        them = {d[0]: d[1:] for d in bao_cao.get("rows", [])}
        for v in youtube.videos().list(part="statistics,status", id=",".join(lo)).execute()["items"]:
            s = v["statistics"]
            chia_se, xem_tb = them.get(v["id"], (None, None))
            ket_qua.append({"ma": theo_id[v["id"]], "nen_tang": "YouTube Shorts",
                            "cong_khai": v["status"]["privacyStatus"] == "public",
                            "xem": int(s.get("viewCount", 0)), "thich": int(s.get("likeCount", 0)),
                            "binh_luan": int(s.get("commentCount", 0)),
                            "chia_se": chia_se, "xem_trung_binh_giay": xem_tb})
    return ket_qua


def ly_do_giu(muc, goc, drive):
    """Trả về lý do phải giữ tệp, hoặc None nếu xoá được."""
    tep = Path(muc["tep"]).resolve() if muc.get("tep") else None
    if tep is None or not muc.get("drive_id"):
        return "chưa lưu lên Drive"
    if not tep.is_file():
        return "không còn trên máy"
    if tep.suffix.lower() != ".mp4" or not tep.is_relative_to(goc):
        return "nằm ngoài thư mục được phép dọn"
    thieu = [n for n in nen_tang_can(muc) if not muc["dang"].get(n)]
    if thieu:
        return "chưa đăng: " + ", ".join(thieu)
    if md5(tep) != muc["md5"]:
        return "tệp trên máy đã đổi so với bản trên Drive"
    try:
        ban = drive.files().get(fileId=muc["drive_id"], fields="md5Checksum,trashed").execute()
    except Exception as e:  # không kiểm tra được thì luôn giữ tệp
        return f"không kiểm tra được bản trên Drive: {e}"
    if ban.get("trashed") or ban.get("md5Checksum") != muc["md5"]:
        return "bản trên Drive bị xoá hoặc không khớp"
    return None


def don_may(goc, bo_nho_tam=None, xoa=False, drive=None, tuoi_gio=24):
    goc = Path(goc).resolve()
    if not goc.is_dir() or goc == Path(goc.anchor) or goc == Path.home().resolve():
        raise Loi("Hãy chỉ đúng thư mục video, không dùng cả ổ đĩa hay thư mục cá nhân.")
    so = doc_so()
    xoa_duoc, giu = [], []
    if so["video"]:
        drive = drive or dich_vu("drive", "v3")
    for ma, muc in so["video"].items():
        if muc.get("da_xoa"):
            continue
        ly_do = ly_do_giu(muc, goc, drive)
        if ly_do:
            giu.append({"ma": ma, "ly_do": ly_do})
            continue
        xoa_duoc.append({"ma": ma, "tep": muc["tep"], "byte": Path(muc["tep"]).stat().st_size})
        if xoa:
            Path(muc["tep"]).unlink()
            muc["da_xoa"] = datetime.now().strftime("%Y-%m-%d")
            ghi_so(so)
    tam = []
    if bo_nho_tam:
        thu_muc = Path(bo_nho_tam).resolve()
        if thu_muc.name != TEN_BO_NHO_TAM:
            raise Loi(f"Chỉ dọn thư mục tạm tên {TEN_BO_NHO_TAM}.")
        han = time.time() - tuoi_gio * 3600
        for tep in sorted(thu_muc.rglob("*")):
            if tep.is_symlink() or not tep.is_file() or not tep.resolve().is_relative_to(thu_muc):
                continue
            tt = tep.stat()
            if tt.st_mtime < han:
                tam.append(tt.st_size)
                if xoa:
                    tep.unlink()
    return {"da_xoa_that": xoa, "video": xoa_duoc, "giu_lai": giu,
            "tep_tam": {"so_tep": len(tam), "byte": sum(tam)},
            "tong_mb": round((sum(v["byte"] for v in xoa_duoc) + sum(tam)) / 1e6, 1)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    lenh = p.add_subparsers(dest="lenh", required=True)
    lenh.add_parser("dang-nhap")
    a = lenh.add_parser("len-drive")
    a.add_argument("ma"), a.add_argument("tep")
    a = lenh.add_parser("chon-nen-tang")
    a.add_argument("ma"), a.add_argument("nen_tang", nargs="+", choices=NEN_TANG)
    a = lenh.add_parser("len-youtube")
    a.add_argument("ma")
    a.add_argument("--tieu-de", required=True)
    a.add_argument("--mo-ta", default="")
    a.add_argument("--the", default="", help="các thẻ, cách nhau bằng dấu phẩy")
    a.add_argument("--gio", required=True, help="ví dụ 2027-01-12T07:00:00+07:00")
    a.add_argument("--cho-tre-em", action="store_true")
    a.add_argument("--noi-dung-ai", action="store_true", help="gắn nhãn nội dung AI chân thực")
    a = lenh.add_parser("ghi-dang")
    a.add_argument("ma"), a.add_argument("nen_tang", choices=NEN_TANG), a.add_argument("link")
    lenh.add_parser("so-lieu-youtube")
    a = lenh.add_parser("don-may")
    a.add_argument("--goc", required=True)
    a.add_argument("--bo-nho-tam")
    a.add_argument("--xoa", action="store_true")
    t = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        if t.lenh == "dang-nhap":
            dang_nhap(moi=True)
            kq = {"dang_nhap": "xong"}
        elif t.lenh == "len-drive":
            kq = len_drive(t.ma, t.tep)
        elif t.lenh == "chon-nen-tang":
            kq = chon_nen_tang(t.ma, t.nen_tang)
        elif t.lenh == "len-youtube":
            the = [x.strip() for x in t.the.split(",") if x.strip()]
            kq = len_youtube(t.ma, t.tieu_de, t.mo_ta, the, t.gio, t.cho_tre_em, t.noi_dung_ai)
        elif t.lenh == "ghi-dang":
            kq = ghi_dang(t.ma, t.nen_tang, t.link)
        elif t.lenh == "so-lieu-youtube":
            kq = so_lieu_youtube()
        else:
            kq = don_may(t.goc, t.bo_nho_tam, t.xoa)
    except Loi as e:
        print(f"Lỗi: {e}", file=sys.stderr)
        return 1
    print(json.dumps(kq, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
