"""
Pure-Python stdlib QR Code SVG encoder (ISO/IEC 18004, Byte mode, EC level M).
Supports Versions 1 through 4 (up to 62 UTF-8 bytes) with zero external dependencies.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

# GF(256) lookup tables for primitive polynomial x^8 + x^4 + x^3 + x^2 + 1 (0x11D)
_GF_EXP: List[int] = [0] * 512
_GF_LOG: List[int] = [0] * 256


def _init_gf() -> None:
    x = 1
    for i in range(255):
        _GF_EXP[i] = x
        _GF_EXP[i + 255] = x
        _GF_LOG[x] = i
        x <<= 1
        if x & 0x100:
            x ^= 0x11D


_init_gf()

# (version, total_data_cw, ec_cw_per_block, num_blocks, data_cw_per_block, align_centers)
_VERSION_SPECS_M: List[Tuple[int, int, int, int, int, List[int]]] = [
    (1, 16, 10, 1, 16, []),
    (2, 28, 16, 1, 28, [6, 18]),
    (3, 44, 26, 1, 44, [6, 22]),
    (4, 64, 18, 2, 32, [6, 26]),
]

_EC_LEVEL_M_BITS = 0b00  # ISO/IEC 18004: L=01, M=00, Q=11, H=10


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator(n_ec: int) -> List[int]:
    poly = [1]
    for i in range(n_ec):
        nxt = [0] * (len(poly) + 1)
        root = _GF_EXP[i]
        for idx, coeff in enumerate(poly):
            nxt[idx] ^= coeff
            nxt[idx + 1] ^= _gf_mul(coeff, root)
        poly = nxt
    return poly


def _rs_encode(data: List[int], n_ec: int) -> List[int]:
    gen = _rs_generator(n_ec)
    buf = list(data) + [0] * n_ec
    for i in range(len(data)):
        lead = buf[i]
        if lead != 0:
            for j in range(1, len(gen)):
                buf[i + j] ^= _gf_mul(gen[j], lead)
    return buf[len(data) :]


def _choose_version(byte_len: int) -> Tuple[int, int, int, int, int, List[int]]:
    for spec in _VERSION_SPECS_M:
        _, total_data_cw, _, _, _, _ = spec
        # Byte mode overhead: 4-bit mode + 8-bit length (for V1-V9) = 12 bits
        if byte_len * 8 + 12 <= total_data_cw * 8:
            return spec
    raise ValueError(f"QR payload too long ({byte_len} bytes; max 62 bytes)")


def _encode_data_codewords(payload: bytes, total_data_cw: int) -> List[int]:
    bits: List[int] = []

    def push(val: int, width: int) -> None:
        for shift in range(width - 1, -1, -1):
            bits.append((val >> shift) & 1)

    push(0b0100, 4)  # Byte mode indicator
    push(len(payload), 8)  # Character count indicator (Versions 1-9)
    for b in payload:
        push(b, 8)

    max_bits = total_data_cw * 8
    terminator = min(4, max_bits - len(bits))
    for _ in range(terminator):
        bits.append(0)
    while len(bits) % 8 != 0:
        bits.append(0)

    codewords: List[int] = []
    for i in range(0, len(bits), 8):
        byte_val = 0
        for bit in bits[i : i + 8]:
            byte_val = (byte_val << 1) | bit
        codewords.append(byte_val)

    pad_bytes = (0xEC, 0x11)
    pad_idx = 0
    while len(codewords) < total_data_cw:
        codewords.append(pad_bytes[pad_idx % 2])
        pad_idx += 1
    return codewords


def _interleave_blocks(
    data_cw: List[int],
    ec_cw_per_block: int,
    num_blocks: int,
    data_cw_per_block: int,
) -> List[int]:
    data_blocks: List[List[int]] = []
    ec_blocks: List[List[int]] = []
    offset = 0
    for _ in range(num_blocks):
        blk = data_cw[offset : offset + data_cw_per_block]
        offset += data_cw_per_block
        data_blocks.append(blk)
        ec_blocks.append(_rs_encode(blk, ec_cw_per_block))

    out: List[int] = []
    for i in range(data_cw_per_block):
        for blk in data_blocks:
            out.append(blk[i])
    for i in range(ec_cw_per_block):
        for ec in ec_blocks:
            out.append(ec[i])
    return out


def _format_bits(ec_bits: int, mask_id: int) -> int:
    data = (ec_bits << 3) | mask_id
    rem = data << 10
    for bit_pos in range(14, 9, -1):
        if (rem >> bit_pos) & 1:
            rem ^= 0x537 << (bit_pos - 10)
    return ((data << 10) | rem) ^ 0x5412


def _mask_condition(mask_id: int, r: int, c: int) -> bool:
    if mask_id == 0:
        return (r + c) % 2 == 0
    if mask_id == 1:
        return r % 2 == 0
    if mask_id == 2:
        return c % 3 == 0
    if mask_id == 3:
        return (r + c) % 3 == 0
    if mask_id == 4:
        return ((r // 2) + (c // 3)) % 2 == 0
    if mask_id == 5:
        return ((r * c) % 2) + ((r * c) % 3) == 0
    if mask_id == 6:
        return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
    return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0


def _build_base_matrix(version: int, align_centers: List[int]) -> Tuple[List[List[bool]], List[List[bool]]]:
    size = 4 * version + 17
    modules = [[False] * size for _ in range(size)]
    reserved = [[False] * size for _ in range(size)]

    def set_fn(r: int, c: int, val: bool) -> None:
        if 0 <= r < size and 0 <= c < size:
            modules[r][c] = val
            reserved[r][c] = True

    # Finder patterns + 1-module white separators
    for tr, tc in ((0, 0), (0, size - 7), (size - 7, 0)):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = tr + dr, tc + dc
                if not (0 <= r < size and 0 <= c < size):
                    continue
                if 0 <= dr <= 6 and 0 <= dc <= 6:
                    dark = dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4)
                    set_fn(r, c, dark)
                else:
                    set_fn(r, c, False)

    # Alignment patterns (skip corners overlapping finders)
    for cr in align_centers:
        for cc in align_centers:
            if (cr <= 8 and cc <= 8) or (cr <= 8 and cc >= size - 9) or (cr >= size - 9 and cc <= 8):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    dark = max(abs(dr), abs(dc)) in (0, 2)
                    set_fn(cr + dr, cc + dc, dark)

    # Timing patterns
    for i in range(8, size - 8):
        val = i % 2 == 0
        set_fn(6, i, val)
        set_fn(i, 6, val)

    # Dark module
    set_fn(size - 8, 8, True)

    # Reserve format info modules
    for c in range(9):
        if not reserved[8][c]:
            reserved[8][c] = True
    for r in range(9):
        if not reserved[r][8]:
            reserved[r][8] = True
    for c in range(size - 8, size):
        reserved[8][c] = True
    for r in range(size - 7, size):
        reserved[r][8] = True

    return modules, reserved


def _place_format_info(modules: List[List[bool]], mask_id: int) -> None:
    size = len(modules)
    fmt = _format_bits(_EC_LEVEL_M_BITS, mask_id)

    copy1 = [
        (8, 0),
        (8, 1),
        (8, 2),
        (8, 3),
        (8, 4),
        (8, 5),
        (8, 7),
        (8, 8),
        (7, 8),
        (5, 8),
        (4, 8),
        (3, 8),
        (2, 8),
        (1, 8),
        (0, 8),
    ]
    copy2 = [
        (size - 1, 8),
        (size - 2, 8),
        (size - 3, 8),
        (size - 4, 8),
        (size - 5, 8),
        (size - 6, 8),
        (size - 7, 8),
        (8, size - 8),
        (8, size - 7),
        (8, size - 6),
        (8, size - 5),
        (8, size - 4),
        (8, size - 3),
        (8, size - 2),
        (8, size - 1),
    ]

    for idx in range(15):
        bit = bool((fmt >> (14 - idx)) & 1)
        r1, c1 = copy1[idx]
        r2, c2 = copy2[idx]
        modules[r1][c1] = bit
        modules[r2][c2] = bit


def _place_data_bits(modules: List[List[bool]], reserved: List[List[bool]], codewords: List[int]) -> None:
    size = len(modules)
    bit_stream: List[bool] = []
    for cw in codewords:
        for shift in range(7, -1, -1):
            bit_stream.append(bool((cw >> shift) & 1))

    bit_idx = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for c in (col, col - 1):
                if c >= 0 and not reserved[r][c]:
                    modules[r][c] = bit_stream[bit_idx] if bit_idx < len(bit_stream) else False
                    bit_idx += 1
        col -= 2
        upward = not upward


def _penalty_score(modules: List[List[bool]]) -> int:
    size = len(modules)
    score = 0

    # N1: runs of 5+ identical modules
    for line in modules:
        run = 1
        for i in range(1, size):
            if line[i] == line[i - 1]:
                run += 1
            else:
                if run >= 5:
                    score += run - 2
                run = 1
        if run >= 5:
            score += run - 2

    for c in range(size):
        run = 1
        for r in range(1, size):
            if modules[r][c] == modules[r - 1][c]:
                run += 1
            else:
                if run >= 5:
                    score += run - 2
                run = 1
        if run >= 5:
            score += run - 2

    # N2: 2x2 uniform blocks
    for r in range(size - 1):
        for c in range(size - 1):
            v = modules[r][c]
            if modules[r][c + 1] == v and modules[r + 1][c] == v and modules[r + 1][c + 1] == v:
                score += 3

    # N4: dark/light balance
    dark = sum(1 for row in modules for cell in row if cell)
    total = size * size
    pct = (dark * 100) / total
    score += int(abs(pct - 50) // 5) * 10
    return score


def encode_qr_matrix(text: str) -> List[List[bool]]:
    payload = text.encode("utf-8")
    version, total_data_cw, ec_cw_per_block, num_blocks, data_cw_per_block, align_centers = _choose_version(len(payload))
    data_cw = _encode_data_codewords(payload, total_data_cw)
    all_cw = _interleave_blocks(data_cw, ec_cw_per_block, num_blocks, data_cw_per_block)

    base_modules, reserved = _build_base_matrix(version, align_centers)
    _place_data_bits(base_modules, reserved, all_cw)

    size = len(base_modules)
    best_matrix: Optional[List[List[bool]]] = None
    best_score = 10**9
    for mask_id in range(8):
        cand = [row[:] for row in base_modules]
        for r in range(size):
            for c in range(size):
                if not reserved[r][c] and _mask_condition(mask_id, r, c):
                    cand[r][c] = not cand[r][c]
        _place_format_info(cand, mask_id)
        sc = _penalty_score(cand)
        if sc < best_score:
            best_score = sc
            best_matrix = cand

    return best_matrix if best_matrix is not None else base_modules


def qr_svg(text: str, size_px: int = 220, border: int = 4, fg: str = "#111827", bg: str = "#ffffff") -> str:
    matrix = encode_qr_matrix(text)
    dim = len(matrix)
    vb = dim + border * 2
    parts: List[str] = []
    for r, row in enumerate(matrix):
        c = 0
        while c < dim:
            if row[c]:
                start = c
                while c < dim and row[c]:
                    c += 1
                width = c - start
                parts.append(f"M{start + border},{r + border}h{width}v1h-{width}z")
            else:
                c += 1
    path_d = "".join(parts)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vb} {vb}" '
        f'width="{size_px}" height="{size_px}" shape-rendering="crispEdges" role="img" aria-label="Attendance QR Code">'
        f'<rect width="{vb}" height="{vb}" fill="{bg}"/>'
        f'<path d="{path_d}" fill="{fg}"/>'
        f"</svg>"
    )
