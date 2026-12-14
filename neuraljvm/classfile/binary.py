def _modified_utf8(raw):
    # JVMS SE 21 §4.4.7 encodes NUL as C0 80 and supplementary characters as surrogate pairs.
    if b"\x00" in raw or any(b >= 0xf0 for b in raw):
        raise ValueError("Invalid modified UTF-8 constant")
    units = raw.replace(b"\xc0\x80", b"\x00").decode("utf-8", "surrogatepass")
    return units.encode("utf-16-be", "surrogatepass").decode("utf-16-be")


class _Reader:
    def __init__(self, data):
        self.data = memoryview(data)
        self.pos = 0

    def take(self, count):
        end = self.pos + count
        if end > len(self.data):
            raise ValueError(f"Truncated class data at byte {self.pos}")
        part = self.data[self.pos:end]
        self.pos = end
        return part

    def number(self, size=2, signed=False):
        return int.from_bytes(self.take(size), "big", signed=signed)

    def finish(self):
        if self.pos != len(self.data):
            raise ValueError("Unexpected trailing class data")


def _pool(reader):
    count = reader.number()
    if count < 1:
        raise ValueError("Empty constant pool")
    pool = [None]
    while len(pool) < count:
        tag = reader.number(1)
        if tag == 1:
            item = bytes(reader.take(reader.number()))
        elif tag in (7, 8, 16, 19, 20):
            item = reader.number()
        elif tag in (9, 10, 11, 12, 17, 18):
            item = reader.number(), reader.number()
        elif tag in (3, 4, 5, 6, 15):
            item = reader.take({3: 4, 4: 4, 5: 8, 6: 8, 15: 3}[tag])
        else:
            raise ValueError(f"Unsupported constant pool tag {tag}")
        pool.append((tag, item))
        # JVMS SE 21 §4.4.5 reserves the next index after a long or double.
        if tag in (5, 6):
            pool.append(None)
    if len(pool) != count:
        raise ValueError("Invalid constant pool size")
    return pool
