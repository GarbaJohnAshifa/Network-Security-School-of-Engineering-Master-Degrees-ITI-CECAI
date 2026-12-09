import zlib


# Two Ccommunication exchanges
c1_chal = bytes.fromhex("dc44bc02")
c1_cmd= bytes.fromhex("865ddd5586aa7b81f3b78a")
c1_stat = bytes.fromhex("845ddd5586aa7ba8e2281d")
c2_chal = bytes.fromhex("37b9f6b6")
c2_cmd = bytes.fromhex("855cddbe7be0cf19ccfb0a")
c2_stat= bytes.fromhex("845cddbe7be0cfadc78cac")


def xor_bytes(a: bytes, b: bytes) -> bytes:
     return bytes(x ^ y for x, y in zip(a, b))


def valid_frame(plain: bytes) -> bool:
    body = plain[:7]
    expected_crc = (zlib.crc32(body) & 0xFFFFFFFF).to_bytes(4, "little")
    return plain[7:11] == expected_crc

# brute force all possible opcodes (0-255) & counter values (0-65535)
for op in range(256):
    for cnt1 in range(65536):
        cnt1_le = cnt1.to_bytes(2, "little")
        body1 = bytes([op]) + cnt1_le + c1_chal
        crc1 = (zlib.crc32(body1) & 0xFFFFFFFF).to_bytes(4, "little")
        key = xor_bytes(c1_cmd, body1 + crc1)

        if not valid_frame(xor_bytes(c1_stat, key)):
            continue

       
       # if second counter is adjacent 
        op2 = c2_cmd[0] ^ key[0]
       
        for cnt2 in (cnt1 - 1, cnt1 + 1, cnt1):
            if 0 <= cnt2 <= 65535:
                cnt2_le = cnt2.to_bytes(2, "little")
                body2 = bytes([op2]) + cnt2_le + c2_chal
                crc2 = (zlib.crc32(body2) & 0xFFFFFFFF).to_bytes(4, "little")

                  # accept only if the same key matches both captured exchanges
                if xor_bytes(c2_cmd, body2 + crc2) == key and valid_frame(xor_bytes(c2_stat, key)):
                    print("Key:", key.hex(), "| op1:", hex(op), "| cnt1:", hex(cnt1), "| cnt2:", hex(cnt2))
                    raise SystemExit