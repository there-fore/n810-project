# Draws Mote's menu icon as PNGs (26, 40 and 64 px) with plain Python 3,
# no image library: a cream blob with two eyes on Mote's night-blue
# background, in the colours mote.py uses. Run from this folder:
#   python make_icon.py
import struct, zlib

BG = (40, 52, 78)          # BG_AWAKE in mote.py
BODY = (250, 226, 160)     # BODY
BODY_DARK = (205, 180, 120)
EYE = (40, 30, 30)
SHINE = (255, 255, 255)
SS = 4                     # samples per pixel side, for smooth edges


def colour_at(x, y):
    # x, y in 0..1 across the icon; returns (r, g, b, a)
    # rounded-square background
    r = 0.18
    cx = min(max(x, r), 1 - r)
    cy = min(max(y, r), 1 - r)
    if (x - cx) ** 2 + (y - cy) ** 2 > r * r:
        return None
    # the blob: an ellipse sitting low, a little wider than tall
    bx, by, rx, ry = 0.5, 0.58, 0.34, 0.30
    d = ((x - bx) / rx) ** 2 + ((y - by) / ry) ** 2
    if d <= 1:
        # eyes
        for ex in (0.39, 0.61):
            if ((x - ex) / 0.055) ** 2 + ((y - 0.53) / 0.075) ** 2 <= 1:
                if (x - ex + 0.015) ** 2 + (y - 0.505) ** 2 <= 0.018 ** 2:
                    return SHINE + (255,)
                return EYE + (255,)
        # shade the lower part of the body
        if y > by + 0.12 and d > 0.55:
            return BODY_DARK + (255,)
        return BODY + (255,)
    return BG + (255,)


def draw(size):
    rows = []
    for py in range(size):
        row = bytearray([0])   # PNG filter type 0 for each row
        for px in range(size):
            acc = [0, 0, 0, 0]
            for sy in range(SS):
                for sx in range(SS):
                    c = colour_at((px + (sx + 0.5) / SS) / size,
                                  (py + (sy + 0.5) / SS) / size)
                    if c:
                        a = c[3]
                        acc[0] += c[0] * a
                        acc[1] += c[1] * a
                        acc[2] += c[2] * a
                        acc[3] += a
            n = SS * SS
            if acc[3]:
                row += bytes([acc[0] // acc[3], acc[1] // acc[3],
                              acc[2] // acc[3], acc[3] // n])
            else:
                row += bytes([0, 0, 0, 0])
        rows.append(bytes(row))
    return png(size, size, b''.join(rows))


def png(w, h, raw):
    def chunk(kind, data):
        c = kind + data
        return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c) & 0xffffffff)
    head = struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)   # 8-bit RGBA
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', head) +
            chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


if __name__ == '__main__':
    for s in (26, 40, 64):
        with open('mote-%d.png' % s, 'wb') as f:
            f.write(draw(s))
        print('wrote mote-%d.png' % s)
