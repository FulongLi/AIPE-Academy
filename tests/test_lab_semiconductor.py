"""Tests of the labs on diode recovery, device structure and the safe operating area: default values, independent
recomputation, invariants, trends, limiting cases, invalid inputs and the command line."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import device_core as dev  # noqa: E402
import device_soa as soa_lab  # noqa: E402
import device_structure as structure_lab  # noqa: E402
import diode_recovery as diode_lab  # noqa: E402
import picture_lesson_suite as suite  # noqa: E402

v, no_nan = suite.v, suite.no_nan


class DiodeRecovery(unittest.TestCase):
    def test_default_values(self):
        d = diode_lab.analyse()
        pin = d["diodes"]["pin"]
        rate = v(d["inputs"]["di_dt"])
        i_rm = math.sqrt(2.0 * 1.5e-6 * rate / 1.5)
        self.assertAlmostEqual(v(pin["peak_recovery_current"]), i_rm, places=9)
        self.assertAlmostEqual(v(pin["t_a"]), i_rm / rate, places=15)
        self.assertAlmostEqual(v(pin["t_b"]), 0.5 * v(pin["t_a"]), places=15)
        self.assertAlmostEqual(v(pin["overvoltage_at_snap_off"]), 20e-9 * rate / 0.5, places=6)
        self.assertTrue(no_nan(d))

    def test_energy_recomputed_from_the_waveform(self):
        # Integrate v i of switch and diode over the corner points: both quantities are linear between corners.
        d = diode_lab.analyse(di_dt=1e9)
        rows = d["waveforms"]
        load = v(d["inputs"]["load_current"])

        def integral(a, b, voltage, current):
            dt = v(b["time"]) - v(a["time"])
            u0, u1, i0, i1 = v(a[voltage]), v(b[voltage]), v(a[current]), v(b[current])
            return dt * (u0 * i0 + (u0 * (i1 - i0) + (u1 - u0) * i0) / 2.0 + (u1 - u0) * (i1 - i0) / 3.0)

        # From the zero crossing of the diode current to the end of the recovery.
        pieces = list(zip(rows[2:4], rows[3:5]))
        switch = sum(integral(a, b, "switch_voltage", "switch_current") for a, b in pieces)
        diode = sum(-integral(a, b, "diode_reverse_voltage", "diode_current") for a, b in pieces)
        pin = d["diodes"]["pin"]
        normal_fall = 800.0 * load * v(pin["t_b"]) / 2.0      # the load current during the voltage fall belongs to every turn-on
        self.assertAlmostEqual(switch - normal_fall, v(pin["extra_energy_in_the_switch"]), places=12)
        self.assertAlmostEqual(diode, v(pin["energy_in_the_diode"]), places=12)
        charge = sum(-(v(a["diode_current"]) + v(b["diode_current"])) / 2.0 * (v(b["time"]) - v(a["time"])) for a, b in pieces)
        self.assertAlmostEqual(charge, v(pin["recovery_charge"]), places=15)

    def test_trends(self):
        rows = diode_lab.analyse()["against_di_dt"]
        for a, b in zip(rows, rows[1:]):
            self.assertGreater(v(b["peak_recovery_current"]), v(a["peak_recovery_current"]))
            self.assertLess(v(b["energy_of_the_event"]), v(a["energy_of_the_event"]))
            self.assertGreater(v(b["overvoltage_at_snap_off"]), v(a["overvoltage_at_snap_off"]))
        half = diode_lab.analyse(current=dev.I_LOAD / 2.0)["diodes"]["pin"]
        self.assertAlmostEqual(v(half["recovery_charge"]), 0.75e-6, places=12)   # the charge follows the current

    def test_invalid_inputs(self):
        for kwargs in ({"di_dt": 0.0}, {"di_dt": float("nan")}, {"current": -1.0}, {"current": 100.0}, {"softness": 0.0}, {"softness": True}):
            with self.assertRaises(ValueError, msg=kwargs):
                diode_lab.analyse(**kwargs)

    def test_command_line(self):
        suite.lab_runs_and_refuses(self, "labs/power-electronics/diode_recovery.py", ["--softness", "0"])


class DeviceStructure(unittest.TestCase):
    def test_default_values(self):
        d = structure_lab.analyse()
        si, sic = d["drift"]["silicon"], d["drift"]["silicon_carbide"]
        self.assertAlmostEqual(v(si["thickness"]), 80e-6, places=12)
        self.assertAlmostEqual(v(sic["thickness"]), 9.6e-6, places=12)
        eps = 9.7 * 8.8541878128e-12
        self.assertAlmostEqual(v(sic["specific_resistance"]), 4.0 * 1200.0 ** 2 / (eps * 0.095 * 2.5e8 ** 3), places=15)
        self.assertAlmostEqual(v(sic["doping"]), eps * 2.5e8 / (1.602176634e-19 * 9.6e-6), delta=1e10)
        self.assertAlmostEqual(v(d["igbt"]["tail_charge"]), 0.15 * dev.I_LOAD * 250e-9, places=15)
        self.assertAlmostEqual(v(d["igbt"]["tail_energy"]), 800.0 * v(d["igbt"]["tail_charge"]), places=15)
        self.assertTrue(no_nan(d))

    def test_tail_charge_recomputed_from_the_curve(self):
        tail = structure_lab.analyse()["igbt"]["tail"]
        area = sum((v(b["time"]) - v(a["time"])) * (v(a["current"]) + v(b["current"])) / 2.0 for a, b in zip(tail, tail[1:]))
        # Four time constants of an exponential hold 98 % of its charge.
        self.assertAlmostEqual(area / v(structure_lab.analyse()["igbt"]["tail_charge"]), 1.0 - math.exp(-4.0), delta=0.002)

    def test_trends(self):
        rows = structure_lab.analyse()["against_voltage"]
        for a, b in zip(rows, rows[1:]):
            for key in ("silicon", "silicon_carbide"):
                self.assertGreater(v(b[key]["thickness"]), v(a[key]["thickness"]))
                self.assertAlmostEqual(v(b[key]["specific_resistance"]) / v(a[key]["specific_resistance"]),
                                       (v(b["blocking_voltage"]) / v(a["blocking_voltage"])) ** 2, places=9)
        self.assertGreater(v(structure_lab.analyse(tail_time=500e-9)["igbt"]["tail_energy"]), v(structure_lab.analyse()["igbt"]["tail_energy"]))

    def test_invalid_inputs(self):
        for kwargs in ({"blocking_voltage": 0.0}, {"blocking_voltage": 20e3}, {"resistance": -1.0}, {"tail_share": 1.0}, {"tail_time": float("inf")}):
            with self.assertRaises(ValueError, msg=kwargs):
                structure_lab.analyse(**kwargs)

    def test_command_line(self):
        suite.lab_runs_and_refuses(self, "labs/power-electronics/device_structure.py", ["--tail-share", "2"])


class SafeOperatingArea(unittest.TestCase):
    def test_default_values(self):
        d = soa_lab.analyse()
        self.assertAlmostEqual(v(d["lines"][0]["allowed_power"]), (175.0 - 25.0) / 0.5)
        z = sum(r * (1.0 - math.exp(-1e-3 / tau)) for r, tau in soa_lab.STAGES)
        self.assertAlmostEqual(v(d["lines"][2]["thermal_impedance"]), z, places=15)
        self.assertEqual([line["pulse"] for line in d["lines"]], ["continuous", "10 ms", "1 ms"])   # nothing shorter than the network can describe
        self.assertAlmostEqual(v(d["pulse"]["junction_at_the_end"]), 25.0 + 2000.0 * z, places=9)
        self.assertTrue(no_nan(d))

    def test_every_boundary_point_lies_on_a_limit(self):
        d = soa_lab.analyse()
        r_on = v(d["limits"]["on_resistance_at_the_limit"])
        for line in d["lines"]:
            power = v(line["allowed_power"])
            for point in line["boundary"][1:-1]:
                u, i = v(point["voltage"]), v(point["current"])
                on_a_limit = (abs(u * i - power) < 1e-6 * power or abs(i - 100.0) < 1e-9 or abs(u - 1200.0) < 1e-9 or abs(i - u / r_on) < 1e-9)
                self.assertTrue(on_a_limit, (line["pulse"], u, i))
                self.assertLessEqual(u * i, power * (1.0 + 1e-9))

    def test_the_outline_never_turns_back_upwards(self):
        for case in (25.0, 125.0, 150.0):
            for line in soa_lab.analyse(case_temperature=case)["lines"]:
                last, before = line["boundary"][-1], line["boundary"][-2]
                self.assertLessEqual(v(last["current"]), v(before["current"]) + 1e-12, (case, line["pulse"]))

    def test_heating_curve(self):
        d = soa_lab.analyse()
        temps = [v(r["junction"]) for r in d["heating"]]
        self.assertAlmostEqual(max(temps), v(d["pulse"]["junction_at_the_end"]), places=6)   # the peak is at the end of the pulse
        self.assertEqual(temps[0], 25.0)
        self.assertLess(temps[-1], max(temps))

    def test_trends_and_limits(self):
        rows = soa_lab.analyse()["against_case"]
        for a, b in zip(rows, rows[1:]):
            self.assertLess(v(b["allowed_power_for_this_duration"]), v(a["allowed_power_for_this_duration"]))
        self.assertFalse(soa_lab.analyse(pulse_duration=10e-3)["pulse"]["allowed"])
        self.assertTrue(soa_lab.analyse(pulse_duration=10e-3, pulse_current=1.5)["pulse"]["allowed"])

    def test_invalid_inputs(self):
        for kwargs in ({"case_temperature": 175.0}, {"case_temperature": float("nan")}, {"pulse_voltage": 1500.0}, {"pulse_current": 150.0},
                       {"pulse_duration": 0.0}, {"pulse_voltage": -1.0}):
            with self.assertRaises(ValueError, msg=kwargs):
                soa_lab.analyse(**kwargs)

    def test_command_line(self):
        suite.lab_runs_and_refuses(self, "labs/power-electronics/device_soa.py", ["--case-temperature", "200"])


if __name__ == "__main__":
    unittest.main()
