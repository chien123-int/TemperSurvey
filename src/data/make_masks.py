"""Sinh lại các file mặt nạ cho bài toán khôi phục (reconstruction).

Chạy từ gốc repo:

    python src/data/make_masks.py

Đầu vào: data/reconstruction/{train,valid,test}/clean.csv (không bị sửa).
Đầu ra (ghi đè):
    data/reconstruction/{split}/M1_sparse.csv, M2_3h.csv, M3_6h.csv, M4_12h.csv
    data/mask_ranges.csv, data/MASK_NOTES.md
    data/manifest.json (chỉ cập nhật phần mô tả mặt nạ)

Quy tắc (theo docs/DU_AN.md: đoạn che phải có dữ liệu ở hai phía, lưu hạt
giống để chạy lại):
  - M1_sparse: che 10% số giờ, từng điểm rời rạc (hai điểm che không liền
    nhau), không che giờ đầu và giờ cuối của tập.
  - M2_3h, M3_6h, M4_12h: các đoạn dài đúng 3, 6, 12 giờ. Cứ 480 giờ thì có
    30, 15, 8 đoạn, nên tỉ lệ che như nhau ở cả ba tập. Mỗi đoạn cách biên tập
    và cách đoạn bên cạnh ít nhất MIN_KNOWN giờ đã biết, nên không có đoạn chạm
    biên, không có hai đoạn dính hay sát nhau.
  - Vị trí được chọn ngẫu nhiên đều trong mọi cách xếp thoả các ràng buộc,
    với hạt giống riêng cho từng (tập, kịch bản) suy ra từ SEED.

Chỉ dùng thư viện chuẩn của Python.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

SEED = 20260403
MIN_KNOWN = 6            # số giờ đã biết tối thiểu ở biên tập và giữa hai đoạn
SPLITS = ["train", "valid", "test"]
EOL = "\r\n"             # giữ kết thúc dòng giống các file hiện có
MASK_HEADER = ("Date;Time;Temperature_2m;Cloud_cover (%);Relative_humidity_2m (%);"
               "Rain (mm);mask;temperature_original_scoring_only")

# tên kịch bản: (độ dài đoạn, số đoạn trên mỗi 480 giờ hoặc None, tỉ lệ điểm,
#                khoảng cách tối thiểu, khoảng cách tới biên)
SCENARIOS = {
    "M1_sparse": dict(length=1, per_480h=None, fraction=0.10, gap=1, margin=1),
    "M2_3h": dict(length=3, per_480h=30, fraction=None, gap=MIN_KNOWN, margin=MIN_KNOWN),
    "M3_6h": dict(length=6, per_480h=15, fraction=None, gap=MIN_KNOWN, margin=MIN_KNOWN),
    "M4_12h": dict(length=12, per_480h=8, fraction=None, gap=MIN_KNOWN, margin=MIN_KNOWN),
}


def place_blocks(n_hours: int, n_blocks: int, length: int, gap: int, margin: int,
                 rng: random.Random) -> list[int]:
    """Chọn ngẫu nhiên vị trí bắt đầu của n_blocks đoạn dài `length`.

    Ràng buộc: đoạn đầu bắt đầu ở chỉ số >= margin, đoạn cuối kết thúc ở chỉ số
    <= n_hours - 1 - margin, hai đoạn liên tiếp cách nhau >= gap giờ đã biết.
    Phần dư `free` được chia ngẫu nhiên vào n_blocks + 1 khe (cách "chia kẹo"),
    nên mọi cách xếp hợp lệ có xác suất như nhau.
    """
    free = n_hours - 2 * margin - n_blocks * length - (n_blocks - 1) * gap
    if free < 0:
        raise ValueError(f"Không xếp được {n_blocks} đoạn {length} giờ vào {n_hours} giờ.")
    picks = sorted(rng.sample(range(free + n_blocks), n_blocks))
    return [margin + (c - i) + i * (length + gap) for i, c in enumerate(picks)]


def n_blocks_for(scn: dict, n_hours: int) -> int:
    if scn["fraction"] is not None:
        return round(scn["fraction"] * n_hours)
    return round(scn["per_480h"] * n_hours / 480)


def read_clean(path: Path) -> tuple[str, list[list[str]]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return lines[0], [ln.split(";") for ln in lines[1:] if ln]


def build_mask(n_hours: int, scn: dict, rng: random.Random) -> list[bool]:
    n = n_blocks_for(scn, n_hours)
    mask = [False] * n_hours
    for s in place_blocks(n_hours, n, scn["length"], scn["gap"], scn["margin"], rng):
        for i in range(s, s + scn["length"]):
            mask[i] = True
    return mask


def runs(mask: list[bool]) -> list[tuple[int, int]]:
    out, start = [], None
    for i, m in enumerate(mask + [False]):
        if m and start is None:
            start = i
        elif not m and start is not None:
            out.append((start, i - 1))
            start = None
    return out


def check(mask: list[bool], scn: dict, n_hours: int) -> None:
    """Kiểm tra lại mọi ràng buộc trên mặt nạ vừa tạo."""
    r = runs(mask)
    assert len(r) == n_blocks_for(scn, n_hours), "sai số đoạn"
    assert all(b - a + 1 == scn["length"] for a, b in r), "có đoạn sai độ dài (dính nhau)"
    assert r[0][0] >= scn["margin"] and r[-1][1] <= n_hours - 1 - scn["margin"], "đoạn chạm biên"
    assert all(r[k + 1][0] - r[k][1] - 1 >= scn["gap"] for k in range(len(r) - 1)), "hai đoạn quá sát"


def iso(row: list[str]) -> str:
    d, mth, y = row[0].split("/")
    h, mi = row[1].split(":")
    return f"{y}-{mth}-{d} {int(h):02d}:{mi}:00"


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    data = root / "data"
    ranges = ["split;mask;start;end;hours_masked"]
    notes = [
        "# Ghi chú vị trí dữ liệu nhiệt độ bị che (Reconstruction)",
        "",
        "Các khoảng dưới đây lấy trực tiếp từ cột `mask=True` trong từng CSV. Khi đánh giá, "
        "chỉ chấm sai số tại những vị trí này. Không sử dụng cột "
        "`temperature_original_scoring_only` làm đầu vào.",
        "",
        "## Cách tạo",
        "",
        f"Sinh bằng `src/data/make_masks.py` từ các file `clean.csv`, hạt giống `{SEED}`. "
        "Chạy lại script cho ra đúng các file này.",
        "",
        "- `M1_sparse`: che 10% số giờ, từng điểm rời rạc, không che giờ đầu và giờ cuối của tập.",
        "- `M2_3h`, `M3_6h`, `M4_12h`: các đoạn dài đúng 3, 6, 12 giờ; cứ 480 giờ có 30, 15, 8 đoạn "
        "nên tỉ lệ che như nhau ở ba tập.",
        f"- Mỗi đoạn cách biên tập và cách đoạn bên cạnh ít nhất {MIN_KNOWN} giờ đã biết, "
        "nên đoạn nào cũng có dữ liệu ở hai phía.",
        "",
    ]
    summary = {}

    for split in SPLITS:
        header, rows = read_clean(data / "reconstruction" / split / "clean.csv")
        n = len(rows)
        for name, scn in SCENARIOS.items():
            rng = random.Random(f"{SEED}:{split}:{name}")
            mask = build_mask(n, scn, rng)
            check(mask, scn, n)

            out = [MASK_HEADER]
            for row, m in zip(rows, mask):
                flag = "TRUE" if m else "FALSE"
                out.append(";".join([row[0], row[1], "" if m else row[2], *row[3:6], flag, row[2]]))
            (data / "reconstruction" / split / f"{name}.csv").write_bytes(
                (EOL.join(out) + EOL).encode("utf-8"))

            r = runs(mask)
            for a, b in r:
                ranges.append(f"{split};{name};{rows[a][0]} {rows[a][1]};"
                              f"{rows[b][0]} {rows[b][1]};{b - a + 1}")
            k = sum(mask)
            notes += [f"## {split.upper()} — {name}",
                      f"- Số điểm bị che: {k} / {n} ({100 * k / n:.2f}%)",
                      f"- Số đoạn che liên tục: {len(r)}", "",
                      "| Bắt đầu | Kết thúc | Số giờ |", "|---|---|---:|"]
            notes += [f"| {iso(rows[a])} | {iso(rows[b])} | {b - a + 1} |" for a, b in r]
            notes.append("")
            summary.setdefault(name, {})[split] = {"masked_hours": k, "runs": len(r)}

    notes += ["## Nhắc về Forecasting",
              "Nhánh forecasting không dùng mask reconstruction. Cột target chỉ dành cho "
              "scoring; không đưa target tương lai vào feature."]
    (data / "mask_ranges.csv").write_bytes((EOL.join(ranges) + EOL).encode("utf-8"))
    (data / "MASK_NOTES.md").write_bytes((EOL.join(notes) + EOL).encode("utf-8"))

    manifest_path = data / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["reconstruction_masking"] = {
        "M1_sparse": "10% isolated random points, never the first or last hour of a split",
        "M2_3h": "blocks of exactly 3 hours, 30 per 480 hours",
        "M3_6h": "blocks of exactly 6 hours, 15 per 480 hours",
        "M4_12h": "blocks of exactly 12 hours, 8 per 480 hours",
    }
    manifest["mask_generation"] = {
        "script": "src/data/make_masks.py",
        "seed": SEED,
        "min_known_hours_between_blocks_and_from_split_edges": MIN_KNOWN,
        "counts": summary,
    }
    text = json.dumps(manifest, ensure_ascii=False, indent=2).replace("\n", EOL)
    manifest_path.write_bytes(text.encode("utf-8"))

    for name, per_split in summary.items():
        print(f"{name:10}", "  ".join(f"{s}: {v['runs']} đoạn, {v['masked_hours']} giờ"
                                      for s, v in per_split.items()))


if __name__ == "__main__":
    main()
