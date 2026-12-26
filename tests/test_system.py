"""Runs the PLC program and the PC program together on a simulated parking. Run: pytest"""
import random
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from plc_sim import FakeSerial, Parking
from rfid_bridge import Bridge, DeltaPLC, LinkError


class Rig:
    def __init__(self, tmp_path):
        self.k = Parking()
        self.port = FakeSerial(self.k)
        self.pc = Bridge(DeltaPLC(self.port), tmp_path / "cards.json", say=lambda *_: None, sleep=self.k.run)
        self.real = {}                                   # card UID -> physical platform holding the car
        self.k.run(0.1)
        self.k.press("X5")
        self.k.until(lambda: self.d(102) == 1)

    def d(self, n): return self.k.plc.d.get(f"D{n}", 0)
    def m(self, n): return self.k.plc.bit.get(f"M{n}", False)
    def table(self): return [self.d(500 + i) for i in range(5)]

    def drive_through(self):
        self.k.until(lambda: self.m(23))
        self.k.blocked = True; self.k.run(1.5)
        self.k.blocked = False
        self.k.until(lambda: self.m(25) or not self.m(20))

    def park(self, uid):
        self.k.blocked = True; self.k.run(0.1)
        assert self.pc.card(uid)
        self.drive_through()
        self.real[uid] = self.k.entrance()
        self.k.press("X4")
        assert self.d(102) == (20 if len(self.real) == 5 else 1)

    def retrieve(self, uid):
        assert self.pc.card(uid)
        self.drive_through()
        assert self.k.entrance() == self.real.pop(uid)
        self.k.run(0.1)

    def check(self):
        """The PLC table must match where the cars really are."""
        here = self.k.entrance()
        want = [0] * 5
        for uid, platform in self.real.items():
            want[(platform - here) % 5] = self.pc.cards[uid]
        assert self.table() == want
        assert not self.k.violations


@pytest.fixture
def rig(tmp_path): return Rig(tmp_path)


def test_first_start_aligns_the_loop(rig):
    assert rig.d(505) == 1 and rig.k.plc.bit["X7"]


def test_fill_then_empty(rig):
    for u in "ABCDE":
        rig.park(u); rig.check()
    rig.k.blocked = True; rig.k.run(0.1)
    assert not rig.pc.card("F")
    rig.k.blocked = False; rig.k.run(0.1)
    for u in "CAEBD":
        rig.retrieve(u); rig.check()
    assert rig.table() == [0] * 5


def test_scan_without_a_car_is_ignored(rig):
    assert not rig.pc.card("A")
    rig.k.plc.d["D100"] = 3; rig.k.run(0.1)              # also refused by the PLC itself
    assert not rig.m(20) and rig.d(100) == 0


def test_bad_card_numbers_are_refused(rig):
    rig.k.blocked = True
    for n in (6, -1):
        rig.k.plc.d["D100"] = n; rig.k.run(0.1)
        assert not rig.m(20) and rig.d(100) == 0


def test_never_more_than_two_steps(rig):
    rng = random.Random(1)
    most = 0
    for _ in range(60):
        uid = rng.choice("ABCDE")
        before = rig.k.pos
        (rig.retrieve if uid in rig.real else rig.park)(uid)
        most = max(most, abs(rig.k.pos - before)); rig.check()
    assert 1.5 < most < 2.1


def test_gate_waits_for_the_car_to_leave(rig):
    rig.park("A")
    assert rig.pc.card("A")
    rig.k.until(lambda: rig.m(23)); rig.k.run(20)        # driver is slow: gate must stay open
    assert rig.k.gate == 1 and rig.table()[0] == 1


def test_gate_stops_when_blocked(rig):
    rig.k.blocked = True; rig.k.run(0.1); rig.pc.card("A")
    rig.k.until(lambda: rig.m(23)); rig.k.run(1); rig.k.blocked = False
    rig.k.until(lambda: rig.m(24)); rig.k.run(0.3)
    rig.k.blocked = True; rig.k.run(0.02); g = rig.k.gate; rig.k.run(2)
    assert 0 < g == rig.k.gate
    rig.k.blocked = False; rig.k.until(lambda: rig.m(25)); assert not rig.k.violations


def test_stop_finishes_the_step_then_resumes(rig):
    for u in "ABC": rig.park(u)
    far = next(u for u in "ABC" if (rig.real[u] - rig.k.entrance()) % 5 in (2, 3))
    assert rig.pc.card(far); rig.k.run(0.5)
    rig.k.press("X6"); rig.k.run(5)
    assert rig.k.plc.bit["X7"] and rig.d(120) == 1       # one step done, one left
    rig.k.press("X5"); rig.drive_through()
    assert rig.k.entrance() == rig.real.pop(far)
    rig.k.run(0.1); rig.check()


def test_stop_halts_the_gate(rig):
    rig.k.blocked = True; rig.k.run(0.1); rig.pc.card("A")
    rig.k.until(lambda: rig.k.gate > 0.3); rig.k.press("X6"); g = rig.k.gate; rig.k.run(3)
    assert rig.k.gate == g
    rig.k.press("X5"); rig.k.until(lambda: rig.m(23))


def test_stepper_fault_and_recovery(rig):
    rig.park("A"); rig.k.blocked = True; rig.k.run(0.1)
    rig.k.jam = True; assert rig.pc.card("B"); rig.k.run(5.2)
    assert rig.d(102) == 90 and not rig.k.plc.pulsing
    rig.k.jam = False; rig.k.press("X5"); rig.drive_through()
    rig.real["B"] = rig.k.entrance(); rig.k.press("X4"); rig.check()


def test_cards_survive_a_pc_restart(rig, tmp_path):
    rig.park("A")
    again = Bridge(rig.pc.plc, tmp_path / "cards.json", say=lambda *_: None)
    assert again.cards == {"A": 1}


def test_reset_only_when_empty(rig):
    rig.park("A"); rig.pc.command("reset"); assert rig.pc.cards
    rig.retrieve("A"); rig.pc.command("reset"); assert not rig.pc.cards


def test_corrupted_reply_is_rejected(rig):
    rig.port.corrupt = True
    with pytest.raises(LinkError): rig.pc.plc.read_d(102)


@pytest.mark.parametrize("seed", range(5))
def test_random_use(tmp_path, seed):
    rng = random.Random(seed); rig = Rig(tmp_path)
    for _ in range(40):
        uid = rng.choice("ABCDE")
        (rig.retrieve if uid in rig.real else rig.park)(uid); rig.check()
