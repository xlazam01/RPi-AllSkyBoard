"""I²C sensors: SHT30 (temperature/humidity), TSL2591 (light), MLX90614 (IR sky temperature) and AS3935
(lightning). Decoding is pure; bus access uses smbus2."""

from __future__ import annotations

import time
from dataclasses import dataclass


# ---------- SHT30 ----------

def crc8(data: bytes) -> int:
    """Sensirion CRC-8: polynomial 0x31, init 0xFF."""
    crc = 0xFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x31) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


def sht30_decode(raw: bytes) -> tuple[float, float]:
    """6 bytes (T msb, T lsb, CRC, RH msb, RH lsb, CRC) → (°C, %RH). Raises ValueError on CRC mismatch."""
    if len(raw) != 6:
        raise ValueError(f"SHT30: expected 6 bytes, got {len(raw)}")
    if crc8(raw[0:2]) != raw[2] or crc8(raw[3:5]) != raw[5]:
        raise ValueError("SHT30: CRC mismatch")
    t_raw = raw[0] << 8 | raw[1]
    rh_raw = raw[3] << 8 | raw[4]
    return -45.0 + 175.0 * t_raw / 65535.0, min(100.0, 100.0 * rh_raw / 65535.0)


class Sht30:
    CMD_SINGLE_HIGH = (0x24, 0x00)  # single shot, high repeatability, no clock stretching

    def __init__(self, bus: int, addr: int):
        from smbus2 import SMBus
        self._bus, self.addr = SMBus(bus), addr

    def read(self) -> tuple[float, float]:
        from smbus2 import i2c_msg
        self._bus.i2c_rdwr(i2c_msg.write(self.addr, self.CMD_SINGLE_HIGH))
        time.sleep(0.02)  # max measurement time 15.5 ms
        msg = i2c_msg.read(self.addr, 6)
        self._bus.i2c_rdwr(msg)
        return sht30_decode(bytes(msg))

    def close(self) -> None:
        self._bus.close()


# ---------- TSL2591 ----------

TSL_CMD = 0xA0
TSL_ENABLE, TSL_CONTROL, TSL_ID, TSL_STATUS, TSL_C0 = 0x00, 0x01, 0x12, 0x13, 0x14
TSL_GAINS = (1.0, 25.0, 428.0, 9876.0)  # low, medium, high, max
TSL_LUX_DF = 408.0


def tsl_max_count(atime_idx: int) -> int:
    return 36863 if atime_idx == 0 else 65535


def tsl_lux(ch0: int, ch1: int, gain_idx: int, atime_idx: int) -> float:
    """Lux from the two channels (Adafruit/AMS formula). 0 when dark; NaN when saturated."""
    if ch0 >= tsl_max_count(atime_idx) or ch1 >= tsl_max_count(atime_idx):
        return float("nan")
    if ch0 == 0:
        return 0.0
    cpl = (atime_idx + 1) * 100.0 * TSL_GAINS[gain_idx] / TSL_LUX_DF
    return max(0.0, (ch0 - ch1) * (1.0 - ch1 / ch0) / cpl)


def tsl_next_gain(ch0: int, gain_idx: int, atime_idx: int) -> int:
    """Auto-gain: step down when near saturation, up when the signal is weak."""
    if ch0 >= 0.9 * tsl_max_count(atime_idx) and gain_idx > 0:
        return gain_idx - 1
    if ch0 < 100 and gain_idx < 3:
        return gain_idx + 1
    return gain_idx


@dataclass
class TslReading:
    lux: float
    ch0: int
    ch1: int
    gain_idx: int


class Tsl2591:
    def __init__(self, bus: int, addr: int, atime_idx: int = 1):
        from smbus2 import SMBus
        self._bus, self.addr = SMBus(bus), addr
        self.atime_idx, self.gain_idx = atime_idx, 2
        dev_id = self._bus.read_byte_data(addr, TSL_CMD | TSL_ID)
        if dev_id != 0x50:
            raise OSError(f"TSL2591: unexpected ID 0x{dev_id:02x}")
        self._configure()

    def _configure(self) -> None:
        self._bus.write_byte_data(self.addr, TSL_CMD | TSL_CONTROL, self.gain_idx << 4 | self.atime_idx)
        self._bus.write_byte_data(self.addr, TSL_CMD | TSL_ENABLE, 0x03)  # PON | AEN
        self._configured_at = time.monotonic()

    def _integration_s(self) -> float:
        return (self.atime_idx + 1) * 0.1

    def read(self) -> TslReading:
        for _ in range(4):  # at most three gain changes per read
            wait = self._configured_at + 2 * self._integration_s() + 0.02 - time.monotonic()
            if wait > 0:
                time.sleep(wait)  # a fresh integration with the current gain
            d = self._bus.read_i2c_block_data(self.addr, TSL_CMD | TSL_C0, 4)
            ch0, ch1 = d[0] | d[1] << 8, d[2] | d[3] << 8
            nxt = tsl_next_gain(ch0, self.gain_idx, self.atime_idx)
            if nxt == self.gain_idx:
                break
            self.gain_idx = nxt
            self._configure()
        return TslReading(tsl_lux(ch0, ch1, self.gain_idx, self.atime_idx), ch0, ch1, self.gain_idx)

    def close(self) -> None:
        self._bus.close()


# ---------- MLX90614 (GY-906) ----------
# SMBus word reads with PEC. It does not answer i2cdetect's probes; read RAM 0x06 (Ta) / 0x07 (Tobj1).

MLX_TA, MLX_TOBJ1 = 0x06, 0x07


def smbus_pec(data: bytes) -> int:
    """SMBus PEC: CRC-8, polynomial 0x07, init 0."""
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


def mlx_decode(addr: int, cmd: int, raw: bytes) -> float:
    """3 bytes (LSB, MSB, PEC) of a RAM read → °C. Raises ValueError on a PEC mismatch or the error flag."""
    if len(raw) != 3:
        raise ValueError(f"MLX90614: expected 3 bytes, got {len(raw)}")
    if smbus_pec(bytes([addr << 1, cmd, addr << 1 | 1, raw[0], raw[1]])) != raw[2]:
        raise ValueError("MLX90614: PEC mismatch")
    v = raw[0] | raw[1] << 8
    if v & 0x8000:
        raise ValueError("MLX90614: error flag set")
    return v * 0.02 - 273.15


class Mlx90614:
    def __init__(self, bus: int, addr: int):
        from smbus2 import SMBus
        self._bus, self.addr = SMBus(bus), addr

    def _ram(self, cmd: int) -> float:
        from smbus2 import i2c_msg
        w, r = i2c_msg.write(self.addr, [cmd]), i2c_msg.read(self.addr, 3)
        self._bus.i2c_rdwr(w, r)  # repeated start
        return mlx_decode(self.addr, cmd, bytes(r))

    def read(self) -> tuple[float, float]:
        """(object = sky °C, ambient = sensor body °C)."""
        return self._ram(MLX_TOBJ1), self._ram(MLX_TA)

    def close(self) -> None:
        self._bus.close()


# ---------- AS3935 (lightning) ----------
# Polled, no IRQ line: the interrupt register keeps the last event until it is read, so between two reads only
# the latest event is seen (the strike count is a lower bound in a busy storm).

AS_INT_NH, AS_INT_D, AS_INT_L = 0x01, 0x04, 0x08
AS_AFE = {"indoor": 0x12, "outdoor": 0x0E}  # AFE_GB, REG0x00[5:1]
AS_OUT_OF_RANGE = 0x3F


@dataclass
class LightningEvent:
    kind: str | None  # "lightning", "disturber", "noise" or None
    distance_km: float | None = None  # None: out of range (or not a strike)
    energy: int = 0


def as3935_decode(int_reg: int, energy: bytes, dist_reg: int) -> LightningEvent:
    """REG0x03, REG0x04..0x06, REG0x07 → event."""
    i = int_reg & 0x0F
    if i & AS_INT_L:
        d = dist_reg & 0x3F
        e = energy[0] | energy[1] << 8 | (energy[2] & 0x1F) << 16
        return LightningEvent("lightning", None if d == AS_OUT_OF_RANGE else float(d), e)
    if i & AS_INT_D:
        return LightningEvent("disturber")
    if i & AS_INT_NH:
        return LightningEvent("noise")
    return LightningEvent(None)


class As3935:
    def __init__(self, bus: int, addr: int, afe: str = "outdoor", tun_cap: int = 0):
        from smbus2 import SMBus
        self._bus, self.addr = SMBus(bus), addr
        w = lambda reg, val: self._bus.write_byte_data(addr, reg, val)  # noqa: E731
        w(0x3C, 0x96)  # PRESET_DEFAULT
        time.sleep(0.002)
        w(0x00, AS_AFE[afe] << 1)  # AFE gain, powered up
        w(0x08, tun_cap & 0x0F)
        w(0x3D, 0x96)  # CALIB_RCO: then pulse DISP_TRCO for 2 ms
        w(0x08, 0x20 | tun_cap & 0x0F)
        time.sleep(0.002)
        w(0x08, tun_cap & 0x0F)
        time.sleep(0.002)
        if self._bus.read_byte_data(addr, 0x00) != AS_AFE[afe] << 1:
            raise OSError("AS3935: AFE register did not read back")
        for reg, name in ((0x3A, "TRCO"), (0x3B, "SRCO")):
            if self._bus.read_byte_data(addr, reg) & 0xC0 != 0x80:
                raise OSError(f"AS3935: {name} calibration failed")

    def read(self) -> LightningEvent:
        int_reg = self._bus.read_byte_data(self.addr, 0x03)
        if not int_reg & AS_INT_L:
            return as3935_decode(int_reg, b"\0\0\0", AS_OUT_OF_RANGE)
        energy = bytes(self._bus.read_byte_data(self.addr, r) for r in (0x04, 0x05, 0x06))
        return as3935_decode(int_reg, energy, self._bus.read_byte_data(self.addr, 0x07))

    def close(self) -> None:
        self._bus.close()
