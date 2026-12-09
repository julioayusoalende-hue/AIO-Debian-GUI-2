"""Access only browser encryption keys through the user's Secret Service.

Never copy or replace the login keyring, or inspect unrelated credentials.
Calls run in the backup worker, after the user explicitly selects passwords.

Secrets travel over D-Bus inside an encrypted session
("dh-ietf1024-sha256-aes128-cbc-pkcs7"): a Diffie-Hellman exchange in the
1024-bit MODP group of RFC 2409, an AES-128 key derived with HKDF-SHA256
(no salt, no info) and AES-128-CBC with PKCS#7 padding and a fresh random
IV per secret. A "plain" session sent the browser key in cleartext over the
session bus, where any other process of the user could read it; this module
never falls back to it. If the service does not support the DH algorithm,
the operation fails closed instead of sending the key unencrypted.
"""
import base64
import hashlib
import hmac as hmac_module
import secrets as secrets_module

BUS = "org.freedesktop.secrets"
SERVICE = "org.freedesktop.Secret.Service"
ITEM = "org.freedesktop.Secret.Item"
ROOT = "/org/freedesktop/secrets"
SCHEMAS = {"chrome_libsecret_os_crypt_password_v2", "chrome_libsecret_os_crypt_password"}
ALGORITHM = "dh-ietf1024-sha256-aes128-cbc-pkcs7"

# 1024-bit MODP group (Oakley Group 2) from RFC 2409, the group the
# dh-ietf1024-sha256-aes128-cbc-pkcs7 algorithm mandates.
DH_PRIME = int(
    "FFFFFFFFFFFFFFFFC90FDAA22168C234C4C6628B80DC1CD1"
    "29024E088A67CC74020BBEA63B139B22514A08798E3404DD"
    "EF9519B3CD3A431B302B0A6DF25F14374FE1356D6D51C245"
    "E485B576625E7EC6F44C42E9A637ED6B0BFF5CB6F406B7ED"
    "EE386BFB5A899FA5AE9F24117C4B1FE649286651ECE65381"
    "FFFFFFFFFFFFFFFF",
    16,
)
DH_GENERATOR = 2
_DH_KEY_BYTES = 128  # byte length of the 1024-bit prime
_AES_KEY_BYTES = 16
_AES_BLOCK_BYTES = 16

# PKCS#7 padding needs the AES S-box and inverse S-box. The tables are the
# fixed FIPS-197 values, verified against its test vectors in
# scripts/test-browser-backup.py; no key material is derived from them.
_SBOX = (
    0x63, 0x7C, 0x77, 0x7B, 0xF2, 0x6B, 0x6F, 0xC5, 0x30, 0x01, 0x67, 0x2B, 0xFE, 0xD7, 0xAB, 0x76,
    0xCA, 0x82, 0xC9, 0x7D, 0xFA, 0x59, 0x47, 0xF0, 0xAD, 0xD4, 0xA2, 0xAF, 0x9C, 0xA4, 0x72, 0xC0,
    0xB7, 0xFD, 0x93, 0x26, 0x36, 0x3F, 0xF7, 0xCC, 0x34, 0xA5, 0xE5, 0xF1, 0x71, 0xD8, 0x31, 0x15,
    0x04, 0xC7, 0x23, 0xC3, 0x18, 0x96, 0x05, 0x9A, 0x07, 0x12, 0x80, 0xE2, 0xEB, 0x27, 0xB2, 0x75,
    0x09, 0x83, 0x2C, 0x1A, 0x1B, 0x6E, 0x5A, 0xA0, 0x52, 0x3B, 0xD6, 0xB3, 0x29, 0xE3, 0x2F, 0x84,
    0x53, 0xD1, 0x00, 0xED, 0x20, 0xFC, 0xB1, 0x5B, 0x6A, 0xCB, 0xBE, 0x39, 0x4A, 0x4C, 0x58, 0xCF,
    0xD0, 0xEF, 0xAA, 0xFB, 0x43, 0x4D, 0x33, 0x85, 0x45, 0xF9, 0x02, 0x7F, 0x50, 0x3C, 0x9F, 0xA8,
    0x51, 0xA3, 0x40, 0x8F, 0x92, 0x9D, 0x38, 0xF5, 0xBC, 0xB6, 0xDA, 0x21, 0x10, 0xFF, 0xF3, 0xD2,
    0xCD, 0x0C, 0x13, 0xEC, 0x5F, 0x97, 0x44, 0x17, 0xC4, 0xA7, 0x7E, 0x3D, 0x64, 0x5D, 0x19, 0x73,
    0x60, 0x81, 0x4F, 0xDC, 0x22, 0x2A, 0x90, 0x88, 0x46, 0xEE, 0xB8, 0x14, 0xDE, 0x5E, 0x0B, 0xDB,
    0xE0, 0x32, 0x3A, 0x0A, 0x49, 0x06, 0x24, 0x5C, 0xC2, 0xD3, 0xAC, 0x62, 0x91, 0x95, 0xE4, 0x79,
    0xE7, 0xC8, 0x37, 0x6D, 0x8D, 0xD5, 0x4E, 0xA9, 0x6C, 0x56, 0xF4, 0xEA, 0x65, 0x7A, 0xAE, 0x08,
    0xBA, 0x78, 0x25, 0x2E, 0x1C, 0xA6, 0xB4, 0xC6, 0xE8, 0xDD, 0x74, 0x1F, 0x4B, 0xBD, 0x8B, 0x8A,
    0x70, 0x3E, 0xB5, 0x66, 0x48, 0x03, 0xF6, 0x0E, 0x61, 0x35, 0x57, 0xB9, 0x86, 0xC1, 0x1D, 0x9E,
    0xE1, 0xF8, 0x98, 0x11, 0x69, 0xD9, 0x8E, 0x94, 0x9B, 0x1E, 0x87, 0xE9, 0xCE, 0x55, 0x28, 0xDF,
    0x8C, 0xA1, 0x89, 0x0D, 0xBF, 0xE6, 0x42, 0x68, 0x41, 0x99, 0x2D, 0x0F, 0xB0, 0x54, 0xBB, 0x16,
)
_INV_SBOX = (
    0x52, 0x09, 0x6A, 0xD5, 0x30, 0x36, 0xA5, 0x38, 0xBF, 0x40, 0xA3, 0x9E, 0x81, 0xF3, 0xD7, 0xFB,
    0x7C, 0xE3, 0x39, 0x82, 0x9B, 0x2F, 0xFF, 0x87, 0x34, 0x8E, 0x43, 0x44, 0xC4, 0xDE, 0xE9, 0xCB,
    0x54, 0x7B, 0x94, 0x32, 0xA6, 0xC2, 0x23, 0x3D, 0xEE, 0x4C, 0x95, 0x0B, 0x42, 0xFA, 0xC3, 0x4E,
    0x08, 0x2E, 0xA1, 0x66, 0x28, 0xD9, 0x24, 0xB2, 0x76, 0x5B, 0xA2, 0x49, 0x6D, 0x8B, 0xD1, 0x25,
    0x72, 0xF8, 0xF6, 0x64, 0x86, 0x68, 0x98, 0x16, 0xD4, 0xA4, 0x5C, 0xCC, 0x5D, 0x65, 0xB6, 0x92,
    0x6C, 0x70, 0x48, 0x50, 0xFD, 0xED, 0xB9, 0xDA, 0x5E, 0x15, 0x46, 0x57, 0xA7, 0x8D, 0x9D, 0x84,
    0x90, 0xD8, 0xAB, 0x00, 0x8C, 0xBC, 0xD3, 0x0A, 0xF7, 0xE4, 0x58, 0x05, 0xB8, 0xB3, 0x45, 0x06,
    0xD0, 0x2C, 0x1E, 0x8F, 0xCA, 0x3F, 0x0F, 0x02, 0xC1, 0xAF, 0xBD, 0x03, 0x01, 0x13, 0x8A, 0x6B,
    0x3A, 0x91, 0x11, 0x41, 0x4F, 0x67, 0xDC, 0xEA, 0x97, 0xF2, 0xCF, 0xCE, 0xF0, 0xB4, 0xE6, 0x73,
    0x96, 0xAC, 0x74, 0x22, 0xE7, 0xAD, 0x35, 0x85, 0xE2, 0xF9, 0x37, 0xE8, 0x1C, 0x75, 0xDF, 0x6E,
    0x47, 0xF1, 0x1A, 0x71, 0x1D, 0x29, 0xC5, 0x89, 0x6F, 0xB7, 0x62, 0x0E, 0xAA, 0x18, 0xBE, 0x1B,
    0xFC, 0x56, 0x3E, 0x4B, 0xC6, 0xD2, 0x79, 0x20, 0x9A, 0xDB, 0xC0, 0xFE, 0x78, 0xCD, 0x5A, 0xF4,
    0x1F, 0xDD, 0xA8, 0x33, 0x88, 0x07, 0xC7, 0x31, 0xB1, 0x12, 0x10, 0x59, 0x27, 0x80, 0xEC, 0x5F,
    0x60, 0x51, 0x7F, 0xA9, 0x19, 0xB5, 0x4A, 0x0D, 0x2D, 0xE5, 0x7A, 0x9F, 0x93, 0xC9, 0x9C, 0xEF,
    0xA0, 0xE0, 0x3B, 0x4D, 0xAE, 0x2A, 0xF5, 0xB0, 0xC8, 0xEB, 0xBB, 0x3C, 0x83, 0x53, 0x99, 0x61,
    0x17, 0x2B, 0x04, 0x7E, 0xBA, 0x77, 0xD6, 0x26, 0xE1, 0x69, 0x14, 0x63, 0x55, 0x21, 0x0C, 0x7D,
)
_RCON = (0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36)


def _xtime(value):
    value <<= 1
    if value & 0x100:
        value ^= 0x11B
    return value & 0xFF


def _mul(value, factor):
    result = 0
    while factor:
        if factor & 1:
            result ^= value
        value = _xtime(value)
        factor >>= 1
    return result


def _expand_key(key):
    """Expand a 16-byte AES key into the 11 round keys (FIPS-197 5.2)."""
    words = [list(key[i:i + 4]) for i in range(0, 16, 4)]
    for round_no in range(1, 11):
        temp = words[-1][1:] + words[-1][:1]
        temp = [_SBOX[b] for b in temp]
        temp[0] ^= _RCON[round_no - 1]
        for _index in range(4):
            words.append([a ^ b for a, b in zip(words[-4], temp)])
            temp = words[-1]
    return [b"".join(bytes(word) for word in words[4 * r:4 * r + 4]) for r in range(11)]


def _shift_rows(state, encrypt):
    """ShiftRows / InvShiftRows on column-major state (FIPS-197 5.1.2)."""
    out = [0] * 16
    for row in range(4):
        for col in range(4):
            source = (col + row) % 4 if encrypt else (col - row) % 4
            out[4 * col + row] = state[4 * source + row]
    return out


def _mix_columns(state, encrypt):
    """MixColumns / InvMixColumns, column by column (FIPS-197 5.1.3)."""
    out = [0] * 16
    rows = ((2, 3, 1, 1), (1, 2, 3, 1), (1, 1, 2, 3), (3, 1, 1, 2)) if encrypt \
        else ((14, 11, 13, 9), (9, 14, 11, 13), (13, 9, 14, 11), (11, 13, 9, 14))
    for col in range(4):
        column = state[4 * col:4 * col + 4]
        for row in range(4):
            coeffs = rows[row]
            out[4 * col + row] = (
                _mul(column[0], coeffs[0]) ^ _mul(column[1], coeffs[1])
                ^ _mul(column[2], coeffs[2]) ^ _mul(column[3], coeffs[3])
            )
    return out


def _aes_encrypt_block(round_keys, block):
    """One AES-128 block, encryption direction (FIPS-197 5.1)."""
    state = [b ^ k for b, k in zip(block, round_keys[0])]
    for round_no in range(1, 10):
        state = [_SBOX[b] for b in state]
        state = _shift_rows(state, encrypt=True)
        state = _mix_columns(state, encrypt=True)
        state = [b ^ k for b, k in zip(state, round_keys[round_no])]
    state = [_SBOX[b] for b in state]
    state = _shift_rows(state, encrypt=True)
    return bytes(b ^ k for b, k in zip(state, round_keys[10]))


def _aes_decrypt_block(round_keys, block):
    """One AES-128 block, decryption direction (FIPS-197 5.3)."""
    state = [b ^ k for b, k in zip(block, round_keys[10])]
    for round_no in range(9, 0, -1):
        state = _shift_rows(state, encrypt=False)
        state = [_INV_SBOX[b] for b in state]
        state = [b ^ k for b, k in zip(state, round_keys[round_no])]
        state = _mix_columns(state, encrypt=False)
    state = _shift_rows(state, encrypt=False)
    state = [_INV_SBOX[b] for b in state]
    return bytes(b ^ k for b, k in zip(state, round_keys[0]))


def _aes_cbc_encrypt(key, plaintext):
    """AES-128-CBC with PKCS#7 padding; returns (iv, ciphertext)."""
    pad = _AES_BLOCK_BYTES - len(plaintext) % _AES_BLOCK_BYTES
    data = plaintext + bytes([pad]) * pad
    iv = secrets_module.token_bytes(_AES_BLOCK_BYTES)
    round_keys = _expand_key(key)
    out = bytearray()
    previous = iv
    for offset in range(0, len(data), _AES_BLOCK_BYTES):
        block = bytes(a ^ b for a, b in zip(data[offset:offset + 16], previous))
        previous = _aes_encrypt_block(round_keys, block)
        out += previous
    return iv, bytes(out)


def _aes_cbc_decrypt(key, iv, ciphertext):
    """AES-128-CBC with PKCS#7 padding; raises ValueError on bad input."""
    if len(iv) != _AES_BLOCK_BYTES or not ciphertext or len(ciphertext) % 16:
        raise ValueError("Secreto cifrado no válido.")
    round_keys = _expand_key(key)
    out = bytearray()
    previous = iv
    for offset in range(0, len(ciphertext), _AES_BLOCK_BYTES):
        block = ciphertext[offset:offset + 16]
        plain = _aes_decrypt_block(round_keys, block)
        out += bytes(a ^ b for a, b in zip(plain, previous))
        previous = block
    pad = out[-1]
    if pad < 1 or pad > _AES_BLOCK_BYTES or out[-pad:] != bytes([pad]) * pad:
        raise ValueError("Secreto cifrado no válido.")
    return bytes(out[:-pad])


def _hkdf_sha256(ikm, length=_AES_KEY_BYTES):
    """HKDF-SHA256 with no salt and no info (RFC 5869)."""
    salt = bytes(hashlib.sha256().digest_size)
    prk = hmac_module.new(salt, ikm, hashlib.sha256).digest()
    out = b""
    block = b""
    counter = 1
    while len(out) < length:
        block = hmac_module.new(prk, block + b"" + bytes([counter]), hashlib.sha256).digest()
        out += block
        counter += 1
    return out[:length]


def _derive_keys(shared):
    """AES keys from a DH shared secret, minimal encoding first.

    gnome-keyring and libsecret encode the shared secret as minimal
    big-endian bytes; the spec's fixed 128-byte encoding is kept as a
    fallback so a service that follows the spec still decrypts.
    """
    minimal = shared.to_bytes((shared.bit_length() + 7) // 8 or 1, "big")
    padded = shared.to_bytes(_DH_KEY_BYTES, "big")
    keys = [_hkdf_sha256(minimal)]
    if padded != minimal:
        keys.append(_hkdf_sha256(padded))
    return keys


def _dh_keypair():
    private = secrets_module.randbelow(DH_PRIME - 2) + 1
    public = pow(DH_GENERATOR, private, DH_PRIME)
    return private, public.to_bytes(_DH_KEY_BYTES, "big")


def validate(records, application):
    if not isinstance(records, list) or len(records) > 8:
        raise ValueError("Claves del navegador no válidas.")
    seen = set()
    for record in records:
        if not isinstance(record, dict) or set(record) != {"attributes", "value"}:
            raise ValueError("Clave del navegador no válida.")
        attrs = record["attributes"]
        if (not isinstance(attrs, dict) or attrs.get("application") != application
                or attrs.get("xdg:schema") not in SCHEMAS
                or any(not isinstance(k, str) or not isinstance(v, str)
                       or len(k) > 256 or len(v) > 1024 for k, v in attrs.items())):
            raise ValueError("La clave no pertenece al navegador seleccionado.")
        key = tuple(sorted(attrs.items()))
        if key in seen:
            raise ValueError("Clave del navegador duplicada.")
        seen.add(key)
        if not isinstance(record["value"], str):
            raise ValueError("Clave del navegador no válida.")
        value = base64.b64decode(record["value"], validate=True)
        if not value or len(value) > 4096:
            raise ValueError("Clave del navegador no válida.")
    return records


class SecretService:
    def __init__(self):
        from gi.repository import Gio, GLib
        self.Gio, self.GLib = Gio, GLib
        self.connection = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.session = None
        self._aes_keys = []

    def call(self, path, interface, method, signature=None, args=()):
        try:
            return self.connection.call_sync(
                BUS, path, interface, method,
                self.GLib.Variant(signature, args) if signature else None,
                None, self.Gio.DBusCallFlags.NONE, 30000, None,
            ).unpack()
        except self.GLib.Error as exc:
            raise ValueError("No se pudo acceder al llavero Secret Service. Desbloquéalo e inténtalo de nuevo.") from exc

    def __enter__(self):
        private, public = _dh_keypair()
        output, self.session = self.call(ROOT, SERVICE, "OpenSession", "(sv)",
                                         (ALGORITHM, self.GLib.Variant("ay", public)))
        server_bytes = output.unpack() if hasattr(output, "unpack") else output
        server_public = int.from_bytes(bytes(server_bytes), "big")
        if not 1 < server_public < DH_PRIME - 1:
            raise ValueError("El llavero devolvió una clave de sesión no válida.")
        self._aes_keys = _derive_keys(pow(server_public, private, DH_PRIME))
        return self

    def __exit__(self, *_args):
        self._aes_keys = []
        if self.session:
            try:
                self.call(self.session, "org.freedesktop.Secret.Session", "Close")
            except self.GLib.Error:
                pass

    def _encrypt(self, value):
        iv, ciphertext = _aes_cbc_encrypt(self._aes_keys[0], value)
        return iv, ciphertext

    def _decrypt(self, iv, ciphertext):
        last_error = None
        for index, key in enumerate(self._aes_keys):
            try:
                value = _aes_cbc_decrypt(key, bytes(iv), bytes(ciphertext))
            except ValueError as exc:
                last_error = exc
                continue
            if index:
                self._aes_keys.insert(0, self._aes_keys.pop(index))
            return value
        raise ValueError("No se pudo descifrar el secreto del llavero.") from last_error

    def find(self, application):
        unlocked, locked = self.call(ROOT, SERVICE, "SearchItems", "(a{ss})",
                                      ({"application": application},))
        if locked:
            raise ValueError("Desbloquea el llavero de contraseñas de la sesión y vuelve a intentarlo.")
        result = []
        for path in unlocked:
            props, = self.call(path, "org.freedesktop.DBus.Properties", "GetAll", "(s)", (ITEM,))
            attrs = props.get("Attributes", {})
            if attrs.get("xdg:schema") in SCHEMAS:
                result.append((path, attrs))
        return result

    def export(self, application):
        records = []
        for path, attrs in self.find(application):
            secret, = self.call(path, ITEM, "GetSecret", "(o)", (self.session,))
            iv, ciphertext = bytes(secret[1]), bytes(secret[2])
            value = self._decrypt(iv, ciphertext)
            records.append({"attributes": attrs,
                            "value": base64.b64encode(value).decode("ascii")})
        return validate(records, application)

    def import_keys(self, application, records):
        validate(records, application)
        existing = {tuple(sorted(attrs.items())): path for path, attrs in self.find(application)}
        collection, = self.call(ROOT, SERVICE, "ReadAlias", "(s)", ("default",))
        if collection == "/":
            raise ValueError("Crea y desbloquea un llavero predeterminado antes de restaurar contraseñas.")
        for record in records:
            iv, ciphertext = self._encrypt(base64.b64decode(record["value"], validate=True))
            secret = (self.session, iv, ciphertext, "text/plain")
            path = existing.get(tuple(sorted(record["attributes"].items())))
            if path:
                self.call(path, ITEM, "SetSecret", "((oayays))", (secret,))
            else:
                props = {
                    ITEM + ".Label": self.GLib.Variant("s", application + " Safe Storage"),
                    ITEM + ".Attributes": self.GLib.Variant("a{ss}", record["attributes"]),
                }
                _, prompt = self.call(collection, "org.freedesktop.Secret.Collection", "CreateItem",
                                      "(a{sv}(oayays)b)", (props, secret, True))
                if prompt != "/":
                    raise ValueError("Desbloquea el llavero predeterminado y vuelve a intentarlo.")

    def remove_keys(self, application, records):
        """Remove only keys newly created by a failed restore."""
        wanted = {tuple(sorted(item["attributes"].items())) for item in records}
        for path, attrs in self.find(application):
            if tuple(sorted(attrs.items())) in wanted:
                prompt, = self.call(path, ITEM, "Delete")
                if prompt != "/":
                    raise ValueError("No se pudo revertir la clave del navegador en el llavero.")
